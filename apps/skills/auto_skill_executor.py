"""
自动技能节点执行器：多步智能体引擎。

Stage 1: 意图分析 — 判断是否需要技能、复杂度、风险等级（带 Redis 缓存）
Stage 2: 技能匹配 — 预筛选 → AI 语义精排 → 置信度决策（带 Redis 缓存）
Stage 2c: 技能自动生成 — 当无匹配技能时自动创建
Stage 3: 多步智能体循环 — 执行 → 评估 → 决策（支持并行工具调用）
Stage 4: 结果格式化 — 将原始输出转为用户友好回答

多步执行:
  Phase 1: 执行工具（单个或并行多个）
  Phase 2: 评估结果 — done / next_tool / fix_tool / create_tool / parallel
  Phase 3: 循环 Phase 1-2，最多 max_iterations 次

工具闭环:
  创建工具（skill-creator）→ 使用工具 → 修复工具（skill-doctor）→ 重试
  新建/修复的工具自动加入技能库并立即可用。

三级模型:
  - chat_model: 对话回答、结果格式化
  - tool_model: 命令生成、技能创建/修复
  - judge_model: 意图分析、评估决策

Redis 缓存:
  - 意图分析结果缓存（5分钟 TTL）
  - 技能匹配结果缓存（5分钟 TTL）
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from apps.skills.skill_loader import (
    BUILTIN_DIR,
    list_available_skills,
    load_skills_instructions,
    get_all_skills_summary,
    get_all_skill_ids,
)
from apps.skills.skill_executor import (
    _call_ai,
    _clean_command,
    _parse_json_response,
    _execute_with_auto_repair,
    _get_question,
    _get_history_context,
    _build_question_with_history,
    _debug_log,
    _get_models,
    _is_execution_failed,
    _get_max_repair,
    _run_sandbox,
    _RESULT_FORMAT_SYSTEM,
    _AGENT_CMD_SYSTEM,
    _refresh_tool_ids,
    _fuzzy_match_tool,
    _META_TOOLS,
    _PLATFORM_HINT,
    DEFAULT_MAX_ITERATIONS,
)


# =====================================================================
#  常量与阈值
# =====================================================================

AUTO_EXECUTE_THRESHOLD = 0.7    # >= 此值：自动执行（auto 模式下）
CONFIRM_THRESHOLD = 0.3          # >= 此值但 < auto：需要确认
GENERATE_THRESHOLD = 0.3         # < 此值：触发自动生成

# Redis 缓存配置
_CACHE_PREFIX = "auto_skill"
_CACHE_TTL_INTENT = 300          # 意图缓存 5 分钟
_CACHE_TTL_MATCH = 300           # 匹配缓存 5 分钟


# =====================================================================
#  错误分类
# =====================================================================

class ErrorCategory:
    """错误分类，指导修复策略。"""
    DEPENDENCY_MISSING = "dependency_missing"
    SYNTAX_ERROR = "syntax_error"
    API_ERROR = "api_error"
    TIMEOUT = "timeout"
    PERMISSION_DENIED = "permission_denied"
    NETWORK_ERROR = "network_error"
    ENCODING_ERROR = "encoding_error"
    RUNTIME_ERROR = "runtime_error"
    SKILL_DEFECT = "skill_defect"
    UNKNOWN = "unknown"


def _classify_error(returncode: int, stdout: str, stderr: str, command: str) -> str:
    """基于输出特征分类错误类型。"""
    stderr_lower = (stderr or "").lower()
    stdout_lower = (stdout or "").lower()
    combined = stderr_lower + stdout_lower

    if any(kw in combined for kw in [
        "modulenotfounderror", "no module named",
        "importerror", "pip install",
        "command not found", "not recognized",
    ]):
        return ErrorCategory.DEPENDENCY_MISSING

    if any(kw in combined for kw in [
        "syntaxerror", "syntax error",
        "unexpected token", "invalid syntax",
    ]):
        return ErrorCategory.SYNTAX_ERROR

    if any(kw in combined for kw in [
        "401", "403", "404", "500",
        "api_key", "unauthorized", "forbidden",
    ]):
        return ErrorCategory.API_ERROR

    if returncode == -1 or "timeout" in combined or "timed out" in combined:
        return ErrorCategory.TIMEOUT

    if "permission denied" in combined or "access denied" in combined:
        return ErrorCategory.PERMISSION_DENIED

    if any(kw in combined for kw in [
        "connectionerror", "connection refused",
        "network", "dns", "resolve",
    ]):
        return ErrorCategory.NETWORK_ERROR

    if any(kw in combined for kw in [
        "unicodedecodeerror", "unicodeencodeerror",
        "codec", "encoding",
    ]):
        return ErrorCategory.ENCODING_ERROR

    if any(kw in combined for kw in [
        "runtimeerror", "typeerror", "valueerror",
        "keyerror", "indexerror", "attributeerror",
    ]):
        return ErrorCategory.RUNTIME_ERROR

    return ErrorCategory.UNKNOWN


# =====================================================================
#  提示词模板
# =====================================================================

_INTENT_ANALYSIS_SYSTEM = """\
你是一个意图分析助手。你的任务是分析用户的问题，判断是否需要调用外部技能/工具来回答。

## 背景
系统拥有一个技能库，每个技能可以执行特定的操作（如查询天气、搜索网页、处理文件、调用API等）。
你需要判断用户的问题是否需要这些技能，还是可以直接用知识回答。

## 可用技能概览
{skills_summary}

## 判断规则
1. **direct_answer**: 以下情况不需要技能：
   - 常识性问题（如"什么是人工智能"）
   - 创作类任务（如"写一首诗"、"翻译这段话"）
   - 概念解释（如"TCP和UDP的区别"）
   - 数学计算（如"123 × 456"）
   - 代码生成/解释（如"写一个排序算法"）
   注意：如果有对话历史，直接回答时必须参考历史内容。

2. **use_skill**: 以下情况需要技能：
   - 需要获取实时/外部数据（如"今天星期几、几点了"、"今天天气"、"股票价格"）
   - 需要执行系统操作（如"列出文件"、"查看磁盘"、"发送邮件"）
   - 需要调用外部API（如"搜索xxx"、"查询xxx"）
   - 需要处理本地文件（如"朗读这段文字"、"转换图片"）

3. **clarify**: 以下情况需要澄清：
   - 问题太模糊无法判断（如"帮我处理一下"）
   - 有歧义的请求（如"搜一下"——搜什么？在哪搜？）

## 复杂度评估
- **simple**: 单步操作，一个技能即可完成
- **moderate**: 可能需要2-3步或组合使用技能
- **complex**: 多步骤、多依赖、可能需要创建新技能

## 风险评估
- **low**: 只读操作、查询类、纯计算
- **medium**: 会产生副作用但可撤销（如创建文件、发送消息）
- **high**: 不可逆操作、涉及敏感数据、系统级操作

## 输出格式（严格 JSON）
{{"intent_type": "use_skill|direct_answer|clarify", "complexity": "simple|moderate|complex", "risk_level": "low|medium|high", "keywords": ["关键词1", "关键词2"], "description": "一句话描述用户意图", "preferred_skill_hint": ""}}"""


_SKILL_MATCH_SYSTEM = """\
你是一个技能匹配助手。根据用户的意图分析结果，从技能库中选择最合适的技能。

## 用户意图
{intent_analysis_json}

## 完整技能列表
{skills_summary_with_examples}

## 匹配规则
1. 优先选择功能描述与用户意图最接近的技能
2. 参考技能的示例用法（"用户: xxx"行），看是否覆盖当前场景
3. 如果多个技能都可能匹配，按相关度排序选出 top-3
4. 每个候选给出置信度分数（0.0~1.0）：
   - 1.0: 完美匹配，技能描述和示例完全覆盖用户需求
   - 0.8: 高度匹配，技能功能涵盖用户需求的核心部分
   - 0.5: 部分匹配，技能可能能完成但不确定
   - 0.3: 低匹配，需要大幅调整才能使用
   - 0.0: 完全不匹配
5. 如果没有任何技能的置信度 >= 0.3，返回空列表

## 输出格式（严格 JSON）
{{"candidates": [{{"skill_id": "技能ID", "confidence": 0.85, "reason": "匹配理由"}}, ...], "best_match": "最佳技能ID或null", "best_confidence": 0.85, "no_match_reason": "如果无匹配，解释为什么"}}"""


_SKILL_GENERATE_SYSTEM = """\
你是一个技能生成助手。当现有技能库无法满足用户需求时，你需要设计一个新技能的 SKILL.md。

## 用户需求
意图描述: {intent_description}
关键词: {keywords}
原始问题: {question}

## 现有技能列表（避免重复）
{existing_skill_ids}

## SKILL.md 格式规范
技能必须包含 YAML frontmatter 和 Markdown 正文：

---
name: 技能中文名称
emoji: （选择合适的 emoji）
description: 技能的功能描述（英文+中文，便于匹配）
requires: [可选：依赖的工具列表，如 curl, python3]
---

## 技能名称

### 概述
简要描述技能的功能和适用场景。

### 使用场景
- 用户: "示例问题1" -> 使用此技能的场景
- 用户: "示例问题2" -> 使用此技能的场景

### 执行指南
详细说明如何生成可执行命令。包括：
1. 必要的 API 端点或命令格式
2. 参数说明
3. 输出格式
4. 错误处理建议

### 注意事项
- 安全限制
- 已知局限

## 生成规则
1. 技能 ID 用小写字母 + 连字符，如 web-search、stock-price
2. 技能描述要涵盖所有相关的触发场景
3. 执行指南必须能指导 AI 生成可直接运行的命令
4. 优先使用 Python（python -c '...'）或 curl 命令
5. 如果需要 pip 依赖，在指南中说明

## 输出格式
你的输出必须是严格的 JSON：
{{"skill_id": "新技能的ID（小写+连字符）", "skill_md": "完整的 SKILL.md 文件内容（包含 YAML frontmatter）"}}"""


# ---- 智能体评估提示词 ----
_AGENT_EVAL_SYSTEM = """\
你是一个任务评估助手。分析当前的执行结果，判断用户的问题是否已得到完整解答。

## 用户问题
{question}

## 已执行的工具和结果
{execution_history}

## 可用工具列表（尚未使用）
{available_tools}

## 评估规则
1. **done**: 执行结果已经能够回答用户的问题（即使结果不完美，也优先完成）
2. **next_tool**: 还需要一个额外的工具来补充信息（必须指定 tool_id）
3. **next_tools_parallel**: 需要同时使用多个互不依赖的工具（必须指定 tool_ids 列表）
4. **fix_tool**: 工具的 SKILL.md 存在缺陷导致命令执行失败，需要修复（指定 fix_target）
5. **create_tool**: 没有现有工具能满足需求，需要创建新工具

## 决策优先级
- 如果执行成功且输出包含有用信息 → done
- 如果执行成功但信息不完整，且有其他工具可补充 → next_tool 或 next_tools_parallel
- 如果执行失败且错误指向 SKILL.md 中的 API/格式问题 → fix_tool
- 如果执行失败且没有合适的替代工具 → create_tool
- 宁可返回 done 也不要无意义地重试

## 输出格式（严格 JSON）
{{"action": "done|next_tool|next_tools_parallel|fix_tool|create_tool", "reason": "一句话说明决策理由", "tool_id": "下一个工具ID（next_tool时必填，否则为空字符串）", "tool_ids": ["工具ID列表（next_tools_parallel时必填，否则为空列表）"], "fix_target": "需要修复的技能ID（fix_tool时必填，否则为空字符串）", "summary": "当前进度的简短总结"}}"""


# ---- 技能修复提示词 ----
_SKILL_FIX_SYSTEM = """\
你是一个技能修复助手。工具执行失败，原因可能是 SKILL.md 中的指南有误（API 地址错误、命令格式有误等）。
请分析错误信息并生成修复后的完整 SKILL.md 内容。

## 失败的技能 ID
{skill_id}

## 原始 SKILL.md 内容
{original_skill_md}

## 执行错误信息
命令: {command}
返回码: {returncode}
标准输出: {stdout}
标准错误: {stderr}

## 修复规则
1. 只修复导致命令失败的部分（API 地址、参数格式、命令模板等）
2. 保持 YAML frontmatter 格式不变
3. 保持技能的核心功能不变
4. 输出完整的修复后 SKILL.md 内容（包含 YAML frontmatter）
5. 不要包含 JSON 包装，直接输出 SKILL.md 内容"""


# =====================================================================
#  Redis 缓存
# =====================================================================

def _cache_key(category: str, *parts: str) -> str:
    """生成缓存键。"""
    raw = ":".join(parts)
    digest = hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]
    return f"{_CACHE_PREFIX}:{category}:{digest}"


async def _get_cached(key: str) -> Optional[Any]:
    """从 Redis 读取缓存，失败返回 None。"""
    try:
        from apps.common.cache.redis_cache import get_cache_manager
        cache = await get_cache_manager()
        return await cache.get(key)
    except Exception:
        return None


async def _set_cached(key: str, value: Any, ttl: int = 300) -> None:
    """写入 Redis 缓存，失败静默忽略。"""
    try:
        from apps.common.cache.redis_cache import get_cache_manager
        cache = await get_cache_manager()
        await cache.set(key, value, expire=ttl)
    except Exception:
        pass


# =====================================================================
#  Stage 1: 意图分析
# =====================================================================

async def _analyze_intent(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """Stage 1: 分析用户意图（带 Redis 缓存）。"""
    models = _get_models(node_data)
    temperature = float(node_data.get("temperature", 0.3))
    max_tokens = int(node_data.get("max_tokens", 2048))

    question = _get_question(context)
    history = _get_history_context(context)
    question_with_history = _build_question_with_history(question, history)

    # 检查 Redis 缓存
    cache_key = _cache_key("intent", question)
    cached = await _get_cached(cache_key)
    if cached and isinstance(cached, dict):
        _debug_log(node_id, "Stage1-Intent", "CACHE_HIT", json.dumps(cached, ensure_ascii=False))
        return cached

    # 获取技能概要供意图分析参考
    enabled_skills = node_data.get("enabled_skills") or []
    skill_scope = node_data.get("skill_scope", "all")
    if skill_scope == "selected" and enabled_skills:
        skills_summary = get_all_skills_summary(enabled_ids=enabled_skills)
    else:
        skills_summary = get_all_skills_summary()

    system_prompt = _INTENT_ANALYSIS_SYSTEM.format(skills_summary=skills_summary)

    try:
        result_text = await _call_ai(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question_with_history},
            ],
            models["judge"], db, temperature, max_tokens,
            node_id=node_id, phase="Stage1-Intent",
        )
    except Exception as e:
        _debug_log(node_id, "Stage1-Intent", "ERROR", str(e))
        return {
            "intent_type": "use_skill",
            "complexity": "simple",
            "risk_level": "low",
            "keywords": [],
            "description": question[:200],
            "preferred_skill_hint": "",
        }

    intent = _parse_json_response(result_text)

    # 确保必要字段存在
    intent.setdefault("intent_type", "use_skill")
    intent.setdefault("complexity", "simple")
    intent.setdefault("risk_level", "low")
    intent.setdefault("keywords", [])
    intent.setdefault("description", question[:200])
    intent.setdefault("preferred_skill_hint", "")

    # 兼容 _parse_json_response 默认行为
    if "action" in intent and "intent_type" not in intent:
        action = intent.pop("action")
        if action == "answer":
            intent["intent_type"] = "direct_answer"
        elif action == "clarify":
            intent["intent_type"] = "clarify"
        else:
            intent["intent_type"] = "use_skill"

    _debug_log(node_id, "Stage1-Intent", "RESULT",
               json.dumps(intent, ensure_ascii=False, indent=2))

    # 写入缓存
    await _set_cached(cache_key, intent, _CACHE_TTL_INTENT)

    return intent


# =====================================================================
#  Stage 2: 技能匹配
# =====================================================================

def _prefilter_skills(
    keywords: List[str],
    skill_hint: str,
    all_skills: List[Dict],
    max_candidates: int = 15,
) -> List[Dict]:
    """
    Layer 1: 基于关键词的快速预筛选。
    返回按分数降序排列的前 max_candidates 个技能。
    """
    scored: List[tuple] = []

    for skill in all_skills:
        score = 0
        sid = skill["id"].lower()
        sname = skill.get("name", "").lower()
        sdesc = skill.get("description", "").lower()

        if skill_hint and skill_hint.lower() == sid:
            score += 100

        for kw in keywords:
            kw_lower = kw.lower()
            if kw_lower in sname:
                score += 3
            if kw_lower in sdesc:
                score += 2
            if kw_lower in sid:
                score += 1

        if score > 0:
            scored.append((score, skill))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [s[1] for s in scored[:max_candidates]]


async def _semantic_rank(
    intent: Dict[str, Any],
    candidates: List[Dict],
    question: str,
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Layer 2: AI 语义精排。
    返回匹配结果 dict 包含 candidates, best_match, best_confidence。
    """
    models = _get_models(node_data)
    temperature = float(node_data.get("temperature", 0.3))
    max_tokens = int(node_data.get("max_tokens", 2048))

    enabled_skills = node_data.get("enabled_skills") or []
    skill_scope = node_data.get("skill_scope", "all")
    if skill_scope == "selected" and enabled_skills:
        skills_summary = get_all_skills_summary(enabled_ids=enabled_skills)
    else:
        if candidates:
            candidate_ids = [c["id"] for c in candidates]
            skills_summary = get_all_skills_summary(enabled_ids=candidate_ids)
        else:
            skills_summary = get_all_skills_summary()

    intent_json = json.dumps(intent, ensure_ascii=False)
    system_prompt = _SKILL_MATCH_SYSTEM.format(
        intent_analysis_json=intent_json,
        skills_summary_with_examples=skills_summary,
    )

    user_prompt = (
        f"请为以下意图匹配最合适的技能：\n"
        f"意图描述: {intent.get('description', '')}\n"
        f"关键词: {', '.join(intent.get('keywords', []))}\n"
        f"用户原始问题: {question}"
    )

    try:
        result_text = await _call_ai(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            models["judge"], db, temperature, max_tokens,
            node_id=node_id, phase="Stage2-Match",
        )
    except Exception as e:
        _debug_log(node_id, "Stage2-Match", "ERROR", str(e))
        return {
            "candidates": [],
            "best_match": None,
            "best_confidence": 0.0,
            "no_match_reason": f"AI 匹配调用失败: {e}",
        }

    match_result = _parse_json_response(result_text)
    match_result.setdefault("candidates", [])
    match_result.setdefault("best_match", None)
    match_result.setdefault("best_confidence", 0.0)
    match_result.setdefault("no_match_reason", "")

    # 验证 best_match
    all_ids = get_all_skill_ids()
    if match_result["best_match"] and match_result["best_match"] not in all_ids:
        found = _fuzzy_match_tool(match_result["best_match"], all_ids)
        match_result["best_match"] = found or None
        if not found:
            match_result["best_confidence"] = 0.0

    _debug_log(node_id, "Stage2-Match", "RESULT",
               json.dumps(match_result, ensure_ascii=False, indent=2))

    return match_result


async def _match_skill(
    intent: Dict[str, Any],
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Stage 2 完整流程: 预筛选 → AI 精排 → 决策（带 Redis 缓存）。
    返回: {best_match, best_confidence, candidates, is_generated, decision}
    """
    question = intent.get("description", "")

    # 检查 Redis 缓存
    cache_key = _cache_key("match", question, intent.get("intent_type", ""))
    cached = await _get_cached(cache_key)
    if cached and isinstance(cached, dict) and cached.get("best_match"):
        _debug_log(node_id, "Stage2-Match", "CACHE_HIT",
                   json.dumps(cached, ensure_ascii=False))
        return cached

    # 获取所有可用技能元数据
    all_skills = list_available_skills()

    # 过滤技能范围
    enabled_skills = node_data.get("enabled_skills") or []
    skill_scope = node_data.get("skill_scope", "all")
    if skill_scope == "selected" and enabled_skills:
        all_skills = [s for s in all_skills if s["id"] in enabled_skills]

    # Layer 1: 预筛选
    keywords = intent.get("keywords", [])
    skill_hint = intent.get("preferred_skill_hint", "")
    prefiltered = _prefilter_skills(keywords, skill_hint, all_skills)

    _debug_log(node_id, "Stage2-Prefilter", "INFO",
               f"预筛选: {len(all_skills)} -> {len(prefiltered)} 个候选\n"
               f"候选: {[s['id'] for s in prefiltered]}")

    candidates_for_rank = prefiltered if prefiltered else all_skills

    # Layer 2: AI 语义精排
    match_result = await _semantic_rank(
        intent, candidates_for_rank, question, node_data, node_id, db
    )

    # Layer 3: 决策
    best_confidence = float(match_result.get("best_confidence", 0.0))
    execution_mode = node_data.get("execution_mode", "auto")
    auto_threshold = float(node_data.get("auto_threshold", AUTO_EXECUTE_THRESHOLD))
    risk_level = intent.get("risk_level", "low")

    decision = _make_match_decision(
        best_confidence, risk_level, execution_mode, auto_threshold,
    )

    match_result["decision"] = decision
    match_result["is_generated"] = False

    _debug_log(node_id, "Stage2-Decision", "INFO",
               f"decision={decision} | confidence={best_confidence} | "
               f"risk={risk_level} | mode={execution_mode} | threshold={auto_threshold}")

    # 如果决策是 "generate"，尝试自动生成技能
    if decision == "generate":
        allow_auto_generate = node_data.get("allow_auto_generate", True)
        if allow_auto_generate:
            generated = await _auto_generate_skill(intent, question, node_data, node_id, db)
            if generated:
                match_result["best_match"] = generated["skill_id"]
                match_result["best_confidence"] = 0.6
                match_result["is_generated"] = True
                match_result["decision"] = "execute"
                _debug_log(node_id, "Stage2c-Generate", "INFO",
                           f"自动生成技能: {generated['skill_id']}")
        else:
            _debug_log(node_id, "Stage2", "INFO",
                       "无匹配且不允许自动生成，将返回提示")

    # 写入缓存（仅缓存有匹配结果的情况）
    if match_result.get("best_match"):
        await _set_cached(cache_key, match_result, _CACHE_TTL_MATCH)

    return match_result


def _make_match_decision(
    best_confidence: float,
    risk_level: str,
    execution_mode: str,
    auto_threshold: float = AUTO_EXECUTE_THRESHOLD,
    confirm_threshold: float = CONFIRM_THRESHOLD,
) -> str:
    """决策逻辑。返回: "execute" | "confirm" | "generate" """
    if risk_level == "high":
        if best_confidence >= confirm_threshold:
            return "confirm"
        return "generate"

    if execution_mode == "confirm":
        if best_confidence >= confirm_threshold:
            return "confirm"
        return "generate"

    if best_confidence >= auto_threshold:
        return "execute"
    elif best_confidence >= confirm_threshold:
        return "confirm"
    else:
        return "generate"


# =====================================================================
#  Stage 2c: 技能自动生成
# =====================================================================

def _validate_generated_skill(skill_md_content: str) -> Tuple[bool, List[str]]:
    """验证生成的 SKILL.md 内容。返回: (是否通过, 错误列表)"""
    errors: List[str] = []

    if not skill_md_content.startswith("---"):
        errors.append("缺少 YAML frontmatter 开头标记 '---'")
        return False, errors

    parts = skill_md_content.split("---", 2)
    if len(parts) < 3:
        errors.append("YAML frontmatter 格式不完整")
        return False, errors

    try:
        meta = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError as e:
        errors.append(f"YAML 解析错误: {e}")
        return False, errors

    if not meta.get("name"):
        errors.append("缺少 name 字段")
    if not meta.get("description"):
        errors.append("缺少 description 字段")

    name = meta.get("name", "")
    if len(name) > 64:
        errors.append(f"name 过长: {len(name)} > 64 字符")

    body = parts[2].strip()
    if len(body) < 50:
        errors.append(f"body 内容过短: {len(body)} < 50 字符")

    return len(errors) == 0, errors


def _extract_skill_id(skill_md: str, intent: Dict[str, Any]) -> str:
    """从生成的 SKILL.md 或意图中提取 skill_id。"""
    import re
    if skill_md.startswith("---"):
        parts = skill_md.split("---", 2)
        if len(parts) >= 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
                name = meta.get("name", "")
                if name:
                    keywords = intent.get("keywords", [])
                    if keywords:
                        sid = "-".join(kw.lower() for kw in keywords[:3])
                        sid = re.sub(r'[^a-z0-9\-]', '', sid)
                        if sid:
                            return sid
            except yaml.YAMLError:
                pass

    keywords = intent.get("keywords", [])
    if keywords:
        import re as re2
        sid = "-".join(kw.lower() for kw in keywords[:3])
        sid = re2.sub(r'[^a-z0-9\-]', '', sid)
        if sid:
            return sid

    return f"auto-skill-{int(time.time()) % 100000}"


async def _auto_generate_skill(
    intent: Dict[str, Any],
    question: str,
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Optional[Dict[str, str]]:
    """
    Stage 2c: 自动生成技能。
    返回: {"skill_id": str, "skill_md": str} 或 None。
    """
    models = _get_models(node_data)
    temperature = float(node_data.get("temperature", 0.3))
    max_tokens = int(node_data.get("max_tokens", 4096))

    existing_ids = get_all_skill_ids()

    system_prompt = _SKILL_GENERATE_SYSTEM.format(
        intent_description=intent.get("description", ""),
        keywords=", ".join(intent.get("keywords", [])),
        question=question[:500],
        existing_skill_ids=", ".join(existing_ids),
    )

    try:
        result_text = await _call_ai(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"请为以下需求生成技能:\n{question}"},
            ],
            models["tool"], db, temperature, max_tokens,
            node_id=node_id, phase="Stage2c-Generate",
        )
    except Exception as e:
        _debug_log(node_id, "Stage2c-Generate", "ERROR", str(e))
        return None

    parsed = _parse_json_response(result_text)
    skill_id = parsed.get("skill_id", "")
    skill_md = parsed.get("skill_md", "")

    if not skill_md and result_text.strip().startswith("---"):
        skill_md = result_text.strip()
        skill_id = _extract_skill_id(skill_md, intent)

    if not skill_md:
        _debug_log(node_id, "Stage2c-Generate", "ERROR", "AI 未返回有效的 SKILL.md 内容")
        return None

    if not skill_id:
        skill_id = _extract_skill_id(skill_md, intent)

    # 验证
    valid, errors = _validate_generated_skill(skill_md)
    if not valid:
        _debug_log(node_id, "Stage2c-Validate", "WARN",
                   f"验证失败: {errors}\n尝试修复...")
        try:
            fix_prompt = (
                f"以下 SKILL.md 内容有错误，请修复后输出完整内容（只输出 SKILL.md 内容，不要其他）：\n\n"
                f"错误: {'; '.join(errors)}\n\n"
                f"原始内容:\n{skill_md}"
            )
            skill_md = await _call_ai(
                [{"role": "user", "content": fix_prompt}],
                models["tool"], db, temperature, max_tokens,
                node_id=node_id, phase="Stage2c-Fix",
            )
            skill_md = skill_md.strip()
            valid, errors = _validate_generated_skill(skill_md)
        except Exception:
            pass

        if not valid:
            _debug_log(node_id, "Stage2c-Validate", "ERROR",
                       f"修复后仍验证失败: {errors}")
            return None

    # 写入文件系统
    skill_dir = BUILTIN_DIR / skill_id
    try:
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
        _debug_log(node_id, "Stage2c-Write", "INFO",
                   f"技能写入: {skill_dir / 'SKILL.md'}")
    except Exception as e:
        _debug_log(node_id, "Stage2c-Write", "ERROR", f"写入失败: {e}")
        return None

    return {"skill_id": skill_id, "skill_md": skill_md}


# =====================================================================
#  Stage 3: 执行原语
# =====================================================================

async def _execute_matched_skill(
    match_result: Dict[str, Any],
    context: Dict[str, Any],
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    执行单个匹配的技能：加载技能指南 → AI 生成命令 → 沙箱执行（带自修复）。
    返回: {"status", "command", "raw_output", "returncode", "error_category", "tool_id"}
    """
    models = _get_models(node_data)
    temperature = float(node_data.get("temperature", 0.3))
    max_tokens = int(node_data.get("max_tokens", 2048))

    skill_id = match_result.get("best_match", "")
    if not skill_id:
        return {
            "status": "failed",
            "command": "",
            "raw_output": "",
            "returncode": -1,
            "error_category": "no_skill",
            "tool_id": "",
        }

    instructions = load_skills_instructions([skill_id])
    if not instructions:
        return {
            "status": "failed",
            "command": "",
            "raw_output": f"技能 [{skill_id}] 未找到或内容为空。",
            "returncode": -1,
            "error_category": "skill_not_found",
            "tool_id": skill_id,
        }

    question = _get_question(context)
    history = _get_history_context(context)
    question_with_history = _build_question_with_history(question, history)

    # 构建执行上下文（包含之前步骤的结果）
    exec_ctx = _build_execution_context(context, node_id)

    cmd_system = _AGENT_CMD_SYSTEM.format(
        execution_context=exec_ctx,
        skills_instructions=instructions,
    )
    if _PLATFORM_HINT:
        cmd_system += "\n\n" + _PLATFORM_HINT

    try:
        command = await _call_ai(
            [
                {"role": "system", "content": cmd_system},
                {"role": "user", "content": question_with_history},
            ],
            models["tool"], db, temperature, max_tokens,
            node_id=node_id, phase=f"Stage3-GenCmd({skill_id})",
        )
    except Exception as e:
        return {
            "status": "failed",
            "command": "",
            "raw_output": f"AI 生成命令失败: {e}",
            "returncode": -1,
            "error_category": "ai_error",
            "tool_id": skill_id,
        }

    command = _clean_command(command)

    # 沙箱执行（带自动修复）
    command, result, repair_history = await _execute_with_auto_repair(
        command, node_data, node_id, models["tool"], db,
        temperature, max_tokens, question, instructions,
        max_repair=_get_max_repair(node_data),
    )

    if result.get("mode") == "blocked":
        return {
            "status": "blocked",
            "command": command,
            "raw_output": "命令因安全原因已被拦截。",
            "returncode": -3,
            "error_category": "blocked",
            "tool_id": skill_id,
        }

    raw_output = result.get("stdout") or result.get("stderr") or ""
    returncode = result.get("returncode", -1)
    status = "ok" if returncode == 0 else "failed"

    error_category = ""
    if status == "failed":
        error_category = _classify_error(
            returncode, result.get("stdout", ""), result.get("stderr", ""), command
        )

    return {
        "status": status,
        "command": command,
        "raw_output": raw_output,
        "returncode": returncode,
        "error_category": error_category,
        "tool_id": skill_id,
    }


def _build_execution_context(context: Dict[str, Any], node_id: str) -> str:
    """从上下文中构建已执行步骤的摘要，供后续命令生成参考。"""
    parts: List[str] = []
    # 查找当前节点之前步骤的输出
    for key, val in context.items():
        if key.startswith(f"{node_id}.") and key.endswith(".output") and val:
            tool_name = key.replace(f"{node_id}.", "").replace(".output", "")
            parts.append(f"[{tool_name}] 输出:\n{str(val)[:500]}")

    if not parts:
        return ""

    return "## 已执行步骤的结果\n\n" + "\n\n".join(parts)


async def _execute_parallel_tools(
    tool_ids: List[str],
    context: Dict[str, Any],
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> List[Dict[str, Any]]:
    """并行执行多个工具，返回所有结果列表。"""
    if not tool_ids:
        return []

    async def _run_one(tid: str) -> Dict[str, Any]:
        match_result = {"best_match": tid}
        try:
            return await _execute_matched_skill(match_result, context, node_data, node_id, db)
        except Exception as e:
            return {
                "status": "failed",
                "command": "",
                "raw_output": str(e),
                "returncode": -1,
                "error_category": "runtime_error",
                "tool_id": tid,
            }

    _debug_log(node_id, "ParallelExec", "INFO",
               f"并行执行 {len(tool_ids)} 个工具: {tool_ids}")

    results = await asyncio.gather(*[_run_one(tid) for tid in tool_ids])

    for i, r in enumerate(results):
        if "tool_id" not in r:
            r["tool_id"] = tool_ids[i]

    _debug_log(node_id, "ParallelExec", "RESULT",
               "\n".join(f"  [{r.get('tool_id')}] status={r.get('status')}" for r in results))

    return list(results)


# =====================================================================
#  Stage 3b: 智能体循环（评估 + 多步执行）
# =====================================================================

async def _evaluate_execution(
    question: str,
    execution_history: List[Dict[str, Any]],
    all_tool_ids: List[str],
    used_tools: set,
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """评估当前执行结果，决定下一步动作。"""
    models = _get_models(node_data)
    temperature = float(node_data.get("temperature", 0.3))
    max_tokens = int(node_data.get("max_tokens", 2048))

    # 构建执行历史文本
    history_parts: List[str] = []
    for h in execution_history:
        entry = (
            f"工具: {h.get('tool_id', '?')}\n"
            f"状态: {h.get('status', '?')}\n"
            f"命令: {h.get('command', '')}\n"
            f"输出: {h.get('raw_output', '')[:800]}"
        )
        if h.get("error_category"):
            entry += f"\n错误类型: {h['error_category']}"
        history_parts.append(entry)
    history_text = "\n---\n".join(history_parts)

    # 构建可用工具列表（排除已使用的）
    available = [tid for tid in all_tool_ids if tid not in used_tools]
    available_text = ", ".join(available) if available else "(无更多可用工具)"

    system_prompt = _AGENT_EVAL_SYSTEM.format(
        question=question[:500],
        execution_history=history_text,
        available_tools=available_text,
    )

    try:
        result_text = await _call_ai(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "请评估当前执行结果并决定下一步。"},
            ],
            models["judge"], db, temperature, max_tokens,
            node_id=node_id, phase="Evaluate",
        )
    except Exception as e:
        _debug_log(node_id, "Evaluate", "ERROR", str(e))
        return {"action": "done", "reason": f"评估失败: {e}", "summary": ""}

    eval_result = _parse_json_response(result_text)
    eval_result.setdefault("action", "done")
    eval_result.setdefault("reason", "")
    eval_result.setdefault("tool_id", "")
    eval_result.setdefault("tool_ids", [])
    eval_result.setdefault("fix_target", "")
    eval_result.setdefault("summary", "")

    _debug_log(node_id, "Evaluate", "RESULT",
               json.dumps(eval_result, ensure_ascii=False, indent=2))

    return eval_result


async def _fix_skill_md(
    skill_id: str,
    exec_result: Dict[str, Any],
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> bool:
    """修复失败技能的 SKILL.md。返回是否修复成功。"""
    models = _get_models(node_data)
    temperature = float(node_data.get("temperature", 0.3))
    max_tokens = int(node_data.get("max_tokens", 4096))

    # 读取原始 SKILL.md
    skill_dir = BUILTIN_DIR / skill_id
    md_path = skill_dir / "SKILL.md"
    if not md_path.is_file():
        _debug_log(node_id, "FixSkill", "ERROR", f"技能文件不存在: {md_path}")
        return False

    try:
        original_md = md_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        _debug_log(node_id, "FixSkill", "ERROR", f"读取失败: {e}")
        return False

    system_prompt = _SKILL_FIX_SYSTEM.format(
        skill_id=skill_id,
        original_skill_md=original_md[:3000],
        command=exec_result.get("command", "")[:500],
        returncode=exec_result.get("returncode", -1),
        stdout=(exec_result.get("raw_output", "") or "")[:1000],
        stderr="",
    )

    try:
        fixed_md = await _call_ai(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "请修复这个技能的 SKILL.md。"},
            ],
            models["tool"], db, temperature, max_tokens,
            node_id=node_id, phase=f"FixSkill({skill_id})",
        )
    except Exception as e:
        _debug_log(node_id, "FixSkill", "ERROR", f"AI 修复失败: {e}")
        return False

    fixed_md = fixed_md.strip()

    # 去除可能的 markdown 代码块包裹
    if fixed_md.startswith("```"):
        lines = fixed_md.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        fixed_md = "\n".join(lines).strip()

    # 验证修复后的内容
    valid, errors = _validate_generated_skill(fixed_md)
    if not valid:
        _debug_log(node_id, "FixSkill", "ERROR", f"修复后验证失败: {errors}")
        return False

    # 写回
    try:
        md_path.write_text(fixed_md, encoding="utf-8")
        _debug_log(node_id, "FixSkill", "INFO", f"技能 [{skill_id}] 修复成功")
        return True
    except Exception as e:
        _debug_log(node_id, "FixSkill", "ERROR", f"写回失败: {e}")
        return False


async def _agent_loop(
    initial_match: Dict[str, Any],
    intent: Dict[str, Any],
    context: Dict[str, Any],
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    多步智能体执行循环。

    流程: 执行 → 评估 → 决策 → 继续/结束
    最多 max_iterations 次。

    返回:
        {
            "execution_history": [...],
            "all_output": str,
            "last_command": str,
            "last_output": str,
            "last_status": str,
            "used_tools": [str],
            "iterations": int,
        }
    """
    max_iterations = int(node_data.get("max_iterations", DEFAULT_MAX_ITERATIONS))
    question = _get_question(context)

    execution_history: List[Dict[str, Any]] = []
    all_tool_ids = get_all_skill_ids()
    used_tools: set = set()

    # 当前要执行的工具
    current_tool: Optional[str] = initial_match.get("best_match", "")
    pending_parallel: Optional[List[str]] = None

    for iteration in range(max_iterations):
        # ---- Phase 1: 执行 ----
        if pending_parallel:
            # 并行执行多个工具
            print(f"[{node_id}] AgentLoop iter={iteration + 1}/{max_iterations} "
                  f"parallel={pending_parallel}")
            results = await _execute_parallel_tools(
                pending_parallel, context, node_data, node_id, db,
            )
            for r in results:
                tid = r.get("tool_id", "")
                used_tools.add(tid)
                execution_history.append(r)
                context[f"{node_id}.{tid}.output"] = r.get("raw_output", "")
            pending_parallel = None
            current_tool = None

        elif current_tool:
            # 单工具执行
            print(f"[{node_id}] AgentLoop iter={iteration + 1}/{max_iterations} "
                  f"tool={current_tool}")
            match_result = {"best_match": current_tool}
            exec_result = await _execute_matched_skill(
                match_result, context, node_data, node_id, db,
            )
            exec_result["tool_id"] = current_tool
            used_tools.add(current_tool)
            execution_history.append(exec_result)
            context[f"{node_id}.{current_tool}.output"] = exec_result.get("raw_output", "")
            current_tool = None

        else:
            # 没有要执行的工具，退出
            break

        # ---- Phase 2: 评估 ----
        # 简单任务或最后一轮不做评估
        if intent.get("complexity") == "simple" or iteration >= max_iterations - 1:
            break

        eval_result = await _evaluate_execution(
            question, execution_history, all_tool_ids, used_tools,
            node_data, node_id, db,
        )

        action = eval_result.get("action", "done")

        # ---- Phase 3: 根据评估结果决策 ----
        if action == "done":
            break

        elif action == "next_tool":
            next_id = eval_result.get("tool_id", "")
            matched = _fuzzy_match_tool(next_id, all_tool_ids)
            if matched:
                current_tool = matched
            else:
                _debug_log(node_id, "AgentLoop", "WARN",
                           f"评估建议 next_tool={next_id}，但未在技能库中找到")
                break

        elif action == "next_tools_parallel":
            raw_ids = eval_result.get("tool_ids", [])
            valid_ids = []
            for tid in raw_ids:
                matched = _fuzzy_match_tool(tid, all_tool_ids)
                if matched and matched not in used_tools:
                    valid_ids.append(matched)
            if valid_ids:
                pending_parallel = valid_ids
            else:
                _debug_log(node_id, "AgentLoop", "WARN",
                           f"评估建议 parallel={raw_ids}，但无有效工具")
                break

        elif action == "fix_tool":
            fix_target = eval_result.get("fix_target", "")
            if not fix_target and execution_history:
                fix_target = execution_history[-1].get("tool_id", "")
            if fix_target:
                last_exec = execution_history[-1] if execution_history else {}
                fixed = await _fix_skill_md(
                    fix_target, last_exec, node_data, node_id, db,
                )
                if fixed:
                    # 修复后重新执行
                    current_tool = fix_target
                    # 从 used_tools 中移除以允许重试
                    used_tools.discard(fix_target)
                else:
                    _debug_log(node_id, "AgentLoop", "WARN",
                               f"修复 [{fix_target}] 失败，停止循环")
                    break
            else:
                break

        elif action == "create_tool":
            generated = await _auto_generate_skill(
                intent, question, node_data, node_id, db,
            )
            if generated:
                new_id = generated["skill_id"]
                all_tool_ids = _refresh_tool_ids(all_tool_ids, [], node_id)
                current_tool = new_id
            else:
                _debug_log(node_id, "AgentLoop", "WARN", "自动创建工具失败，停止循环")
                break

        else:
            _debug_log(node_id, "AgentLoop", "WARN", f"未知 action={action}，停止循环")
            break

    # 汇总结果
    last_exec = execution_history[-1] if execution_history else {}
    all_output = "\n\n".join(
        f"[{h.get('tool_id', '?')}] {h.get('raw_output', '')}"
        for h in execution_history
    )

    return {
        "execution_history": execution_history,
        "all_output": all_output,
        "last_command": last_exec.get("command", ""),
        "last_output": last_exec.get("raw_output", ""),
        "last_status": last_exec.get("status", "unknown"),
        "used_tools": list(used_tools),
        "iterations": len(execution_history),
    }


# =====================================================================
#  Stage 4: 结果格式化
# =====================================================================

async def _format_result(
    exec_result: Dict[str, Any],
    context: Dict[str, Any],
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> str:
    """Stage 4: 将单步执行结果格式化为用户友好回答。"""
    models = _get_models(node_data)
    max_tokens = int(node_data.get("max_tokens", 2048))

    question = _get_question(context)
    history = _get_history_context(context)
    question_with_history = _build_question_with_history(question, history)

    command = exec_result.get("command", "")
    raw_output = exec_result.get("raw_output", "")
    returncode = exec_result.get("returncode", 0)
    status = exec_result.get("status", "ok")

    exec_summary = f"执行命令: {command}\n返回码: {returncode}\n状态: {status}\n输出:\n{raw_output}"
    if status == "failed" and exec_result.get("error_category"):
        exec_summary += f"\n错误类型: {exec_result['error_category']}"

    try:
        answer = await _call_ai(
            [
                {"role": "system", "content": _RESULT_FORMAT_SYSTEM},
                {"role": "user", "content": f"我的问题: {question_with_history}\n\n命令执行结果:\n{exec_summary}"},
            ],
            models["chat"], db, 0.7, max_tokens,
            node_id=node_id, phase="Stage4-Format",
        )
    except Exception:
        if status == "ok" and raw_output:
            answer = f"命令已执行。原始输出:\n{raw_output}"
        else:
            answer = f"命令执行{'成功' if status == 'ok' else '失败'}。\n原始输出:\n{raw_output}"

    return answer


async def _format_agent_result(
    agent_result: Dict[str, Any],
    context: Dict[str, Any],
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> str:
    """Stage 4: 将多步智能体执行结果格式化为用户友好回答。"""
    models = _get_models(node_data)
    max_tokens = int(node_data.get("max_tokens", 2048))

    question = _get_question(context)
    history = _get_history_context(context)
    question_with_history = _build_question_with_history(question, history)

    execution_history = agent_result.get("execution_history", [])
    if not execution_history:
        return "执行完成，但没有获取到结果。"

    # 构建多步执行摘要
    parts: List[str] = []
    for i, h in enumerate(execution_history, 1):
        entry = f"步骤 {i} [{h.get('tool_id', '?')}]:\n"
        entry += f"  状态: {h.get('status', '?')}\n"
        if h.get("command"):
            entry += f"  命令: {h['command'][:200]}\n"
        entry += f"  输出: {h.get('raw_output', '')[:800]}"
        parts.append(entry)

    exec_summary = "\n\n".join(parts)
    iterations = agent_result.get("iterations", len(execution_history))
    used_tools = agent_result.get("used_tools", [])

    try:
        answer = await _call_ai(
            [
                {"role": "system", "content": _RESULT_FORMAT_SYSTEM},
                {
                    "role": "user",
                    "content": (
                        f"我的问题: {question_with_history}\n\n"
                        f"执行过程（共 {iterations} 步，使用了工具: {', '.join(used_tools)}）:\n"
                        f"{exec_summary}"
                    ),
                },
            ],
            models["chat"], db, 0.7, max_tokens,
            node_id=node_id, phase="Stage4-FormatAgent",
        )
    except Exception:
        answer = agent_result.get("all_output", "执行完成但格式化失败。")

    return answer


# =====================================================================
#  直接回答与澄清
# =====================================================================

async def _direct_answer(
    intent: Dict[str, Any],
    context: Dict[str, Any],
    node_data: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """直接用 chat_model 回答，不调用任何技能。"""
    models = _get_models(node_data)
    max_tokens = int(node_data.get("max_tokens", 2048))

    question = _get_question(context)
    history = _get_history_context(context)

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": "你是一个智能助手。请根据对话历史和用户当前的问题，给出准确、友好的中文回答。"},
    ]

    # 注入长期记忆
    for ctx_key, ctx_val in context.items():
        if ctx_key.endswith(".memory_context") and ctx_val:
            messages.append({"role": "system", "content": f"[长期记忆召回]\n{ctx_val}"})
            break

    # 注入对话历史
    if history:
        for line in history.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("用户:") or line.startswith("用户："):
                content = line.split(":", 1)[-1].split("：", 1)[-1].strip()
                if content:
                    messages.append({"role": "user", "content": content})
            elif line.startswith("助手:") or line.startswith("助手："):
                content = line.split(":", 1)[-1].split("：", 1)[-1].strip()
                if content:
                    messages.append({"role": "assistant", "content": content})

    messages.append({"role": "user", "content": question})

    try:
        answer = await _call_ai(
            messages, models["chat"], db, 0.7, max_tokens,
            node_id=node_id, phase="DirectAnswer",
        )
    except Exception as e:
        answer = f"回答生成失败: {e}"

    return {
        "answer": answer,
        "matched_skill": "",
        "confidence": 1.0,
        "command": "",
        "raw_output": "",
        "status": "ok",
        "pending_confirmation": None,
    }


def _clarify_response(intent: Dict[str, Any]) -> Dict[str, Any]:
    """返回澄清提示。"""
    desc = intent.get("description", "")
    return {
        "answer": f"您的问题不够明确，能否提供更多细节？{f'（{desc}）' if desc else ''}",
        "matched_skill": "",
        "confidence": 0.0,
        "command": "",
        "raw_output": "",
        "status": "clarify",
        "pending_confirmation": None,
    }


# =====================================================================
#  双模式确认
# =====================================================================

def _should_require_confirmation(
    configured_mode: str,
    risk_level: str,
    confidence: float,
    is_generated_skill: bool,
    complexity: str,
) -> bool:
    """综合判断是否需要用户确认。"""
    if configured_mode == "confirm":
        return True
    if risk_level == "high":
        return True
    if is_generated_skill and confidence < 0.8:
        return True
    if complexity == "complex" and confidence < 0.8:
        return True
    return False


def _pending_confirmation_response(
    intent: Dict[str, Any],
    match_result: Dict[str, Any],
    node_id: str,
) -> Dict[str, Any]:
    """生成等待确认的响应。"""
    skill_id = match_result.get("best_match", "")
    confidence = match_result.get("best_confidence", 0.0)
    risk_level = intent.get("risk_level", "low")
    description = intent.get("description", "")

    risk_emoji = {"low": "低", "medium": "中", "high": "高"}.get(risk_level, risk_level)

    confirmation_msg = (
        f"即将执行: {description}\n"
        f"使用技能: {skill_id}\n"
        f"匹配置信度: {confidence:.0%}\n"
        f"风险等级: {risk_emoji}\n\n"
        f"是否继续执行？（当前为确认模式，需要您的确认）"
    )

    return {
        "answer": confirmation_msg,
        "matched_skill": skill_id,
        "confidence": confidence,
        "command": "",
        "raw_output": "",
        "status": "pending_confirmation",
        "pending_confirmation": {
            "node_id": node_id,
            "skill_id": skill_id,
            "confidence": confidence,
            "risk_level": risk_level,
            "operation_description": description,
        },
    }


# =====================================================================
#  主入口
# =====================================================================

async def execute_auto_skill_node(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    node_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    自动技能节点主入口。

    执行流程:
    Stage 1: 意图分析 → 判断是否需要技能
    Stage 2: 技能匹配 → 预筛选 + AI 精排 + 决策
    Stage 3: 执行 → 简单任务单步执行 / 复杂任务多步智能体循环
    Stage 4: 格式化 → 将结果转为用户回答

    返回: {
        "answer": str,
        "matched_skill": str,
        "confidence": float,
        "command": str,
        "raw_output": str,
        "status": str,  # "ok" | "pending_confirmation" | "failed" | "clarify"
        "pending_confirmation": dict | None,
    }
    """
    question = _get_question(context)
    print(f"\n{'#' * 60}")
    print(f"[{node_id}] Auto-Skill mode | q={question[:100]}")
    print(f"{'#' * 60}")

    # ===== Stage 1: 意图分析 =====
    intent = await _analyze_intent(node_data, context, node_id, db)

    if intent["intent_type"] == "direct_answer":
        print(f"[{node_id}] Stage1: direct_answer")
        return await _direct_answer(intent, context, node_data, node_id, db)

    if intent["intent_type"] == "clarify":
        print(f"[{node_id}] Stage1: clarify")
        return _clarify_response(intent)

    # ===== Stage 2: 技能匹配 =====
    match_result = await _match_skill(intent, node_data, node_id, db)

    # 无匹配且未生成
    if not match_result.get("best_match"):
        return {
            "answer": (
                f"未找到匹配的技能来处理您的请求。\n\n"
                f"意图: {intent.get('description', '')}\n"
                f"原因: {match_result.get('no_match_reason', '无匹配技能')}\n\n"
                f"建议: 请尝试更具体的描述，或手动选择技能。"
            ),
            "matched_skill": "",
            "confidence": 0.0,
            "command": "",
            "raw_output": "",
            "status": "failed",
            "pending_confirmation": None,
        }

    # 检查是否需要用户确认
    execution_mode = node_data.get("execution_mode", "auto")
    if _should_require_confirmation(
        execution_mode,
        intent.get("risk_level", "low"),
        float(match_result.get("best_confidence", 0.0)),
        match_result.get("is_generated", False),
        intent.get("complexity", "simple"),
    ):
        if execution_mode == "auto" and intent.get("risk_level") != "high":
            pass  # auto 模式下的非高风险：继续执行
        else:
            print(f"[{node_id}] Pending confirmation: mode={execution_mode}")
            return _pending_confirmation_response(intent, match_result, node_id)

    # ===== Stage 3: 执行 =====
    complexity = intent.get("complexity", "simple")
    print(f"[{node_id}] Stage3: complexity={complexity} | "
          f"skill={match_result.get('best_match')}")

    if complexity in ("moderate", "complex"):
        # 多步智能体循环
        agent_result = await _agent_loop(
            match_result, intent, context, node_data, node_id, db,
        )

        # ===== Stage 4: 格式化（多步） =====
        answer = await _format_agent_result(
            agent_result, context, node_data, node_id, db,
        )

        return {
            "answer": answer,
            "matched_skill": ", ".join(agent_result.get("used_tools", [])),
            "confidence": float(match_result.get("best_confidence", 0.0)),
            "command": agent_result.get("last_command", ""),
            "raw_output": agent_result.get("all_output", ""),
            "status": agent_result.get("last_status", "ok"),
            "pending_confirmation": None,
        }

    else:
        # 简单任务：单步执行
        exec_result = await _execute_matched_skill(
            match_result, context, node_data, node_id, db,
        )

        # ===== Stage 4: 格式化（单步） =====
        answer = await _format_result(exec_result, context, node_data, node_id, db)

        return {
            "answer": answer,
            "matched_skill": match_result.get("best_match", ""),
            "confidence": float(match_result.get("best_confidence", 0.0)),
            "command": exec_result.get("command", ""),
            "raw_output": exec_result.get("raw_output", ""),
            "status": exec_result.get("status", "ok"),
            "pending_confirmation": None,
        }
