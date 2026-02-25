"""
长期记忆服务：缓冲区管理 + AI 压缩 + AI 级联召回
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from apps.application.models.long_term_memory import LongTermMemory


# ---------------------------------------------------------------------------
# 缓冲区管理
# ---------------------------------------------------------------------------

async def get_or_create_buffer(
    db: AsyncSession, chat_id: str, node_id: str
) -> LongTermMemory:
    """获取或创建 memory_point=0 的缓冲区行"""
    result = await db.execute(
        select(LongTermMemory).where(
            LongTermMemory.chat_id == chat_id,
            LongTermMemory.node_id == node_id,
            LongTermMemory.memory_point == 0,
        )
    )
    buf = result.scalar_one_or_none()
    if buf is None:
        buf = LongTermMemory(
            id=uuid.uuid4(),
            chat_id=chat_id,
            node_id=node_id,
            memory_point=0,
            summary=None,
            full_content="",
            char_count=0,
        )
        db.add(buf)
        await db.flush()
    return buf


def append_to_buffer(buf: LongTermMemory, new_text: str) -> None:
    """将新对话内容追加到缓冲区"""
    if not new_text:
        return
    sep = "\n" if buf.full_content else ""
    buf.full_content = buf.full_content + sep + new_text
    buf.char_count = len(buf.full_content)
    buf.update_time = datetime.utcnow()


def _find_truncation_point(text: str, target_chars: int) -> int:
    """
    在 target_chars 附近找到一个合适的截断点（句号、换行或对话轮次边界）。
    返回截断位置的字符索引。
    """
    if target_chars >= len(text):
        return len(text)

    # 在 target_chars 前后 200 字符的窗口内搜索分隔符
    window_start = max(0, target_chars - 200)
    window_end = min(len(text), target_chars + 200)
    window = text[window_start:window_end]

    # 优先找对话轮次边界（"用户:" 或 "助手:" 开头的行）
    best = -1
    for m in re.finditer(r"\n(?=用户[:：]|助手[:：]|User:|Assistant:)", window):
        pos = window_start + m.start()
        if pos <= target_chars + 200:
            best = pos

    if best > 0:
        return best

    # 其次找换行
    last_newline = window.rfind("\n")
    if last_newline >= 0:
        return window_start + last_newline

    # 最后找句号
    for sep in ("。", ".", "！", "!", "？", "?"):
        idx = window.rfind(sep)
        if idx >= 0:
            return window_start + idx + 1

    return target_chars


# ---------------------------------------------------------------------------
# AI 压缩
# ---------------------------------------------------------------------------

async def _call_ai(
    db: AsyncSession,
    model_id: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
    max_tokens: int = 1024,
) -> str:
    """调用 AI 模型，返回回复文本"""
    from apps.chat.services.ai_model_service import ai_model_service

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_prompt})

    response = await ai_model_service.chat_completion(
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        model_id=model_id,
        db_session=db,
    )
    return response.get("content", "")


async def compress_buffer_chunk(
    db: AsyncSession,
    chat_id: str,
    node_id: str,
    buf: LongTermMemory,
    threshold: int,
    model_id: str,
    temperature: float = 0.3,
    max_tokens: int = 1024,
) -> Optional[int]:
    """
    如果缓冲区超过阈值，截取最早一段进行 AI 压缩，创建新记忆点。
    返回新记忆点编号，或 None（未触发压缩）。
    """
    if buf.char_count <= threshold:
        return None

    # 截取前 60% 作为压缩对象
    target = int(threshold * 0.6)
    cut_pos = _find_truncation_point(buf.full_content, target)
    if cut_pos <= 0:
        return None

    chunk_text = buf.full_content[:cut_pos]
    remaining = buf.full_content[cut_pos:].lstrip("\n")

    # AI 生成摘要
    system_prompt = (
        "你是一个对话摘要助手。请将以下对话内容压缩为简洁的要点列表摘要。\n"
        "要求：\n"
        "- 保留关键信息、实体名称、用户偏好和重要结论\n"
        "- 使用要点列表格式（用 - 开头）\n"
        "- 摘要长度不超过原文的 30%\n"
        "- 使用与原文相同的语言"
    )
    summary = await _call_ai(
        db, model_id, system_prompt,
        f"请压缩以下对话内容：\n\n{chunk_text}",
        temperature=temperature, max_tokens=max_tokens,
    )

    if not summary:
        summary = f"[摘要生成失败] 原文 {len(chunk_text)} 字符"

    # 获取下一个记忆点编号
    result = await db.execute(
        select(func.max(LongTermMemory.memory_point)).where(
            LongTermMemory.chat_id == chat_id,
            LongTermMemory.node_id == node_id,
        )
    )
    max_point = result.scalar() or 0
    new_point = max_point + 1 if max_point >= 1 else 1

    # 创建记忆点
    mem = LongTermMemory(
        id=uuid.uuid4(),
        chat_id=chat_id,
        node_id=node_id,
        memory_point=new_point,
        summary=summary,
        full_content=chunk_text,
        char_count=len(chunk_text),
    )
    db.add(mem)

    # 更新缓冲区
    buf.full_content = remaining
    buf.char_count = len(remaining)
    buf.update_time = datetime.utcnow()

    await db.flush()
    return new_point


# ---------------------------------------------------------------------------
# AI 级联召回
# ---------------------------------------------------------------------------

async def ai_recall(
    db: AsyncSession,
    chat_id: str,
    node_id: str,
    question: str,
    model_id: str,
    max_depth: int = 5,
    temperature: float = 0.3,
    max_tokens: int = 1024,
) -> str:
    """
    AI 判断当前问题是否需要回溯历史记忆点，并返回召回的原始内容。
    """
    # 获取所有记忆点（不含缓冲区）
    result = await db.execute(
        select(LongTermMemory).where(
            LongTermMemory.chat_id == chat_id,
            LongTermMemory.node_id == node_id,
            LongTermMemory.memory_point > 0,
        ).order_by(LongTermMemory.memory_point.desc())
    )
    memory_points: List[LongTermMemory] = list(result.scalars().all())

    if not memory_points:
        return ""

    # 构建摘要列表
    summaries = []
    for mp in memory_points:
        summaries.append(f"记忆点 {mp.memory_point}: {mp.summary or '(无摘要)'}")
    summaries_text = "\n".join(summaries)

    # AI 判断需要回溯哪些记忆点
    system_prompt = (
        "你是一个对话记忆管理助手。根据用户当前的问题和历史记忆点摘要，"
        "判断哪些记忆点中可能包含与当前问题相关的信息。\n"
        "请返回 JSON 格式：\n"
        '{"need_recall": true/false, "point_ids": [3, 1]}\n'
        "- need_recall: 是否需要回溯\n"
        "- point_ids: 需要回溯的记忆点编号列表（按相关性排序）\n"
        "如果当前问题只需要近期上下文就能回答，返回 need_recall=false。\n"
        "只返回 JSON，不要其他内容。"
    )
    user_prompt = (
        f"当前用户问题：{question}\n\n"
        f"历史记忆点摘要：\n{summaries_text}"
    )

    ai_response = await _call_ai(
        db, model_id, system_prompt, user_prompt,
        temperature=temperature, max_tokens=max_tokens,
    )

    # 解析 AI 回复
    try:
        # 尝试提取 JSON
        json_match = re.search(r"\{[^}]+\}", ai_response, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
        else:
            data = json.loads(ai_response)

        if not data.get("need_recall", False):
            return ""

        point_ids = data.get("point_ids", [])
        if not point_ids:
            return ""
    except (json.JSONDecodeError, KeyError, TypeError):
        return ""

    # 获取指定记忆点的原文
    point_ids = point_ids[:max_depth]
    point_map = {mp.memory_point: mp for mp in memory_points}

    recalled_parts: List[str] = []
    for pid in point_ids:
        mp = point_map.get(pid)
        if mp:
            recalled_parts.append(
                f"--- 记忆点 {mp.memory_point} ---\n{mp.full_content}"
            )

    return "\n\n".join(recalled_parts)


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------

async def run_memory_node(
    db: AsyncSession,
    node_id: str,
    node_data: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """
    记忆节点主入口。编排缓冲区管理、压缩和召回。
    返回: {memory_context, current_context, buffer_content, memory_point_count, error?}
    """
    result: Dict[str, Any] = {
        "memory_context": "",
        "current_context": "",
        "buffer_content": "",
        "memory_point_count": 0,
    }

    try:
        # 读取参数
        chat_id = context.get("start-node.chat_id") or context.get("global.chat_id") or ""
        if not chat_id:
            # 无 chat_id 时优雅降级
            result["error"] = "无 chat_id，跳过长期记忆"
            print(f"⚠️ 记忆节点: 无 chat_id, start-node.chat_id={context.get('start-node.chat_id')}, global.chat_id={context.get('global.chat_id')}")
            return result

        question = (
            context.get("_current_question")
            or context.get("start-node.question", "")
        )
        print(f"🧠 记忆节点: chat_id={chat_id}, question={question[:80]}")

        model_id = node_data.get("model_id", "")
        threshold = int(node_data.get("max_char_threshold", 5000))
        max_depth = int(node_data.get("max_recall_depth", 5))
        temperature = float(node_data.get("temperature", 0.3))
        max_tokens = int(node_data.get("max_tokens", 1024))

        if not model_id:
            result["error"] = "未配置 AI 模型"
            return result

        # 获取或创建缓冲区
        buf = await get_or_create_buffer(db, chat_id, node_id)

        # 清理缓冲区中的旧脏数据（撤回消息、@占位符等）
        if buf.full_content:
            sanitized = _sanitize_buffer_content(buf.full_content)
            if sanitized != buf.full_content:
                old_len = len(buf.full_content)
                buf.full_content = sanitized
                buf.char_count = len(sanitized)
                buf.update_time = datetime.utcnow()
                print(f"🧹 记忆节点: 缓冲区已清理, {old_len} → {len(sanitized)} 字符")

        # 只追加当前问题（不依赖飞书API历史，因为它缺少机器人回复）
        # 机器人的回答由 record_answer_to_buffer 在工作流完成后追加
        new_text = _compute_new_content(buf.full_content, "", question)
        if new_text:
            append_to_buffer(buf, new_text)

        print(f"🧠 记忆节点: 缓冲区内容长度={buf.char_count}, 最后100字符={buf.full_content[-100:] if buf.full_content else '(空)'}")

        # 压缩检查
        await compress_buffer_chunk(
            db, chat_id, node_id, buf,
            threshold=threshold,
            model_id=model_id,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # 召回检查
        memory_context = await ai_recall(
            db, chat_id, node_id, question,
            model_id=model_id,
            max_depth=max_depth,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # 获取记忆点总数
        count_result = await db.execute(
            select(func.count(LongTermMemory.id)).where(
                LongTermMemory.chat_id == chat_id,
                LongTermMemory.node_id == node_id,
                LongTermMemory.memory_point > 0,
            )
        )
        point_count = count_result.scalar() or 0

        # 构建当前上下文：缓冲区内容 + 所有记忆点摘要
        summaries = await _get_all_summaries(db, chat_id, node_id)
        current_parts = []
        if summaries:
            current_parts.append("历史摘要：\n" + summaries)
        if buf.full_content:
            current_parts.append("近期对话：\n" + buf.full_content)
        current_context = "\n\n".join(current_parts)

        await db.commit()

        result["memory_context"] = memory_context
        result["current_context"] = current_context
        result["buffer_content"] = buf.full_content or ""
        result["memory_point_count"] = point_count

    except Exception as e:
        result["error"] = f"长期记忆节点执行失败: {e}"
        import traceback
        traceback.print_exc()

    return result


def _compute_new_content(
    buffer_text: str, history_context: str, question: str
) -> str:
    """
    计算需要追加到缓冲区的新内容。

    策略：
    - 只追加当前用户问题（不依赖 history_context，因为飞书API无法返回机器人回复）
    - 机器人的回答由 record_answer_to_buffer 在工作流完成后单独追加
    - 这样缓冲区形成完整的 Q&A 对：用户→助手→用户→助手→...
    """
    if not question:
        return ""

    question_line = f"用户: {question}"

    # 检查当前问题是否已在缓冲区末尾（避免重复）
    if buffer_text and buffer_text.rstrip().endswith(question_line):
        return ""

    return question_line


def _sanitize_buffer_content(content: str) -> str:
    """
    清理缓冲区中的脏数据（从旧版本累积的问题数据）。

    清理项目：
    - 移除撤回消息行（"This message was recalled" 等）
    - 清理 @mention 占位符（@_user_N）
    - 移除清理后的空行
    """
    if not content:
        return content

    recall_patterns = [
        "This message was recalled",
        "此消息已被撤回",
        "该消息已被撤回",
        "消息已撤回",
    ]

    cleaned_lines = []
    for line in content.split("\n"):
        # 跳过撤回消息
        if any(p in line for p in recall_patterns):
            continue

        # 清理 @mention 占位符
        cleaned = re.sub(r"@_user_\d+\s*", "", line)
        cleaned = re.sub(r"@_all\s*", "", cleaned)

        # 检查清理后是否只剩下角色前缀（"用户: " 或 "助手: "）
        stripped = cleaned.strip()
        if stripped in ("用户:", "用户：", "助手:", "助手：", ""):
            continue

        cleaned_lines.append(cleaned)

    return "\n".join(cleaned_lines)


async def _get_all_summaries(
    db: AsyncSession, chat_id: str, node_id: str
) -> str:
    """获取所有记忆点的摘要，按时间正序"""
    result = await db.execute(
        select(LongTermMemory).where(
            LongTermMemory.chat_id == chat_id,
            LongTermMemory.node_id == node_id,
            LongTermMemory.memory_point > 0,
        ).order_by(LongTermMemory.memory_point.asc())
    )
    points = result.scalars().all()
    if not points:
        return ""
    parts = []
    for p in points:
        parts.append(f"[记忆点 {p.memory_point}] {p.summary or '(无摘要)'}")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# 工作流完成后记录 AI 回答
# ---------------------------------------------------------------------------

async def record_answer_to_buffer(
    db: AsyncSession,
    chat_id: str,
    node_id: str,
    answer: str,
) -> None:
    """
    在工作流执行完成后，将 AI 的最终回答追加到记忆缓冲区。

    这确保当前对话轮次的 AI 回答被立即记录，而不是等到下次消息触发时
    才从聊天历史中获取。只记录最终回答，不记录中间分析过程。
    """
    if not answer or not chat_id or not node_id:
        return

    try:
        buf = await get_or_create_buffer(db, chat_id, node_id)
        answer_text = f"助手: {answer.strip()}"
        append_to_buffer(buf, answer_text)
        await db.commit()
        print(f"📝 长期记忆: 已记录AI回答到缓冲区, chat_id={chat_id}, 回答长度={len(answer)}")
    except Exception as e:
        print(f"⚠️ 长期记忆: 记录AI回答失败: {e}")
        import traceback
        traceback.print_exc()
