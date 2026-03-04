from __future__ import annotations

"""
工作流运行时：按图拓扑与分支执行，支持任意组合。

- work_flow 格式：{ "nodes": [...], "edges": [...] }
  - nodes: [{ "id", "type", "properties": { "node_data": {...} } }]
  - edges: [{ "sourceNodeId", "targetNodeId", "sourceAnchorId?", "targetAnchorId?" }]
- 从 start-node 出发沿边行走；condition-node 按命中的分支选一条出边（sourceAnchorId 对应 branch.id）。
- 支持的节点：start-node, question-node, search-knowledge-node, ai-chat-node,
  condition-node, reply-node, variable-assign-node, form-node,
  document-extract-node, mcp-node, tool-node/tool-lib-node,
  feishu-receive-node, feishu-send-node 等。
- edges 为空时返回编排错误，不执行。
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Awaitable, Dict, List, Optional, Callable, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from apps.application.services.business_logic_service import (
    ConditionResult,
    ReplyResult,
    FormNodeResult,
    run_condition_node,
    run_reply_node,
    run_variable_assign_node,
    run_form_node,
)
from apps.application.services.other_nodes_service import (
    DocumentExtractResult,
    run_mcp_node,
    run_document_extract_node,
    run_tool_node,
)


def build_node_connection_state(work_flow: Dict[str, Any]) -> Dict[str, Any]:
    """
    从 work_flow 构建节点连接状态摘要，用于调试输出与 F12 控制台。
    返回: { nodes: [{id, type, label}], edges: [{source, target}], summary: str }
    """
    nodes = (work_flow or {}).get("nodes") or []
    edges = (work_flow or {}).get("edges") or []
    node_list = []
    for n in nodes:
        nid = n.get("id") or ""
        ntype = n.get("type") or ""
        props = n.get("properties") or {}
        label = props.get("stepName") or props.get("node_data", {}).get("name") if isinstance(props.get("node_data"), dict) else ""
        if not label and ntype:
            label = ntype
        node_list.append({"id": nid, "type": ntype, "label": str(label)[:64]})
    edge_list = []
    for e in edges:
        sid = e.get("sourceNodeId") or ""
        tid = e.get("targetNodeId") or ""
        if sid and tid:
            edge_list.append({"source": sid, "target": tid})
    summary = f"共 {len(node_list)} 个节点, {len(edge_list)} 条连接"
    return {"nodes": node_list, "edges": edge_list, "summary": summary}


@dataclass
class WorkflowGraphResult:
    """按图执行后的结果，供 ChatService 决定是否走 RAG/LLM 或直接回复."""

    finished: bool = False
    reply_content: Optional[str] = None
    need_llm: bool = False
    context: Dict[str, Any] = field(default_factory=dict)
    rag_context_text: str = ""
    references: List[Dict[str, Any]] = field(default_factory=list)
    model_id: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    current_question: str = ""
    # 编排异常与调试信息：异常时不为空，成功/失败时均可带节点连接状态供 F12 输出
    orchestration_error: Optional[str] = None
    node_connection_state: Optional[Dict[str, Any]] = None
    show_knowledge: Optional[bool] = None
    document_paths: List[Dict[str, str]] = field(default_factory=list)


def _collect_document_paths(context: Dict[str, Any]) -> List[Dict[str, str]]:
    """从 context 中收集所有 document-generate-node 产出的文件信息。"""
    files: List[Dict[str, str]] = []
    for k, v in context.items():
        if k.endswith(".document_files") and isinstance(v, list):
            files.extend(v)
    # 兼容：如果没有 document_files，从 document_paths 构建
    if not files:
        for k, v in context.items():
            if k.endswith(".document_paths") and isinstance(v, list):
                for p in v:
                    name = str(p).split("/")[-1] if "/" in str(p) else str(p)
                    files.append({"path": str(p), "name": name})
    return files


def build_tool_mapping_for_workflow(
    db: AsyncSession,
    work_flow: Dict[str, Any],
    workspace_id: str = "default",
) -> Optional[Dict[str, Callable[..., Any]]]:
    """从工作流中的 tool-node/tool-lib-node 构建 tool_mapping，供子工作流执行时使用。"""
    from apps.tools.services.tool_service import ToolService
    nodes = (work_flow or {}).get("nodes") or []
    tool_nodes = [n for n in nodes if n.get("type") in ("tool-node", "tool-lib-node")]
    if not tool_nodes:
        return None
    tool_service = ToolService(db)
    mapping: Dict[str, Callable[..., Any]] = {}

    def _make_async_executor(tool_id: str, ws_id: str):
        async def _run(**kwargs):
            return await tool_service.execute_tool_with_params(tool_id, ws_id, kwargs)
        return _run

    for node in tool_nodes:
        nd = (node.get("properties") or {}).get("node_data") or {}
        tool_lib_id = nd.get("tool_lib_id")
        if tool_lib_id and tool_lib_id not in mapping:
            mapping[tool_lib_id] = _make_async_executor(tool_lib_id, workspace_id)
    return mapping if mapping else None


def _init_base_context(
    question: str,
    chat_id: Optional[str],
    history_context: Optional[str],
    user_id: Optional[str] = None,
    user_type: Optional[str] = None,
    user_name: Optional[str] = None,
    file_list: Optional[List[Dict[str, Any]]] = None,
    document_texts: Optional[str] = None,
    start_node_id: Optional[str] = None,
) -> Dict[str, Any]:
    ctx: Dict[str, Any] = {}
    now_str = datetime.utcnow().isoformat()
    actual_id = start_node_id or "start-node"

    # 使用实际 start node ID 作为命名空间
    ctx[f"{actual_id}.question"] = question
    ctx[f"{actual_id}.time"] = now_str
    if chat_id:
        ctx[f"{actual_id}.chat_id"] = chat_id
    if history_context:
        ctx[f"{actual_id}.history_context"] = history_context
    ctx[f"{actual_id}.chat_user_id"] = user_id or ""
    ctx[f"{actual_id}.chat_user_type"] = user_type or ""
    ctx[f"{actual_id}.chat_user"] = user_name or ""

    # 文件上下文
    if file_list:
        ctx[f"{actual_id}.file_list"] = file_list
    if document_texts:
        ctx[f"{actual_id}.document_texts"] = document_texts
        # 同时存储为 .document，供 document-extract-node 的 document_list 引用
        ctx[f"{actual_id}.document"] = document_texts

    # 兼容别名：当实际 ID 不是 "start-node" 时，也设置 "start-node.*" 别名
    if actual_id != "start-node":
        ctx["start-node.question"] = question
        ctx["start-node.time"] = now_str
        if chat_id:
            ctx["start-node.chat_id"] = chat_id
        if history_context:
            ctx["start-node.history_context"] = history_context
        ctx["start-node.chat_user_id"] = user_id or ""
        ctx["start-node.chat_user_type"] = user_type or ""
        ctx["start-node.chat_user"] = user_name or ""
        if file_list:
            ctx["start-node.file_list"] = file_list
        if document_texts:
            ctx["start-node.document_texts"] = document_texts
            ctx["start-node.document"] = document_texts

    # global 命名空间（别名，供 {{global.time}} 等模板使用）
    ctx["global.time"] = now_str
    ctx["global.chat_id"] = chat_id or ""
    ctx["global.history_context"] = history_context or ""
    ctx["global.chat_user_id"] = user_id or ""
    ctx["global.chat_user_type"] = user_type or ""
    ctx["global.chat_user"] = user_name or ""
    if file_list:
        ctx["global.file_list"] = file_list
    if document_texts:
        ctx["global.document_texts"] = document_texts

    return ctx


def _build_graph(work_flow: Dict[str, Any]) -> Tuple[Dict[str, Dict], Dict[str, List[Tuple[str, Optional[str]]]]]:
    """
    返回 (nodes_by_id, edges_out).
    edges_out[node_id] = [(target_node_id, source_anchor_id), ...]
    """
    nodes = (work_flow or {}).get("nodes") or []
    edges = (work_flow or {}).get("edges") or []
    nodes_by_id: Dict[str, Dict[str, Any]] = {n.get("id"): n for n in nodes if n.get("id")}
    edges_out: Dict[str, List[Tuple[str, Optional[str]]]] = {nid: [] for nid in nodes_by_id}

    for e in edges:
        sid = e.get("sourceNodeId")
        tid = e.get("targetNodeId")
        anchor = e.get("sourceAnchorId")
        if sid and tid and sid in nodes_by_id and tid in nodes_by_id:
            edges_out[sid].append((tid, anchor))

    return nodes_by_id, edges_out


def _get_next_nodes(
    node_id: str,
    node_type: str,
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    edges_out: Dict[str, List[Tuple[str, Optional[str]]]],
) -> List[str]:
    """根据当前节点类型与 context 得到下一批节点 id（condition 只走命中分支）."""
    out = edges_out.get(node_id) or []
    if not out:
        return []

    if node_type == "condition-node":
        branch_index = context.get(f"{node_id}.branch_index", -1)
        branch_list = node_data.get("branch") or []
        if branch_index < 0 or branch_index >= len(branch_list):
            return []
        branch_id = branch_list[branch_index].get("id")
        if not branch_id:
            return []
        want_anchor = f"{node_id}_{branch_id}_right"
        for tid, anchor in out:
            if anchor == want_anchor:
                return [tid]
        return []

    return [tid for tid, _ in out]


class WorkflowGraph:
    """DAG 表示：节点查找、拓扑排序、并行层分析。"""

    def __init__(self, work_flow: Dict[str, Any]):
        self.nodes_list: List[Dict[str, Any]] = (work_flow or {}).get("nodes") or []
        self.edges_list: List[Dict[str, Any]] = (work_flow or {}).get("edges") or []
        self.nodes_by_id, self.edges_out = _build_graph(work_flow)
        self.start_id: Optional[str] = self._find_start_node()
        self.in_edges: Dict[str, List[str]] = self._build_in_edges()

    def _find_start_node(self) -> Optional[str]:
        """按 type='start-node' 查找开始节点，不硬编码 ID。"""
        for n in self.nodes_list:
            if (n.get("type") or "").strip() == "start-node":
                return n.get("id")
        # 兼容旧数据：如果没找到 type 为 start-node 的节点，尝试用 ID
        if "start-node" in self.nodes_by_id:
            return "start-node"
        return None

    def _build_in_edges(self) -> Dict[str, List[str]]:
        """构建反向边映射：node_id -> [所有指向它的源节点 ID]。"""
        in_edges: Dict[str, List[str]] = {nid: [] for nid in self.nodes_by_id}
        for sid, targets in self.edges_out.items():
            for tid, _ in targets:
                if tid in in_edges:
                    in_edges[tid].append(sid)
        return in_edges

    def validate(self) -> Optional[str]:
        """验证图结构，返回错误描述或 None。"""
        if not self.edges_list:
            return "工作流没有连线，请将节点连接后重试。"
        if self.start_id is None:
            return "工作流缺少开始节点（start-node），请添加后重试。"
        if self.start_id not in self.nodes_by_id:
            return f"开始节点 {self.start_id} 不存在于节点列表中。"
        return None

    def reachable_from_start(self) -> set:
        """BFS 从 start_id 出发，返回所有可达节点 ID 集合。"""
        if self.start_id is None:
            return set()
        visited: set = set()
        queue: List[str] = [self.start_id]
        while queue:
            nid = queue.pop(0)
            if nid in visited:
                continue
            visited.add(nid)
            for tid, _ in self.edges_out.get(nid, []):
                if tid not in visited:
                    queue.append(tid)
        return visited

    def topological_layers(self) -> List[List[str]]:
        """
        Kahn 算法：返回可并行执行的节点层。
        仅包含从 start_id 可达的节点，忽略 base-node 等不可达的容器节点。
        返回 [[layer0_ids], [layer1_ids], ...]
        """
        reachable = self.reachable_from_start()

        # 仅对可达节点计算入度（只计入来自可达节点的边）
        in_degree: Dict[str, int] = {}
        for nid in reachable:
            count = 0
            for src in self.in_edges.get(nid, []):
                if src in reachable:
                    count += 1
            in_degree[nid] = count

        # 初始化：入度为 0 的可达节点
        queue: List[str] = [nid for nid, deg in in_degree.items() if deg == 0]
        layers: List[List[str]] = []

        while queue:
            layers.append(list(queue))
            next_queue: List[str] = []
            for nid in queue:
                for tid, _ in self.edges_out.get(nid, []):
                    if tid in in_degree:
                        in_degree[tid] -= 1
                        if in_degree[tid] == 0:
                            next_queue.append(tid)
            queue = next_queue

        return layers


async def _run_single_node(
    db: AsyncSession,
    node_id: str,
    node: Dict[str, Any],
    context: Dict[str, Any],
    knowledge_service: Any,
    mcp_executor: Optional[Callable[..., Any]],
    tool_mapping: Optional[Dict[str, Callable[..., Any]]],
    run_simple_application: Optional[Callable[[str, str], Awaitable[Optional[str]]]] = None,
) -> Tuple[str, Optional[str], Optional[bool]]:
    """
    执行单个节点，写回 context。
    返回 (action, reply_content, is_result).
    action in ("continue", "finished")
    """
    node_type = (node.get("type") or "").strip()
    props = node.get("properties") or {}
    node_data = props.get("node_data") or {}

    try:
        if node_type == "start-node":
            return "continue", None, None

        if node_type == "question-node":
            from apps.application.services.question_node_service import run_question_node_with_config

            raw = context.get("start-node.question", "")
            optimized = await run_question_node_with_config(db, node_data, raw)
            # 前端 NodeCascader 定义的输出字段名为 'answer'
            context[f"{node_id}.answer"] = optimized
            context["_current_question"] = optimized
            if node_data.get("is_result", False) and optimized:
                return "finished", optimized, True
            return "continue", None, None

        if node_type == "search-knowledge-node":
            query = context.get("_current_question") or context.get("start-node.question", "")
            kb_ids = node_data.get("knowledge_id_list") or []
            ks = node_data.get("knowledge_setting") or {}
            similarity = ks.get("similarity", 0.6)
            top_k = ks.get("top_n", 3)
            search_mode = ks.get("search_mode", "embedding")
            all_chunks: List[Dict[str, Any]] = []
            for kb_id in kb_ids:
                try:
                    if search_mode == "blend":
                        chunks = await knowledge_service._hybrid_search(
                            knowledge_id=kb_id,
                            query_text=query,
                            similarity_threshold=similarity,
                            top_number=top_k,
                        )
                    elif search_mode == "keywords":
                        chunks = await knowledge_service._full_text_search(
                            knowledge_id=kb_id,
                            query_text=query,
                            similarity_threshold=similarity,
                            top_number=top_k,
                        )
                    else:
                        chunks = await knowledge_service._vector_search(
                            knowledge_id=kb_id,
                            query_text=query,
                            similarity_threshold=similarity,
                            top_number=top_k,
                        )
                    for c in chunks:
                        c["knowledge_id"] = kb_id
                    all_chunks.extend(chunks)
                except Exception as e:
                    context[f"{node_id}.error"] = str(e)
            all_chunks.sort(key=lambda x: x.get("score", x.get("similarity", 0)), reverse=True)
            top_chunks = all_chunks[:top_k]
            refs: List[Dict[str, Any]] = []
            parts: List[str] = []
            for idx, c in enumerate(top_chunks):
                content = c.get("content", "")
                parts.append(f"{idx+1}. {content}")
                refs.append({
                    "id": c.get("id"),
                    "content": content,
                    "document_name": c.get("document_name") or c.get("doc_name", "Unknown Document"),
                    "similarity": c.get("score", c.get("similarity", 0)),
                    "knowledge_id": c.get("knowledge_id"),
                })
            context[f"{node_id}.paragraph_list"] = refs
            context[f"{node_id}.data"] = top_chunks
            context["_rag_context_text"] = "\n\n".join(parts)
            context["_rag_references"] = refs
            context["_show_knowledge"] = node_data.get("show_knowledge", True)
            return "continue", None, None

        if node_type == "ai-chat-node":
            model_id = node_data.get("model_id")
            model_params = node_data.get("model_params_setting") or {}
            temperature = node_data.get("temperature") or model_params.get("temperature", 0.7)
            max_tokens = node_data.get("max_tokens") or model_params.get("max_tokens", 2048)

            try:
                from apps.application.services.business_logic_service import _substitute_template
                from apps.chat.services.ai_model_service import ai_model_service

                # 构建 prompt：替换模板变量（如 {{skill_node_id.answer}}）
                system_prompt = node_data.get("system", "") or ""
                user_prompt = node_data.get("prompt", "") or ""
                system_prompt = _substitute_template(system_prompt, context)
                user_prompt = _substitute_template(user_prompt, context)

                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})

                # 当 user_prompt 为空时，自动将上游节点的 .answer 输出注入到用户消息中
                if not user_prompt.strip():
                    upstream_answers = []
                    for ctx_key, ctx_val in context.items():
                        if ctx_key.endswith(".answer") and ctx_val and not ctx_key.startswith(node_id):
                            upstream_answers.append(str(ctx_val))
                    if upstream_answers:
                        user_prompt = "\n\n".join(upstream_answers)

                # 注入 RAG 上下文（来自上游 search-knowledge-node）
                rag_text = context.get("_rag_context_text", "")
                if rag_text and rag_text not in system_prompt and rag_text not in user_prompt:
                    rag_msg = f"以下是检索到的相关知识：\n\n{rag_text}"
                    messages.append({"role": "system", "content": rag_msg})

                # 注入对话历史
                conversation_buffer = context.get("_conversation_buffer") or ""
                history_text = conversation_buffer or context.get("start-node.history_context") or context.get("global.history_context") or ""
                if history_text:
                    history_lines = history_text.strip().splitlines()
                    for line in history_lines:
                        line = line.strip()
                        if not line:
                            continue
                        if line.startswith("用户:") or line.startswith("用户："):
                            messages.append({"role": "user", "content": line.split(":", 1)[-1].split("：", 1)[-1].strip()})
                        elif line.startswith("助手:") or line.startswith("助手："):
                            messages.append({"role": "assistant", "content": line.split(":", 1)[-1].split("：", 1)[-1].strip()})

                # 自动注入长期记忆上下文（memory-node 输出）
                for ctx_key, ctx_val in context.items():
                    if ctx_key.endswith(".memory_context") and ctx_val:
                        messages.insert(-1 if messages else 0, {"role": "system", "content": f"[长期记忆召回]\n{ctx_val}"})
                        break
                for ctx_key, ctx_val in context.items():
                    if ctx_key.endswith(".current_context") and ctx_val:
                        messages.insert(-1 if messages else 0, {"role": "system", "content": f"[对话记忆上下文]\n{ctx_val}"})
                        break

                # 最终用户消息
                final_user_msg = user_prompt or context.get("_current_question", "")
                if final_user_msg:
                    messages.append({"role": "user", "content": final_user_msg})

                print(f"🤖 AI对话节点: model_id={model_id}, prompt={final_user_msg[:100] if final_user_msg else '(empty)'}")

                response = await ai_model_service.chat_completion(
                    messages=messages,
                    temperature=float(temperature) if temperature else 0.7,
                    max_tokens=int(max_tokens) if max_tokens else 2048,
                    model_id=model_id,
                    db_session=db,
                )

                answer = response.get("content", "")
                reasoning = response.get("reasoning_content", "")
                context[f"{node_id}.answer"] = answer
                context[f"{node_id}.reasoning_content"] = reasoning
                print(f"🤖 AI对话节点: 回复长度={len(answer)}")

                if node_data.get("is_result", False) and answer:
                    return "finished", answer, True
                return "continue", None, None

            except Exception as e:
                print(f"❌ AI对话节点: 调用失败: {e}")
                import traceback
                traceback.print_exc()
                context[f"{node_id}.answer"] = f"AI 调用失败: {e}"
                return "continue", None, None

        if node_type == "condition-node":
            cr = run_condition_node(node_data, context)
            # 前端 NodeCascader 定义的输出字段名为 'branch_name'
            context[f"{node_id}.branch_name"] = cr.branch_type
            context[f"{node_id}.branch_index"] = cr.branch_index
            context[f"{node_id}.matched"] = cr.matched
            return "continue", None, None

        if node_type == "reply-node":
            rr = run_reply_node(node_data, context)
            context[f"{node_id}.answer"] = rr.content
            context[f"{node_id}.is_result"] = rr.is_result
            if rr.is_result:
                return "finished", rr.content, True
            return "continue", None, None

        if node_type == "variable-assign-node":
            run_variable_assign_node(node_data, context)
            if node_data.get("is_result", False):
                return "finished", "", True
            return "continue", None, None

        if node_type == "form-node":
            fr = run_form_node(node_data, context)
            context[f"{node_id}.form_data"] = fr.form_data
            context[f"{node_id}.form_content"] = fr.formatted_text
            if node_data.get("is_result", True) and fr.formatted_text:
                return "finished", fr.formatted_text, True
            return "continue", None, None

        if node_type == "document-extract-node":
            dr = run_document_extract_node(node_data, context)
            context[f"{node_id}.content"] = dr.content
            context[f"{node_id}.chunks"] = dr.chunks
            return "continue", None, None

        if node_type == "document-generate-node":
            from apps.application.services.document_generate_service import run_document_generate_node
            result = run_document_generate_node(node_data, context, chat_id=context.get("chat_id", ""))
            context[f"{node_id}.document_paths"] = result.get("document_paths", [])
            context[f"{node_id}.document_files"] = result.get("document_files", [])
            context[f"{node_id}.status"] = result.get("status", "error")
            if node_data.get("is_result", False):
                return "finished", str(result.get("document_paths", [])), True
            return "continue", None, None

        if node_type == "mcp-node":
            if mcp_executor:
                result, _ = run_mcp_node(node_data, context, mcp_executor)
                context[f"{node_id}.result"] = result
                if node_data.get("is_result", False) and result:
                    return "finished", str(result), True
            return "continue", None, None

        if node_type == "feishu-receive-node":
            # 从 context 中读取飞书事件数据（由 webhook 处理器注入）
            context[f"{node_id}.message_content"] = context.get("_feishu_message_content", "")
            context[f"{node_id}.sender_id"] = context.get("_feishu_sender_id", "")
            context[f"{node_id}.sender_name"] = context.get("_feishu_sender_name", "")
            context[f"{node_id}.chat_id"] = context.get("_feishu_chat_id", "")
            context[f"{node_id}.message_id"] = context.get("_feishu_message_id", "")
            context[f"{node_id}.chat_type"] = context.get("_feishu_chat_type", "")

            # 运行时把 chat_id 追加到 feishu_config.json，供技能节点使用
            runtime_chat_id = context.get("_feishu_chat_id", "")
            runtime_app_id = node_data.get("app_id", "")
            if runtime_chat_id and runtime_app_id:
                try:
                    from apps.feishu.services.feishu_service import append_chat_id_to_config
                    append_chat_id_to_config(runtime_app_id, runtime_chat_id)
                except Exception as e:
                    print(f"⚠️ 追加 chat_id 到配置失败: {e}")

            return "continue", None, None

        if node_type == "feishu-send-node":
            from apps.feishu.services.feishu_service import send_feishu_message_from_node
            result = await send_feishu_message_from_node(node_data, context, node_id)
            context[f"{node_id}.message_id"] = result.get("message_id", "")
            context[f"{node_id}.status"] = result.get("status", "success")
            # 保存解析后的消息内容（模板变量已替换），供记忆节点和下游节点使用
            resolved = result.get("resolved_content", "") or result.get("content", "")
            context[f"{node_id}.answer"] = resolved
            if node_data.get("is_result", False):
                return "finished", resolved, True
            return "continue", None, None

        if node_type == "skill-node":
            from apps.skills.skill_executor import execute_skill_node
            result = await execute_skill_node(node_data, context, node_id, db)
            context[f"{node_id}.answer"] = result.get("answer", "")
            context[f"{node_id}.command"] = result.get("command", "")
            context[f"{node_id}.raw_output"] = result.get("raw_output", "")
            skill_id = node_data.get("skill_id") or ""
            context[f"{node_id}.skill_id"] = skill_id
            if node_data.get("is_result", False) and result.get("answer"):
                return "finished", result["answer"], True
            return "continue", None, None

        if node_type == "auto-skill-node":
            from apps.skills.auto_skill_executor import execute_auto_skill_node
            result = await execute_auto_skill_node(node_data, context, node_id, db)
            context[f"{node_id}.answer"] = result.get("answer", "")
            context[f"{node_id}.matched_skill"] = result.get("matched_skill", "")
            context[f"{node_id}.confidence"] = result.get("confidence", 0.0)
            context[f"{node_id}.command"] = result.get("command", "")
            context[f"{node_id}.raw_output"] = result.get("raw_output", "")
            if node_data.get("is_result", False) and result.get("answer"):
                return "finished", result["answer"], True
            return "continue", None, None

        if node_type == "memory-node":
            from apps.application.services.long_term_memory_service import run_memory_node
            result = await run_memory_node(db, node_id, node_data, context)
            context[f"{node_id}.memory_context"] = result.get("memory_context", "")
            context[f"{node_id}.current_context"] = result.get("current_context", "")
            context[f"{node_id}.buffer_content"] = result.get("buffer_content", "")
            context[f"{node_id}.memory_point_count"] = result.get("memory_point_count", 0)
            # 设置通用键，供 ai-chat-node 和 skill-node 使用
            context["_conversation_buffer"] = result.get("buffer_content", "")
            if result.get("error"):
                context[f"{node_id}.error"] = result["error"]
            return "continue", None, None

        if node_type == "tool-node" and node_data.get("code", "").strip():
            # 自定义代码工具节点：执行 code 字段中的用户自定义代码
            code = node_data["code"].strip()
            input_fields = node_data.get("input_field_list") or []
            inputs: Dict[str, Any] = {}
            for field_def in input_fields:
                f_name = field_def.get("name", "")
                f_value = field_def.get("value")
                f_source = field_def.get("source", "custom")
                if f_source == "reference" and isinstance(f_value, list) and len(f_value) >= 2:
                    ref_key = ".".join(str(v) for v in f_value)
                    f_value = context.get(ref_key, f_value)
                if f_name:
                    inputs[f_name] = f_value

            try:
                local_ns: Dict[str, Any] = {"inputs": inputs, "result": None}
                exec(code, {"__builtins__": __builtins__}, local_ns)
                output = local_ns.get("result")
                if output is None:
                    output = ""
                output_str = str(output)
                context[f"{node_id}.result"] = output_str
            except Exception as e:
                context[f"{node_id}.error"] = f"代码执行错误: {e}"
                context[f"{node_id}.result"] = ""
                return "continue", None, None

            if node_data.get("is_result", False) and output_str:
                return "finished", output_str, True
            return "continue", None, None

        if node_type in ("tool-node", "tool-lib-node"):
            if not tool_mapping:
                context[f"{node_id}.error"] = "工具节点未加载工具库映射，请检查节点配置中是否正确设置了 tool_lib_id"
                return "continue", None, None
            result, cfg = await run_tool_node(node_data, context, tool_mapping)
            # 工具返回可能是 dict(success, output, error) 或直接字符串
            if isinstance(result, dict):
                output_str = result.get("output", "") if result.get("success") else result.get("error", str(result))
            else:
                output_str = str(result) if result is not None else ""
            context[f"{node_id}.result"] = output_str
            # 当工具节点勾选「作为结果返回」时，直接以工具输出作为最终回复，不继续执行 ai-chat 等后续节点
            if cfg.is_result:
                return "finished", output_str, True
            return "continue", None, None

        # 应用节点：调用子工作流应用，以其输出作为本节点结果；若勾选「作为结果返回」则直接作为最终回复
        if node_type == "application-node":
            import uuid
            from sqlalchemy import select
            from apps.application.models.application import Application

            application_id = node_data.get("application_id")
            if not application_id:
                context[f"{node_id}.error"] = "未配置应用"
                return "continue", None, None
            try:
                app_uuid = uuid.UUID(application_id)
            except Exception:
                context[f"{node_id}.error"] = "应用ID格式无效"
                return "continue", None, None
            result = await db.execute(select(Application).where(Application.id == app_uuid))
            application = result.scalar_one_or_none()
            if not application:
                context[f"{node_id}.error"] = "应用不存在"
                return "continue", None, None
            app_dict: Dict[str, Any] = application.__dict__ if hasattr(application, "__dict__") else dict(application)
            sub_question = context.get("_current_question") or context.get("start-node.question", "")

            if app_dict.get("type") != "WORK_FLOW":
                # 简单应用：通过 run_simple_application 执行 RAG+LLM，直接得到回复
                if run_simple_application is None:
                    context[f"{node_id}.error"] = "当前环境不支持在应用节点中调用简单应用"
                    return "continue", None, None
                reply_content = await run_simple_application(application_id, sub_question)
                if reply_content is None:
                    context[f"{node_id}.error"] = "简单应用执行失败或未返回结果"
                    context[f"{node_id}.result"] = ""
                    return "continue", None, None
                context[f"{node_id}.result"] = reply_content
                if node_data.get("is_result", True):
                    return "finished", reply_content, True
                return "continue", None, None

            work_flow = app_dict.get("work_flow") or {}
            sub_chat_id = context.get("start-node.chat_id")
            sub_history = context.get("start-node.history_context")
            # 子工作流可能包含 tool-lib-node，需为其单独构建 tool_mapping 并与主工作流合并
            workspace_id = context.get("workspace_id") or context.get("_workspace_id") or "default"
            sub_tool_mapping = build_tool_mapping_for_workflow(db, work_flow, workspace_id)
            merged_tool_mapping = dict(tool_mapping or {})
            if sub_tool_mapping:
                merged_tool_mapping.update(sub_tool_mapping)
            sub_result = await execute_workflow_graph(
                db,
                work_flow,
                question=sub_question,
                chat_id=sub_chat_id,
                history_context=sub_history,
                knowledge_service=knowledge_service if knowledge_service is not None else _DummyKnowledgeService(),
                tool_mapping=merged_tool_mapping if merged_tool_mapping else None,
            )
            if sub_result.orchestration_error:
                context[f"{node_id}.error"] = sub_result.orchestration_error
                context[f"{node_id}.result"] = ""
                return "continue", None, None
            if sub_result.finished and sub_result.reply_content is not None:
                context[f"{node_id}.result"] = sub_result.reply_content
                # 应用节点可直接作为结束节点：未显式关闭「作为结果返回」时默认作为最终回复
                if node_data.get("is_result", True):
                    return "finished", sub_result.reply_content, True
                return "continue", None, None
            context[f"{node_id}.result"] = sub_result.reply_content or ""
            return "continue", None, None

        # 未支持的节点类型：不再走默认分支，直接结束并提示调试信息
        err_msg = f"【工作流调试】未支持的节点类型: {node_type!r}（节点 id={node_id}）。请检查节点配置或后端是否已支持该节点。"
        context[f"{node_id}.error"] = err_msg
        return "finished", err_msg, True

    except Exception as e:
        context[f"{node_id}.error"] = str(e)
        err_msg = f"【工作流调试】节点执行异常（节点 id={node_id}, type={node_type!r}）: {e}"
        return "finished", err_msg, True


async def execute_workflow_graph(
    db: AsyncSession,
    work_flow: Dict[str, Any],
    question: str,
    chat_id: Optional[str] = None,
    history_context: Optional[str] = None,
    base_context: Optional[Dict[str, Any]] = None,
    knowledge_service: Optional[Any] = None,
    mcp_executor: Optional[Callable[..., Any]] = None,
    tool_mapping: Optional[Dict[str, Callable[..., Any]]] = None,
    run_simple_application: Optional[Callable[[str, str], Awaitable[Optional[str]]]] = None,
) -> WorkflowGraphResult:
    """
    按图拓扑执行工作流：使用 WorkflowGraph 做拓扑排序，按层顺序执行节点。
    condition-node 执行后裁剪不可达分支。
    ai-chat-node 始终内联调用 LLM，不再委托给 ChatService。
    执行异常时返回 orchestration_error + node_connection_state，不抛错。
    """
    conn_state = build_node_connection_state(work_flow)

    try:
        graph = WorkflowGraph(work_flow)

        # 验证图结构
        validation_error = graph.validate()

        context = dict(base_context) if base_context else {}
        # 提取用户信息（由 ChatService 通过 base_context 传入）
        user_id_ctx = context.pop("_user_id", None)
        user_type_ctx = context.pop("_user_type", None)
        user_name_ctx = context.pop("_user_name", None)
        file_list_ctx = context.pop("_file_list", None)
        document_texts_ctx = context.pop("_document_texts", None)
        context.update(_init_base_context(
            question, chat_id, history_context,
            user_id=user_id_ctx, user_type=user_type_ctx, user_name=user_name_ctx,
            file_list=file_list_ctx, document_texts=document_texts_ctx,
            start_node_id=graph.start_id,
        ))
        context["_current_question"] = question

        if validation_error:
            return WorkflowGraphResult(
                finished=False,
                orchestration_error=validation_error,
                context=context,
                current_question=question,
                node_connection_state=conn_state,
            )

        # 飞书模式：不在 "finished" 节点立即终止，继续执行下游节点（如 feishu-send-node）
        is_feishu_mode = bool(context.get("_feishu_message_id"))
        feishu_deferred_reply: Optional[str] = None

        # 拓扑排序执行
        layers = graph.topological_layers()
        executed: set = set()
        # 被条件节点裁剪掉的不可达节点
        pruned: set = set()

        for layer in layers:
            for nid in layer:
                if nid in pruned:
                    continue

                node = graph.nodes_by_id.get(nid)
                if not node:
                    continue

                executed.add(nid)

                action, reply_content, is_result = await _run_single_node(
                    db, nid, node, context,
                    knowledge_service=knowledge_service or _DummyKnowledgeService(),
                    mcp_executor=mcp_executor,
                    tool_mapping=tool_mapping,
                    run_simple_application=run_simple_application,
                )

                # 为节点输出添加 stepName 别名，使模板 {{stepName.field}} 也能正确解析
                _props = node.get("properties") or {}
                _step_name = _props.get("stepName", "")
                if _step_name and _step_name != nid:
                    _prefix = f"{nid}."
                    for _k in list(context.keys()):
                        if _k.startswith(_prefix):
                            _alias = f"{_step_name}.{_k[len(_prefix):]}"
                            if _alias not in context:
                                context[_alias] = context[_k]

                # 条件节点执行后，裁剪不可达分支
                node_type = (node.get("type") or "").strip()
                if node_type == "condition-node":
                    # 获取条件节点选中的目标节点
                    chosen = _get_next_nodes(
                        nid, node_type,
                        (node.get("properties") or {}).get("node_data") or {},
                        context, graph.edges_out,
                    )
                    chosen_set = set(chosen)
                    # 所有从条件节点出去的目标
                    all_targets = {tid for tid, _ in graph.edges_out.get(nid, [])}
                    # 裁剪未选中的分支及其下游
                    unchosen = all_targets - chosen_set
                    for u_nid in unchosen:
                        _prune_downstream(u_nid, graph, chosen_set | executed, pruned)

                if action == "finished" and is_result and reply_content is not None:
                    if is_feishu_mode:
                        feishu_deferred_reply = reply_content
                    else:
                        return WorkflowGraphResult(
                            finished=True,
                            reply_content=reply_content,
                            context=context,
                            references=context.get("_rag_references", []),
                            rag_context_text=context.get("_rag_context_text", ""),
                            current_question=context.get("_current_question", question),
                            node_connection_state=conn_state,
                            show_knowledge=context.get("_show_knowledge"),
                            document_paths=_collect_document_paths(context),
                        )

        # 飞书模式：所有节点执行完毕后，返回延迟的回复结果
        if feishu_deferred_reply is not None:
            return WorkflowGraphResult(
                finished=True,
                reply_content=feishu_deferred_reply,
                context=context,
                references=context.get("_rag_references", []),
                rag_context_text=context.get("_rag_context_text", ""),
                current_question=context.get("_current_question", question),
                node_connection_state=conn_state,
                show_knowledge=context.get("_show_knowledge"),
                document_paths=_collect_document_paths(context),
            )

        # 图执行完毕但未产生回复：不退化到 AI 对话，直接返回调试提示
        debug_tip = (
            "工作流已执行完毕但未产生回复。请检查："
            "1) 是否包含「回复节点」或勾选「作为结果返回」的应用节点；"
            "2) 节点连线是否正确。"
            "可在调试窗口查看节点连接状态与各节点错误信息。"
        )
        return WorkflowGraphResult(
            finished=False,
            orchestration_error=debug_tip,
            context=context,
            current_question=context.get("_current_question", question),
            node_connection_state=conn_state,
        )
    except Exception as e:
        return WorkflowGraphResult(
            finished=False,
            orchestration_error=str(e),
            node_connection_state=conn_state,
            current_question=question,
        )


def _prune_downstream(
    node_id: str,
    graph: WorkflowGraph,
    protected: set,
    pruned: set,
) -> None:
    """递归标记不可达的下游节点为 pruned，但不裁剪 protected 集合中的节点。"""
    if node_id in protected or node_id in pruned:
        return
    pruned.add(node_id)
    for tid, _ in graph.edges_out.get(node_id, []):
        _prune_downstream(tid, graph, protected, pruned)


class _DummyKnowledgeService:
    """knowledge_service 为 None 时的占位实现。"""

    async def _vector_search(self, **kwargs):
        return []

    async def _hybrid_search(self, **kwargs):
        return []

    async def _full_text_search(self, **kwargs):
        return []


__all__ = [
    "WorkflowGraph",
    "WorkflowGraphResult",
    "build_node_connection_state",
    "execute_workflow_graph",
]
