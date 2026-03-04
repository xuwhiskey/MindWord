"""
技能执行器：共享工具 + 模式分发。

单工具模式（single）：
  1. AI 根据 SKILL.md 指南 + 用户问题 → 生成可执行命令
  2. 沙箱执行命令（失败时自动修复重试）
  3. AI 根据执行结果 + 用户问题 → 生成最终回答

智能体模式（agent）：
  委托给 auto_skill_executor.py 执行（多步智能体引擎）。

本文件提供共享工具函数（_call_ai、_run_sandbox、_execute_with_auto_repair 等），
供 auto_skill_executor.py 复用。

三级模型：
  - model_id      (对话模型): 通用回答、结果格式化
  - tool_model_id (工具模型): 命令生成、工具创建/修复
  - judge_model_id(判断模型): 规划、评估、决策
  未配置的模型自动回退到 model_id。

自动修复：
  沙箱执行失败时，AI 分析错误并生成修复命令，最多重试 max_repair 次。
"""

from __future__ import annotations

import asyncio
import json
import platform
import re
import time
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from apps.skills.skill_loader import (
    load_skills_instructions,
    get_all_skills_summary,
    get_all_skill_ids,
)
from apps.skills.sandbox import execute_in_sandbox, SandboxConfig


DEFAULT_MAX_ITERATIONS = 5
DEFAULT_MAX_REPAIR = 2

# 元工具：始终可用，不受 enabled_skills 限制，不计入 used_tools
_META_TOOLS = {"skill-creator", "skill-doctor"}

# 平台提示：告诉 AI 当前运行环境，避免生成不兼容的命令
_PLATFORM_HINT = ""
if platform.system() == "Windows":
    _PLATFORM_HINT = """\

## 平台注意（Windows）
当前运行在 **Windows** 系统上，命令将由 cmd.exe 执行。请严格遵守：
- **必须**使用 `python -c "..."` 完成所有任务（网络请求用 urllib/requests，文件操作用 os/pathlib）
- **禁止**使用 curl、bash、grep、sed、awk、cat 等 Unix/Linux 命令
- **禁止**使用管道符 `|`，将所有逻辑放在一个 python 脚本内
- python -c 外层使用双引号 `"..."`, 内部字符串使用单引号 `'...'`
- 如果需要安装依赖: `pip install xxx && python -c "..."`
- 文件路径使用正斜杠 `/` 或原始字符串 `r'...'`"""


# =====================================================================
#  调试日志
# =====================================================================

def _debug_log(node_id: str, phase: str, direction: str, content: str, extra: str = "") -> None:
    """输出调试日志，显示 AI 交互的完整输入/输出。"""
    separator = "=" * 60
    ts = time.strftime("%H:%M:%S")
    print(f"\n{separator}")
    print(f"[{ts}] [{node_id}] {phase} | {direction}")
    if extra:
        print(f"  {extra}")
    print(f"{'-' * 60}")
    if len(content) > 3000:
        print(content[:3000])
        print(f"\n... (截断，共 {len(content)} 字符)")
    else:
        print(content)
    print(separator)


# =====================================================================
#  模型选择
# =====================================================================

def _get_models(node_data: Dict[str, Any]) -> Dict[str, str]:
    """提取三级模型 ID，未配置的自动回退到 model_id。

    Returns:
        {"chat": 对话模型, "tool": 工具模型, "judge": 判断模型}
    """
    model_id = node_data.get("model_id", "")
    return {
        "chat": model_id,
        "tool": node_data.get("tool_model_id") or model_id,
        "judge": node_data.get("judge_model_id") or model_id,
    }


# =====================================================================
#  提示词模板
# =====================================================================

# ---- 单工具模式 ----
_SINGLE_CMD_SYSTEM = """\
你是一个工具调用助手。你的任务是根据用户的问题和下面的技能指南，生成一条可以直接执行的命令。

## 规则
1. 只输出一条完整的可执行命令，不要输出任何其他内容（不要解释、不要 markdown 代码块标记）
2. 命令必须是可以在终端直接运行的（curl、python -c '...'、bash 命令等）
3. 如果需要 Python 脚本，使用 python -c '单行或多行脚本' 格式
4. 确保命令的输出是文本格式，方便后续处理
5. 如果技能指南中有 API 地址或参数格式，严格按照指南生成命令，并且要具体的API，而不是示例
6. 不要生成任何危险命令（rm、rmdir、del、format、mkfs 等）
7. 如果技能需要额外的 pip 依赖，在命令前加上安装步骤，例如: pip install edge-tts && python -c '...'

## 可用技能指南

{skills_instructions}"""

_RESULT_FORMAT_SYSTEM = """\
你是一个智能助手。你刚刚通过工具执行了一条命令，下面是执行结果。
请根据用户的原始问题和命令执行结果，生成一个友好、清晰的最终回答。

## 规则
1. 用自然语言回答用户的问题
2. 如果执行结果包含有用数据，提取关键信息并格式化展示
3. 如果命令执行失败，告诉用户失败原因并给出建议
4. 回答使用中文"""

_AGENT_CMD_SYSTEM = """\
你是一个工具调用助手。请根据用户的问题和当前要使用的技能指南，生成一条可以直接执行的命令。

{execution_context}

## 规则
1. 只输出一条完整的可执行命令，不要输出任何其他内容（不要解释、不要 markdown 代码块标记）
2. 命令必须是可以在终端直接运行的
3. 如果需要 Python 脚本，使用 python -c '单行或多行脚本' 格式
4. 确保命令的输出是文本格式
5. 如果技能指南中有 API 地址或参数格式，严格按照指南生成命令
6. 不要生成任何危险命令
7. 如果技能需要额外的 pip 依赖，在命令前加上安装步骤，例如: pip install edge-tts && python -c '...'

## 当前技能指南

{skills_instructions}"""


# ---- 自动修复提示词 ----
_REPAIR_CMD_SYSTEM = """\
你是一个命令修复助手。刚才执行的命令失败了，请分析错误原因并生成修复后的命令，确保命令运行能得到结果。

## 原始目标
用户问题: {question}

## 失败的命令
{failed_command}

## 错误信息
返回码: {returncode}
标准输出: {stdout}
标准错误: {stderr}

## 修复规则
1. 只输出一条修复后的完整可执行命令，不要输出任何其他内容（不要解释、不要 markdown 代码块标记）
2. 只修复导致失败的错误，不要改变命令的功能目标
3. 常见修复方向：
   - 缺少依赖包 → 在命令前加 pip install xxx &&
   - 语法错误 → 修正语法
   - 编码错误 → 添加编码声明或使用 utf-8
   - 路径不存在 → 修正路径或先创建目录
   - 权限不足 → 尝试其他方式
   - 模块导入失败 → 安装缺失模块或换用标准库
   - 网络超时 → 添加重试或增加超时时间
4. 如果原命令使用了不存在的 API 或方法，换用正确的替代方案
5. 保持命令的核心功能不变，只修复错误部分

## 当前技能指南（参考）
{skills_instructions}"""


# =====================================================================
#  工具函数
# =====================================================================

def _parse_json_response(text: str) -> Dict[str, Any]:
    """尝试从 AI 响应中解析 JSON。"""
    text = text.strip()
    # 去除 markdown 代码块
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    return {"action": "answer", "content": text}


def _clean_command(command: str) -> str:
    """清理 AI 输出的命令文本。"""
    command = command.strip()
    if command.startswith("```"):
        lines = command.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        command = "\n".join(lines).strip()
    return command


def _get_question(context: Dict[str, Any]) -> str:
    """从上下文中提取用户问题。"""
    return (
        context.get("_current_question")
        or context.get("start-node.question", "")
        or context.get("_feishu_message_content", "")
    )


def _get_history_context(context: Dict[str, Any]) -> str:
    """从上下文中提取对话历史。

    优先使用记忆缓冲区（包含完整的用户问答对），因为飞书API无法返回机器人回复。
    回退到飞书API历史（仅包含用户消息）。

    返回格式: "用户: xxx\\n助手: yyy\\n..." 或空字符串。
    """
    # 优先使用记忆缓冲区（有完整的 Q&A 对）
    conversation_buffer = context.get("_conversation_buffer") or ""
    if conversation_buffer:
        return conversation_buffer

    # 回退到飞书API历史
    return (
        context.get("start-node.history_context")
        or context.get("global.history_context")
        or ""
    )


def _build_question_with_history(question: str, history: str) -> str:
    """将对话历史和当前问题合并为完整的用户输入。

    如果有历史记录，格式为:
    [对话历史]
    用户: xxx
    助手: yyy
    ...

    [当前问题]
    xxx
    """
    if not history or not history.strip():
        return question
    return f"[对话历史]\n{history.strip()}\n\n[当前问题]\n{question}"


def _format_messages(messages: List[Dict]) -> str:
    """格式化消息列表用于调试日志。"""
    parts = []
    for msg in messages:
        role = msg.get("role", "?")
        content = msg.get("content", "")
        parts.append(f"[{role}]\n{content}")
    return "\n\n".join(parts)


async def _call_ai(
    messages: List[Dict],
    model_id: str,
    db: AsyncSession,
    temperature: float = 0.3,
    max_tokens: int = 2048,
    *,
    node_id: str = "",
    phase: str = "",
) -> str:
    """调用 AI 模型，返回文本响应。同时输出调试日志。"""
    from apps.chat.services.ai_model_service import ai_model_service

    if node_id and phase:
        _debug_log(node_id, phase, "INPUT",
                   _format_messages(messages),
                   f"model={model_id}, temperature={temperature}, max_tokens={max_tokens}")

    resp = await ai_model_service.chat_completion(
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        model_id=model_id,
        db_session=db,
    )
    result = (resp.get("content") or "").strip()

    if node_id and phase:
        _debug_log(node_id, phase, "OUTPUT", result)

    return result


async def _run_sandbox(
    command: str, node_data: Dict[str, Any], node_id: str = "",
) -> Dict[str, Any]:
    """在沙箱中执行命令并返回结构化结果。"""
    sandbox_config = SandboxConfig.from_node_data(node_data)

    if node_id:
        _debug_log(node_id, "Sandbox", "EXEC",
                   command,
                   f"mode=auto, timeout={sandbox_config.timeout}s")

    r = await execute_in_sandbox(command, sandbox_config)

    if node_id:
        output = r.stdout or r.stderr or "(空)"
        _debug_log(node_id, "Sandbox", "RESULT",
                   output,
                   f"mode={r.mode}, returncode={r.returncode}")

    return {
        "mode": r.mode,
        "stdout": r.stdout,
        "stderr": r.stderr,
        "returncode": r.returncode,
    }


def _is_execution_failed(result: Dict[str, Any]) -> bool:
    """判断沙箱执行结果是否为失败（需要自动修复）。"""
    if result.get("mode") == "blocked":
        return False  # 安全拦截不可修复
    if result.get("returncode", 0) == -2:
        return False  # 白名单拒绝不可修复
    if result.get("returncode", 0) != 0:
        return True
    # returncode=0 但无输出也视为可疑失败
    if not result.get("stdout") and not result.get("stderr"):
        return True
    return False


async def _execute_with_auto_repair(
    command: str,
    node_data: Dict[str, Any],
    node_id: str,
    model_id: str,
    db: AsyncSession,
    temperature: float,
    max_tokens: int,
    question: str,
    skills_instructions: str,
    max_repair: int = DEFAULT_MAX_REPAIR,
) -> tuple:
    """
    执行命令，失败时自动修复重试。

    返回: (最终命令, 沙箱结果dict, 修复历史列表)
    """
    result = await _run_sandbox(command, node_data, node_id)
    repair_history: List[Dict[str, str]] = []

    for attempt in range(1, max_repair + 1):
        if not _is_execution_failed(result):
            break

        error_info = result.get("stderr") or result.get("stdout") or "(无输出)"
        print(f"\n[AutoRepair] [{node_id}] {attempt}/{max_repair} | "
              f"rc={result.get('returncode')} | error={error_info[:100]}")

        repair_history.append({
            "attempt": str(attempt),
            "command": command,
            "error": error_info[:500],
        })

        repair_prompt = _REPAIR_CMD_SYSTEM.format(
            question=question[:500],
            failed_command=command[:1000],
            returncode=result.get("returncode", -1),
            stdout=(result.get("stdout") or "")[:1000],
            stderr=(result.get("stderr") or "")[:1000],
            skills_instructions=skills_instructions[:2000],
        )
        if _PLATFORM_HINT:
            repair_prompt += "\n\n" + _PLATFORM_HINT

        try:
            fixed_command = await _call_ai(
                [
                    {"role": "system", "content": repair_prompt},
                    {"role": "user", "content": "请修复这条命令，使其正确执行。"},
                ],
                model_id, db, temperature, max_tokens,
                node_id=node_id, phase=f"AutoRepair-{attempt}",
            )
        except Exception as e:
            print(f"[AutoRepair] [{node_id}] AI 调用失败: {e}")
            break

        fixed_command = _clean_command(fixed_command)

        if fixed_command.strip() == command.strip():
            print(f"[AutoRepair] [{node_id}] 修复命令与原命令相同，停止")
            break

        print(f"[AutoRepair] [{node_id}] 修复命令: {fixed_command[:200]}")
        command = fixed_command
        result = await _run_sandbox(command, node_data, node_id)

    if repair_history:
        status = "ok" if not _is_execution_failed(result) else "still_failed"
        print(f"[AutoRepair] [{node_id}] {status} | {len(repair_history)} attempts")

    return command, result, repair_history


def _get_max_repair(node_data: Dict[str, Any]) -> int:
    """从节点配置读取最大修复次数。"""
    raw = node_data.get("max_repair", DEFAULT_MAX_REPAIR)
    try:
        v = int(raw)
        return max(0, min(v, 5))
    except (ValueError, TypeError):
        return DEFAULT_MAX_REPAIR


# =====================================================================
#  单工具模式
# =====================================================================

async def _execute_single_mode(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, str]:
    """单工具模式：选定一个技能 → AI 生成命令 → 沙箱执行 → AI 格式化。"""
    models = _get_models(node_data)
    params = node_data.get("model_params_setting") or {}
    temperature = float(node_data.get("temperature") or params.get("temperature", 0.3))
    max_tokens = int(node_data.get("max_tokens") or params.get("max_tokens", 2048))

    skill_id = node_data.get("skill_id") or ""
    if not skill_id:
        return {"answer": "未选择技能，无法执行。", "command": "", "raw_output": ""}

    instructions = load_skills_instructions([skill_id])
    if not instructions:
        return {"answer": f"技能 [{skill_id}] 未找到或内容为空。", "command": "", "raw_output": ""}

    # 优先使用 node_data.prompt（经过模板替换），这样上游节点数据可传入
    raw_prompt = node_data.get("prompt", "") or ""
    if raw_prompt:
        try:
            from apps.application.services.business_logic_service import _substitute_template
            question = _substitute_template(raw_prompt, context)
        except Exception:
            question = raw_prompt
    else:
        question = _get_question(context)

    # 自动注入上游节点输出（content、answer 等），确保技能可使用上游数据
    upstream_parts: List[str] = []
    _useful_fields = (".content", ".answer", ".data")
    for ctx_key, ctx_val in context.items():
        if not ctx_val or ctx_key.startswith(node_id) or ctx_key.startswith("_"):
            continue
        if any(ctx_key.endswith(f) for f in _useful_fields):
            val_str = str(ctx_val)
            # 避免重复：如果 question 中已包含该内容则跳过
            if val_str[:200] not in question[:2000]:
                upstream_parts.append(f"[上游数据 - {ctx_key}]\n{val_str}")
    if upstream_parts:
        upstream_text = "\n\n".join(upstream_parts)
        question = f"{upstream_text}\n\n{question}"

    history = _get_history_context(context)
    question_with_history = _build_question_with_history(question, history)
    print(f"\n{'#' * 60}")
    print(f"[{node_id}] Single mode | skill={skill_id} | q={question[:100]}")
    if history:
        print(f"  history: {len(history.splitlines())} lines")
    print(f"{'#' * 60}")

    # Phase 1 — AI 生成命令（工具模型）
    system_prompt = _SINGLE_CMD_SYSTEM.format(skills_instructions=instructions)
    if _PLATFORM_HINT:
        system_prompt += "\n\n" + _PLATFORM_HINT

    try:
        command = await _call_ai(
            [{"role": "system", "content": system_prompt}, {"role": "user", "content": question_with_history}],
            models["tool"], db, temperature, max_tokens,
            node_id=node_id, phase="Phase1-GenCmd",
        )
    except Exception as e:
        print(f"[{node_id}] AI 生成命令失败: {e}")
        return {"answer": f"AI 生成命令失败: {e}", "command": "", "raw_output": ""}

    command = _clean_command(command)

    # 沙箱执行（带自动修复，工具模型）
    command, result, _ = await _execute_with_auto_repair(
        command, node_data, node_id, models["tool"], db,
        temperature, max_tokens, question, instructions,
        max_repair=_get_max_repair(node_data),
    )

    if result["mode"] == "blocked":
        return {"answer": "命令因安全原因已被拦截。", "command": command, "raw_output": ""}
    if result["returncode"] == -2:
        return {"answer": "本地模式下命令不在白名单内。", "command": command, "raw_output": ""}

    raw_output = result["stdout"] or result["stderr"]

    # Phase 2 — AI 格式化结果（对话模型）
    exec_summary = f"执行命令: {command}\n返回码: {result['returncode']}\n输出:\n{raw_output}"
    if result["stderr"] and result["returncode"] != 0:
        exec_summary += f"\n错误信息:\n{result['stderr']}"

    try:
        answer = await _call_ai(
            [
                {"role": "system", "content": _RESULT_FORMAT_SYSTEM},
                {"role": "user", "content": f"我的问题: {question_with_history}\n\n命令执行结果:\n{exec_summary}"},
            ],
            models["chat"], db, 0.7, max_tokens,
            node_id=node_id, phase="Phase2-Format",
        )
    except Exception:
        answer = f"命令已执行，但生成回答失败。\n原始输出:\n{raw_output}"

    print(f"\n[{node_id}] Single mode done | answer_len={len(answer)}")
    return {"answer": answer, "command": command, "raw_output": raw_output}


# =====================================================================
#  辅助函数（供 auto_skill_executor 复用）
# =====================================================================

def _fuzzy_match_tool(tool_id: str, candidates: List[str]) -> str:
    """精确匹配或模糊匹配工具 ID。"""
    if not tool_id:
        return ""
    if tool_id in candidates:
        return tool_id
    lower = tool_id.lower()
    for c in candidates:
        if lower == c.lower():
            return c
    for c in candidates:
        if lower in c.lower() or c.lower() in lower:
            return c
    return ""


def _refresh_tool_ids(current_ids: List[str], enabled_skills: List[str], node_id: str) -> List[str]:
    """元工具执行后刷新工具列表，发现新工具自动加入。"""
    new_all = get_all_skill_ids()
    updated = list(current_ids)
    for tid in new_all:
        if tid not in updated:
            updated.append(tid)
            print(f"[{node_id}] NEW tool discovered: {tid}")
    return updated


# =====================================================================
#  主入口
# =====================================================================

async def execute_skill_node(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, str]:
    """
    技能节点执行入口。

    根据 node_data.mode 分发:
    - "single" (默认): 单工具模式（手动选择技能）
    - "agent": 自动技能模式（意图分析 → 技能匹配 → 执行）

    模型配置 (node_data):
    - model_id:       对话模型（通用回答）
    - tool_model_id:  工具模型（命令生成、代码编写，可选，默认=model_id）
    - judge_model_id: 判断模型（规划、评估，可选，默认=model_id）

    返回: {"answer": str, "command": str, "raw_output": str}
    """
    mode = node_data.get("mode", "single")

    if mode == "agent":
        from apps.skills.auto_skill_executor import execute_auto_skill_node
        return await execute_auto_skill_node(node_data, context, node_id, db)
    else:
        return await _execute_single_mode(node_data, context, node_id, db)
