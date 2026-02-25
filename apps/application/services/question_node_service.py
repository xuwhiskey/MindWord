import uuid
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from apps.chat.services.ai_model_service import ai_model_service


async def run_question_node(
    db_session: AsyncSession,
    work_flow: Dict[str, Any],
    original_question: str,
) -> str:
    """
    执行工作流中的「问题优化节点」(question-node)：
    - 在 work_flow.nodes 里查找 type == "question-node" 的节点
    - 读取节点上的 model_id/system/prompt/model_params_setting
    - 调用对应模型对问题进行一次改写
    - 返回改写后的问题（若失败则返回原始问题）
    """
    try:
        nodes = (work_flow or {}).get("nodes") or []
        question_node = next((n for n in nodes if n.get("type") == "question-node"), None)
        if not question_node:
            return original_question

        node_props = question_node.get("properties") or {}
        node_data = node_props.get("node_data") or {}

        model_id = node_data.get("model_id")
        if not model_id:
            return original_question

        # 查询模型信息
        try:
            from apps.models_provider.services.model_service import ModelService

            model_service = ModelService(db_session)
            m_info = await model_service.get_model_by_id(model_id)
        except Exception as e:
            print(f"⚠️ [QuestionNode] 获取模型信息失败: {e}")
            return original_question

        if not m_info:
            return original_question

        provider = m_info.get("provider")
        model_name = m_info.get("model_name")

        system_prompt = node_data.get("system") or "你是一个用于改写用户问题的助手，只需输出优化后的问题。"
        prompt_tpl: str = node_data.get("prompt") or ""

        # 简单占位符替换：支持 {question}
        if "{question}" in prompt_tpl:
            user_prompt = prompt_tpl.replace("{question}", original_question)
        else:
            user_prompt = f"{prompt_tpl}\n\n原始问题：{original_question}"

        print(
            f"🔍 [QuestionNode] 使用模型 {provider}:{model_name} 对问题进行优化，question='{original_question}'"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        # 可以根据节点的 model_params_setting 覆盖参数（如 temperature / max_tokens）
        model_params = node_data.get("model_params_setting") or {}
        temperature = float(model_params.get("temperature", 0.3))
        max_tokens = int(model_params.get("max_tokens", 512))

        opt_resp = await ai_model_service.chat_completion(
            messages=messages,
            model_provider=provider,
            model_name=model_name,
            model_id=model_id,
            db_session=db_session,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=False,
        )

        raw = opt_resp.get("content") or ""
        if not raw:
            return original_question

        # 如果包含 <data>...</data>，优先解析其中内容
        lowered = raw.lower()
        start_tag = "<data>"
        end_tag = "</data>"
        start_idx = lowered.find(start_tag)
        end_idx = lowered.find(end_tag)
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            inner = raw[start_idx + len(start_tag) : end_idx].strip()
            if inner:
                print(f"✅ [QuestionNode] 成功解析优化后问题: {inner}")
                return inner

        cleaned = raw.strip()
        if cleaned:
            print(f"✅ [QuestionNode] 使用整段输出作为优化后问题: {cleaned}")
            return cleaned

    except Exception as e:
        print(f"⚠️ [QuestionNode] 问题优化节点执行失败，使用原始问题: {e}")

    return original_question


async def run_question_node_with_config(
    db_session: AsyncSession,
    node_data: Dict[str, Any],
    original_question: str,
) -> str:
    """
    按单节点配置执行问题优化（供图执行器按节点调用）。
    node_data 需包含 model_id / system / prompt / model_params_setting。
    """
    if not node_data or not node_data.get("model_id"):
        return original_question
    try:
        from apps.models_provider.services.model_service import ModelService

        model_service = ModelService(db_session)
        m_info = await model_service.get_model_by_id(node_data["model_id"])
    except Exception as e:
        print(f"⚠️ [QuestionNode] 获取模型信息失败: {e}")
        return original_question
    if not m_info:
        return original_question
    provider = m_info.get("provider")
    model_name = m_info.get("model_name")
    system_prompt = node_data.get("system") or "你是一个用于改写用户问题的助手，只需输出优化后的问题。"
    prompt_tpl: str = node_data.get("prompt") or ""
    if "{question}" in prompt_tpl:
        user_prompt = prompt_tpl.replace("{question}", original_question)
    else:
        user_prompt = f"{prompt_tpl}\n\n原始问题：{original_question}"
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    model_params = node_data.get("model_params_setting") or {}
    temperature = float(model_params.get("temperature", 0.3))
    max_tokens = int(model_params.get("max_tokens", 512))
    opt_resp = await ai_model_service.chat_completion(
        messages=messages,
        model_provider=provider,
        model_name=model_name,
        model_id=node_data["model_id"],
        db_session=db_session,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=False,
    )
    raw = opt_resp.get("content") or ""
    if not raw:
        return original_question
    lowered = raw.lower()
    start_tag, end_tag = "<data>", "</data>"
    start_idx, end_idx = lowered.find(start_tag), lowered.find(end_tag)
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        inner = raw[start_idx + len(start_tag) : end_idx].strip()
        if inner:
            return inner
    return raw.strip() or original_question

