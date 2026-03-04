import uuid
import logging
import json
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, desc


def _safe_uuid(value: str) -> uuid.UUID:
    """安全地将字符串转为 UUID。如果不是合法 UUID，则基于字符串生成确定性 UUID。"""
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError):
        return uuid.uuid5(uuid.NAMESPACE_URL, str(value))

from apps.chat.models.chat import (
    ChatSession, ChatMessage, ChatConfig,
    ChatSessionCreate, ChatSessionUpdate, ChatSessionResponse,
    ChatMessageCreate, ChatMessageResponse, ChatRequest, ChatResponse,
    ChatConfigUpdate, ChatConfigResponse
)
from apps.chat.services.ai_model_service import ai_model_service
# [New Import] Import Knowledge Service for RAG
from apps.knowledge.services.knowledge_service import KnowledgeService
from apps.application.services.workflow_runtime import (
    execute_workflow_graph,
    WorkflowGraphResult,
)

logger = logging.getLogger(__name__)

class ChatService:
    """聊天服务"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        # [New] Initialize Knowledge Service
        self.knowledge_service = KnowledgeService(db)

    async def _get_default_llm_model_id(self) -> Optional[str]:
        """获取一个默认可用的LLM模型ID"""
        from apps.models_provider.services.model_service import ModelService
        model_service = ModelService(self.db)
        models_page = await model_service.get_models("default", current_page=1, page_size=50)
        for m in models_page.get("records", []):
            if m.get("model_type") == "LLM" and m.get("status") == "SUCCESS":
                return m.get("id")
        return None

    # ================= 核心辅助逻辑：自动重命名 =================
    async def update_session_name_if_new(self, session_id: str, user_message: str):
        """
        如果当前会话名称是默认值，则使用用户消息的前30个字符重命名
        """
        try:
            result = await self.db.execute(
                select(ChatSession).where(ChatSession.id == uuid.UUID(session_id))
            )
            session = result.scalar_one_or_none()
            
            # 兼容多种“默认名称”写法：
            # - 后端默认: "新对话" / "New Chat"
            # - 前端 i18n: "新建对话" (chat.createChat)
            # - 以及空字符串或仅空白
            if session:
                raw_name = (session.name or "").strip()
                default_names = {
                    "新对话",
                    "新建对话",
                    "New Chat",
                    "New chat",
                    "New Conversation",
                }
                if not raw_name or raw_name in default_names:
                    new_name = user_message.strip()[:30]
                    if len(user_message) > 30:
                        new_name += "..."
                    
                    await self.db.execute(
                        update(ChatSession)
                        .where(ChatSession.id == uuid.UUID(session_id))
                        .values(name=new_name, update_time=datetime.utcnow())
                    )
                    await self.db.commit()
        except Exception as e:
            print(f"⚠️ 自动更新会话标题失败: {e}")
            pass

    # ================= Session CRUD =================

    async def create_session(self, session_data: ChatSessionCreate, user_id: str) -> ChatSessionResponse:
        """创建聊天会话"""
        new_id = uuid.uuid4()
        session = ChatSession(
            id=new_id,
            user_id=_safe_uuid(user_id),
            name=session_data.name or "新对话",
            knowledge_id=uuid.UUID(session_data.knowledge_id) if session_data.knowledge_id else None,
            model_provider=session_data.model_provider,
            model_name=session_data.model_name,
            is_active=True,
            create_time=datetime.utcnow(),
            update_time=datetime.utcnow()
        )
        
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        
        return ChatSessionResponse(
            id=str(session.id),
            user_id=str(session.user_id),
            name=session.name,
            knowledge_id=str(session.knowledge_id) if session.knowledge_id else None,
            model_provider=session.model_provider,
            model_name=session.model_name,
            is_active=session.is_active,
            create_time=session.create_time,
            update_time=session.update_time,
            message_count=0
        )
    
    async def get_session_by_id(self, session_id: str, user_id: str) -> Optional[ChatSession]:
        """根据ID获取聊天会话 (增强健壮性)"""
        try:
            # 1. ID 预处理
            if isinstance(session_id, str):
                session_id = session_id.strip()
                try:
                    uid = uuid.UUID(session_id)
                except ValueError:
                    print(f"⚠️ [ChatService] Invalid UUID string: {session_id}")
                    return None
            elif isinstance(session_id, uuid.UUID):
                uid = session_id
            else:
                return None

            # 2. User ID 预处理
            if isinstance(user_id, str):
                u_uid = _safe_uuid(user_id)
            else:
                u_uid = user_id

            # 3. 执行查询
            result = await self.db.execute(
                select(ChatSession)
                .where(ChatSession.id == uid)
                .where(ChatSession.user_id == u_uid)
                .where(ChatSession.is_active == True)
            )
            session = result.scalar_one_or_none()
            
            if session:
                print(f"✅ [ChatService] Found session: {session.id}")
            else:
                print(f"⚠️ [ChatService] Session not found or inactive: {uid}")
            
            return session
        except Exception as e:
            print(f"❌ [ChatService] get_session_by_id error: {e}")
            return None
    
    async def list_sessions(self, user_id: str, skip: int = 0, limit: int = 100) -> List[ChatSessionResponse]:
        """获取聊天会话列表"""
        result = await self.db.execute(
            select(ChatSession)
            .where(ChatSession.user_id == _safe_uuid(user_id))
            .where(ChatSession.is_active == True)
            .order_by(ChatSession.update_time.desc())
            .offset(skip)
            .limit(limit)
        )
        sessions = result.scalars().all()
        
        responses = []
        for session in sessions:
            message_count = await self.get_message_count(session.id)
            response = ChatSessionResponse(
                id=str(session.id),
                user_id=str(session.user_id),
                name=session.name,
                knowledge_id=str(session.knowledge_id) if session.knowledge_id else None,
                model_provider=session.model_provider,
                model_name=session.model_name,
                is_active=session.is_active,
                create_time=session.create_time,
                update_time=session.update_time,
                message_count=message_count
            )
            responses.append(response)
        
        return responses
    
    async def update_session(self, session_id: str, session_data: ChatSessionUpdate, user_id: str) -> Optional[ChatSessionResponse]:
        """更新聊天会话"""
        session = await self.get_session_by_id(session_id, user_id)
        if not session:
            return None
        
        update_data = session_data.dict(exclude_unset=True)
        if update_data:
            await self.db.execute(
                update(ChatSession)
                .where(ChatSession.id == uuid.UUID(session_id))
                .values(**update_data, update_time=datetime.utcnow())
            )
            await self.db.commit()
            await self.db.refresh(session)
        
        return ChatSessionResponse(
            id=str(session.id),
            user_id=str(session.user_id),
            name=session.name,
            knowledge_id=str(session.knowledge_id) if session.knowledge_id else None,
            model_provider=session.model_provider,
            model_name=session.model_name,
            is_active=session.is_active,
            create_time=session.create_time,
            update_time=session.update_time,
            message_count=await self.get_message_count(session.id)
        )
    
    async def delete_session(self, session_id: str, user_id: str) -> bool:
        """删除聊天会话 - 软删除"""
        session = await self.get_session_by_id(session_id, user_id)
        if not session:
            return False
        
        result = await self.db.execute(
            update(ChatSession)
            .where(ChatSession.id == uuid.UUID(session_id))
            .values(is_active=False, update_time=datetime.utcnow())
        )
        await self.db.commit()
        return result.rowcount > 0
    
    # ================= Message Logic =================

    async def get_message_count(self, session_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.count(ChatMessage.id))
            .where(ChatMessage.session_id == session_id)
        )
        return result.scalar() or 0
    
    async def get_messages(self, session_id: str, user_id: str, skip: int = 0, limit: int = 100) -> List[ChatMessageResponse]:
        """获取聊天消息列表"""
        session = await self.get_session_by_id(session_id, user_id)
        if not session:
            return []
        
        result = await self.db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == uuid.UUID(session_id))
            .order_by(ChatMessage.create_time.asc())
            .offset(skip)
            .limit(limit)
        )
        messages = result.scalars().all()
        
        responses = []
        for msg in messages:
            response = ChatMessageResponse(
                id=str(msg.id),
                session_id=str(msg.session_id),
                role=msg.role,
                content=msg.content,
                tokens_used=msg.tokens_used,
                model_response=msg.model_response,
                message_metadata=msg.message_metadata,
                create_time=msg.create_time
            )
            responses.append(response)
        return responses
    
    async def add_message(self, session_id: str, message_data: ChatMessageCreate, user_id: str) -> ChatMessageResponse:
        """添加聊天消息"""
        session = await self.get_session_by_id(session_id, user_id)
        if not session:
            raise ValueError("Session not found or no permission")
        
        tokens_used = ai_model_service.estimate_tokens(message_data.content)
        
        message = ChatMessage(
            id=uuid.uuid4(),
            session_id=uuid.UUID(session_id),
            role=message_data.role,
            content=message_data.content,
            tokens_used=tokens_used,
            create_time=datetime.utcnow()
        )
        
        self.db.add(message)
        
        # 同时更新会话的 update_time
        await self.db.execute(
            update(ChatSession)
            .where(ChatSession.id == uuid.UUID(session_id))
            .values(update_time=datetime.utcnow())
        )

        await self.db.commit()
        await self.db.refresh(message)
        
        return ChatMessageResponse(
            id=str(message.id),
            session_id=str(message.session_id),
            role=message.role,
            content=message.content,
            tokens_used=message.tokens_used,
            model_response=message.model_response,
            message_metadata=message.message_metadata,
            create_time=message.create_time
        )
    
    # ================= Chat Flow =================

    async def chat(self, chat_request: ChatRequest, user_id: str) -> ChatResponse:
        """处理聊天请求（非流式）"""
        session_id = chat_request.session_id
        if not session_id:
            session_data = ChatSessionCreate(
                name="新对话",
                model_provider=chat_request.model_provider or "oneapi",
                model_name=chat_request.model_name or "gpt-3.5-turbo",
                knowledge_id=chat_request.knowledge_id
            )
            session = await self.create_session(session_data, user_id)
            session_id = str(session.id)
        else:
            session = await self.get_session_by_id(session_id, user_id)
            if not session:
                raise ValueError("Session not found or no permission")
        
        # 添加用户消息
        user_message = ChatMessageCreate(content=chat_request.message, role="user")
        await self.add_message(session_id, user_message, user_id)
        await self.update_session_name_if_new(session_id, chat_request.message)
        
        # 准备上下文
        messages = await self.get_messages(session_id, user_id, limit=20)
        ai_messages = []
        for msg in messages[-10:]:
            ai_messages.append({"role": msg.role, "content": msg.content})
        
        try:
            selected_model_id = chat_request.model_id or await self._get_default_llm_model_id()
            
            if not selected_model_id and not (session.model_provider and session.model_name):
                 raise ValueError("未找到可用的 AI 模型配置")

            ai_response = await ai_model_service.chat_completion(
                messages=ai_messages,
                model_provider=session.model_provider,
                model_name=session.model_name,
                temperature=chat_request.temperature or 0.7,
                max_tokens=chat_request.max_tokens or 2048,
                model_id=selected_model_id,
                db_session=self.db
            )
            
            ai_message = ChatMessageCreate(content=ai_response["content"], role="assistant")
            ai_msg_response = await self.add_message(session_id, ai_message, user_id)
            
            await self.db.execute(
                update(ChatMessage)
                .where(ChatMessage.id == uuid.UUID(ai_msg_response.id))
                .values(tokens_used=ai_response.get("tokens_used", 0))
            )
            await self.db.commit()
            
            return ChatResponse(
                session_id=session_id,
                message_id=str(ai_msg_response.id),
                content=ai_response["content"],
                tokens_used=ai_response.get("tokens_used", 0),
                model_response=ai_response.get("model", "unknown")
            )
            
        except Exception as e:
            error_content = f"Error: {str(e)}"
            error_message = ChatMessageCreate(content=error_content, role="assistant")
            error_msg_response = await self.add_message(session_id, error_message, user_id)
            
            return ChatResponse(
                session_id=session_id,
                message_id=str(error_msg_response.id),
                content=error_content,
                tokens_used=0,
                model_response="error"
            )

    async def stream_chat(self, chat_request: ChatRequest, user_id: str):
        """流式聊天处理逻辑 (防中断丢失版)"""
        session_id = chat_request.session_id
        if not session_id:
            session_data = ChatSessionCreate(
                name="新对话",
                model_provider=chat_request.model_provider or "oneapi",
                model_name=chat_request.model_name or "gpt-3.5-turbo",
                knowledge_id=chat_request.knowledge_id
            )
            session = await self.create_session(session_data, user_id)
            session_id = str(session.id)
        else:
            session = await self.get_session_by_id(session_id, user_id)
            if not session:
                yield "Error: Session not found or permission denied"
                return

        user_message = ChatMessageCreate(content=chat_request.message, role="user")
        await self.add_message(session_id, user_message, user_id)
        await self.update_session_name_if_new(session_id, chat_request.message)

        messages = await self.get_messages(session_id, user_id, limit=20)
        ai_messages = []
        for msg in messages[-10:]:
            ai_messages.append({"role": msg.role, "content": msg.content})
        
        if not ai_messages or ai_messages[-1]["content"] != chat_request.message:
             ai_messages.append({"role": "user", "content": chat_request.message})

        full_response = "" 
        
        try:
            selected_model_id = chat_request.model_id or await self._get_default_llm_model_id()
            
            async for chunk in ai_model_service.stream_chat_completion(
                messages=ai_messages,
                model_provider=session.model_provider,
                model_name=session.model_name,
                temperature=chat_request.temperature or 0.7,
                max_tokens=chat_request.max_tokens or 2048,
                model_id=selected_model_id,
                db_session=self.db
            ):
                full_response += chunk
                yield chunk

        except Exception as e:
            error_msg = f"\n\n[System Error]: {str(e)}"
            yield error_msg
            print(f"❌ 流式生成出错: {e}")
            full_response += f"\n[错误中断: {str(e)}]"

        finally:
            if full_response:
                try:
                    tokens_used = ai_model_service.estimate_tokens(full_response)
                    ai_message = ChatMessage(
                        id=uuid.uuid4(),
                        session_id=uuid.UUID(session_id),
                        role="assistant",
                        content=full_response,
                        tokens_used=tokens_used,
                        model_response=session.model_name,
                        create_time=datetime.utcnow()
                    )
                    self.db.add(ai_message)
                    await self.db.execute(
                        update(ChatSession)
                        .where(ChatSession.id == uuid.UUID(session_id))
                        .values(update_time=datetime.utcnow())
                    )
                    await self.db.commit()
                    print(f"✅ 会话 {session_id} AI回复保存成功 (即使中断)")
                except Exception as save_err:
                    print(f"❌ 保存聊天记录失败: {save_err}")
                    await self.db.rollback()

    # ================= 简单应用 RAG 与高级编排图执行器（拆开避免混用产生 bug） =================

    async def _do_rag_retrieval(
        self,
        knowledge_id_list: List[str],
        knowledge_setting: Dict[str, Any],
        query_text: str,
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """简单应用 RAG 执行：按知识库列表与检索配置做召回，返回 (context_text, references)。"""
        context_text = ""
        references: List[Dict[str, Any]] = []
        if not knowledge_id_list:
            return context_text, references

        similarity_threshold = knowledge_setting.get("similarity", 0.6)
        top_k = knowledge_setting.get("top_n", 3)
        search_mode = knowledge_setting.get("search_mode", "embedding")

        kb_name_map: Dict[str, Any] = {}
        try:
            from apps.knowledge.models.knowledge import Knowledge
            for kb_id in knowledge_id_list:
                try:
                    r = await self.db.execute(select(Knowledge.name).where(Knowledge.id == uuid.UUID(kb_id)))
                    row = r.scalar_one_or_none()
                    if row is not None:
                        kb_name_map[str(kb_id)] = row
                except Exception:
                    kb_name_map[str(kb_id)] = None
        except Exception:
            pass

        all_chunks: List[Dict[str, Any]] = []
        for kb_id in knowledge_id_list:
            try:
                chunks: List[Dict[str, Any]] = []
                if search_mode == "blend":
                    chunks = await self.knowledge_service._hybrid_search(
                        knowledge_id=kb_id,
                        query_text=query_text,
                        similarity_threshold=similarity_threshold,
                        top_number=top_k,
                    )
                elif search_mode == "keywords":
                    chunks = await self.knowledge_service._full_text_search(
                        knowledge_id=kb_id,
                        query_text=query_text,
                        similarity_threshold=similarity_threshold,
                        top_number=top_k,
                    )
                else:
                    chunks = await self.knowledge_service._vector_search(
                        knowledge_id=kb_id,
                        query_text=query_text,
                        similarity_threshold=similarity_threshold,
                        top_number=top_k,
                    )
                for c in chunks:
                    c["knowledge_id"] = kb_id
                all_chunks.extend(chunks)
            except Exception as e:
                print(f"❌ [RAG] 检索知识库 {kb_id} 出错: {e}")

        all_chunks.sort(key=lambda x: x.get("score", x.get("similarity", 0)), reverse=True)
        top_chunks = all_chunks[:top_k]
        if not top_chunks:
            return context_text, references

        context_parts: List[str] = []
        for idx, c in enumerate(top_chunks):
            content = c.get("content", "")
            context_parts.append(f"{idx+1}. {content}")
            score_val = c.get("score", c.get("similarity", 0))
            doc_name_val = c.get("document_name") or c.get("doc_name", "Unknown Document")
            kid = c.get("knowledge_id")
            kb_name = (kb_name_map.get(str(kid)) if kid else None) or "未知知识库"
            references.append({
                "id": c.get("id"),
                "content": content,
                "doc_name": doc_name_val,
                "document_name": doc_name_val,
                "score": score_val,
                "similarity": score_val,
                "knowledge_id": kid,
                "knowledge_name": kb_name,
            })
        context_text = "\n\n".join(context_parts)
        return context_text, references

    def _build_tool_mapping(
        self, work_flow: Dict[str, Any], workspace_id: str
    ) -> Optional[Dict[str, Any]]:
        """从工作流中的 tool-lib-node 构建 tool_mapping，供 execute_workflow_graph 调用工具。"""
        from apps.tools.services.tool_service import ToolService
        nodes = (work_flow or {}).get("nodes") or []
        tool_nodes = [n for n in nodes if n.get("type") in ("tool-node", "tool-lib-node")]
        if not tool_nodes:
            return None
        tool_service = ToolService(self.db)
        mapping = {}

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

    async def _record_answer_to_memory(
        self,
        work_flow: Dict[str, Any],
        chat_id: str,
        answer: str,
    ) -> None:
        """将 AI 最终回复记录到长期记忆缓冲区（如果工作流包含 memory-node）。"""
        if not chat_id or not answer:
            return
        memory_nodes = [
            n for n in (work_flow or {}).get("nodes", [])
            if n.get("type") == "memory-node"
        ]
        if not memory_nodes:
            return
        memory_node_id = memory_nodes[0].get("id", "")
        if not memory_node_id:
            return
        try:
            from apps.application.services.long_term_memory_service import record_answer_to_buffer
            await record_answer_to_buffer(self.db, chat_id, memory_node_id, answer)
        except Exception as e:
            print(f"⚠️ ChatService: 记录AI回答到长期记忆失败: {e}")

    async def _run_workflow_graph(
        self,
        work_flow: Dict[str, Any],
        question: str,
        chat_id: str,
        history_context: Optional[str],
        workspace_id: str = "default",
        user_id: Optional[str] = None,
        file_list: Optional[List[Dict[str, Any]]] = None,
        document_texts: Optional[str] = None,
    ) -> Optional[WorkflowGraphResult]:
        """高级编排图执行器：按 nodes/edges 拓扑与分支执行，返回图结果；异常时返回带 orchestration_error 的结果，不退化。"""
        from apps.application.services.workflow_runtime import build_node_connection_state
        if not work_flow or not work_flow.get("nodes"):
            return WorkflowGraphResult(
                orchestration_error="工作流无节点，请先添加并连接节点。",
                node_connection_state=build_node_connection_state(work_flow or {}),
            )
        tool_mapping = self._build_tool_mapping(work_flow, workspace_id)
        if tool_mapping:
            print(f"🔍 [WORKFLOW] 已加载 {len(tool_mapping)} 个工具节点执行器")
        base_ctx: Dict[str, Any] = {"workspace_id": workspace_id, "_user_id": user_id or ""}
        if file_list:
            base_ctx["_file_list"] = file_list
        if document_texts:
            base_ctx["_document_texts"] = document_texts
        return await execute_workflow_graph(
            self.db,
            work_flow,
            question=question,
            chat_id=chat_id,
            history_context=history_context,
            base_context=base_ctx,
            knowledge_service=self.knowledge_service,
            tool_mapping=tool_mapping,
            run_simple_application=self._run_simple_application,
        )

    async def _run_simple_application(self, application_id: str, question: str) -> Optional[str]:
        """在工作流应用节点中调用简单应用：RAG 检索 + LLM，不创建会话，直接返回回复内容。"""
        from apps.application.models.application import Application
        try:
            app_uuid = uuid.UUID(application_id)
        except Exception:
            return None
        result = await self.db.execute(select(Application).where(Application.id == app_uuid))
        application = result.scalar_one_or_none()
        if not application:
            return None
        app_type = getattr(application, "type", None)
        if app_type == "WORK_FLOW":
            return None
        raw_kl = getattr(application, "knowledge_id_list", None)
        if isinstance(raw_kl, (list, tuple)):
            knowledge_id_list = list(raw_kl)
        elif raw_kl is not None:
            knowledge_id_list = [str(raw_kl)] if raw_kl else []
        else:
            knowledge_id_list = []
        knowledge_setting = getattr(application, "knowledge_setting", None) or {}
        model_id = getattr(application, "model_id", None)
        if not model_id:
            model_id = await self._get_default_llm_model_id()
        if not model_id:
            return None
        model_setting = getattr(application, "model_setting", None) or {}
        context_text, _references = await self._do_rag_retrieval(
            knowledge_id_list, knowledge_setting, question
        )
        tpl = (model_setting.get("prompt") or "").strip() or "You are a helpful AI assistant."
        if context_text:
            system_prompt = tpl.replace("{data}", context_text).replace("{question}", question)
        else:
            system_prompt = tpl.replace("{question}", question) if "{question}" in tpl else tpl
        m_info = await self._get_model_from_registry(model_id, self.db)
        provider = (m_info.get("provider") if m_info else None) or "openai"
        model_name = (m_info.get("model_name") if m_info else None) or "gpt-3.5-turbo"
        ai_response = await ai_model_service.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
            model_provider=provider,
            model_name=model_name,
            model_id=model_id,
            db_session=self.db,
            temperature=0.7,
            max_tokens=2048,
            stream=False,
        )
        return (ai_response or {}).get("content")

    async def stream_application_chat(self, chat_request: ChatRequest, user_id: str):
        """流式应用聊天：绑定应用设置中的知识库，做 RAG 召回并流式返回（供「去对话」使用）"""
        application_id = getattr(chat_request, "application_id", None)
        if not application_id or application_id.startswith("debug-"):
            # 无有效应用 ID 时退化为普通流式聊天
            async for chunk in self.stream_chat(chat_request, user_id):
                yield chunk
            return

        from apps.application.models.application import Application
        application = None
        try:
            result = await self.db.execute(select(Application).where(Application.id == uuid.UUID(application_id)))
            application = result.scalar_one_or_none()
        except Exception:
            pass

        if not application:
            print(f"⚠️ [RAG] 未找到应用: {application_id}，退化为普通流式聊天")
            async for chunk in self.stream_chat(chat_request, user_id):
                yield chunk
            return

        # === 1. 根据应用类型决定“谁说了算” ===
        # - 普通应用：继续使用应用级 RAG 配置
        # - 工作流应用：优先完全由工作流节点控制（AI 对话节点 & 检索节点），应用级仅做兜底
        model_id = None
        knowledge_id_list: List[str] = []
        knowledge_setting: Dict[str, Any] = {}

        try:
            app_dict: Dict[str, Any] = application.__dict__ if hasattr(application, "__dict__") else dict(application)
            app_type = app_dict.get("type")

            if app_type == "WORK_FLOW":
                print(f"🔍 [WORKFLOW] 流式对话 - 检测到工作流应用: application_id={application_id}")
                # 工作流应用：完全由工作流引擎控制，不需要预提取节点配置
                # AI 对话节点的模型/参数由 workflow_runtime 内联处理
                model_id = application.model_id or await self._get_default_llm_model_id()
            else:
                print(f"🔍 [RAG] 非工作流应用类型: {app_type!r}，使用应用级配置")
                # === 非工作流应用：保持原有应用级 RAG 行为 ===
                model_id = application.model_id or await self._get_default_llm_model_id()
                knowledge_id_list = application.knowledge_id_list or []
                knowledge_setting = application.knowledge_setting or {}
        except Exception as e:
            print(f"⚠️ [WORKFLOW] 解析应用/工作流配置失败，回退到应用级配置: {e}")
            model_id = application.model_id or await self._get_default_llm_model_id()
            knowledge_id_list = application.knowledge_id_list or []
            knowledge_setting = application.knowledge_setting or {}

        # 会话：创建或获取
        session_id = chat_request.session_id
        if not session_id:
            session_data = ChatSessionCreate(
                name="新对话",
                model_provider=chat_request.model_provider or "oneapi",
                model_name=chat_request.model_name or "gpt-3.5-turbo",
                knowledge_id=chat_request.knowledge_id
            )
            session = await self.create_session(session_data, user_id)
            session_id = str(session.id)
        else:
            session = await self.get_session_by_id(session_id, user_id)
            if not session:
                yield "Error: Session not found or permission denied"
                return

        user_message = ChatMessageCreate(content=chat_request.message, role="user")
        await self.add_message(session_id, user_message, user_id)
        await self.update_session_name_if_new(session_id, chat_request.message)

        # 高级编排 / 文件上传处理
        history_limit = 10
        # 提取上传文件内容（所有应用类型通用）
        document_texts_for_ctx = None
        file_list_for_ctx = None
        if chat_request.file_list:
            from apps.oss.file_reader import extract_files_content
            file_list_for_ctx = chat_request.file_list
            extracted = extract_files_content(chat_request.file_list)
            doc_parts = [f"[{e['name']}]\n{e['content']}" for e in extracted if e.get("content")]
            if doc_parts:
                document_texts_for_ctx = "\n\n---\n\n".join(doc_parts)
        app_dict_stream = application.__dict__ if hasattr(application, "__dict__") else dict(application)
        if app_dict_stream.get("type") == "WORK_FLOW":
            work_flow_for_run = (app_dict_stream.get("work_flow") or {}).copy()
            wf_nodes = work_flow_for_run.get("nodes") or []
            # dialogue_number 仅用于构建历史上下文
            ai_node = next((n for n in wf_nodes if n.get("type") == "ai-chat-node"), None)
            if ai_node:
                node_data = (ai_node.get("properties") or {}).get("node_data") or {}
                dn = node_data.get("dialogue_number", 5)
                if isinstance(dn, (int, float)) and dn >= 0:
                    history_limit = min(50, max(2, int(dn) * 2))
            history_context_stream: Optional[str] = None
            msgs = await self.get_messages(session_id, user_id, limit=history_limit)
            if msgs:
                parts = [f"{m.role}: {m.content}" for m in msgs[-history_limit:] if getattr(m, "content", None)]
                history_context_stream = "\n".join(parts) if parts else None
            ws_id = getattr(application, "workspace_id", None) or "default"
            graph_result = await self._run_workflow_graph(
                work_flow_for_run,
                question=chat_request.message,
                chat_id=session_id,
                history_context=history_context_stream,
                workspace_id=ws_id,
                user_id=user_id,
                file_list=file_list_for_ctx,
                document_texts=document_texts_for_ctx,
            )
            # 工作流结果：始终发送 workflow_debug 到前端，供 F12 控制台输出节点连接状态
            if graph_result is not None:
                workflow_debug = {
                    "node_connection_state": getattr(graph_result, "node_connection_state", None),
                    "orchestration_error": getattr(graph_result, "orchestration_error", None),
                }
                try:
                    yield f"data: {json.dumps({'type': 'metadata', 'workflow_debug': workflow_debug}, ensure_ascii=False)}\n\n"
                except Exception:
                    pass
            # 编排异常：不退化到 AI 对话，直接返回错误信息与节点连接状态
            if graph_result is not None and getattr(graph_result, "orchestration_error", None):
                err_msg = graph_result.orchestration_error or "编排执行异常"
                conn_state = getattr(graph_result, "node_connection_state", None) or {}
                summary = conn_state.get("summary", "")
                nodes_str = json.dumps(conn_state.get("nodes", []), ensure_ascii=False, indent=2)
                edges_str = json.dumps(conn_state.get("edges", []), ensure_ascii=False, indent=2)
                reply_content = (
                    f"【编排异常】{err_msg}\n\n"
                    f"当前节点连接状态：{summary}\n"
                    f"节点列表：\n{nodes_str}\n\n"
                    f"连接关系：\n{edges_str}\n\n"
                    "请检查工作流配置与连线后重试。F12 控制台可查看完整 workflow_debug。"
                )
                yield reply_content
                ai_message = ChatMessage(
                    id=uuid.uuid4(),
                    session_id=uuid.UUID(session_id),
                    role="assistant",
                    content=reply_content,
                    tokens_used=0,
                    model_response=None,
                    message_metadata={"workflow_debug": workflow_debug} if graph_result else None,
                    create_time=datetime.utcnow(),
                )
                self.db.add(ai_message)
                await self.db.execute(
                    update(ChatSession).where(ChatSession.id == uuid.UUID(session_id)).values(update_time=datetime.utcnow())
                )
                await self.db.commit()
                return
            if graph_result and graph_result.finished:
                reply_content = graph_result.reply_content or ""
                refs_for_meta = getattr(graph_result, "references", None) or []
                show_knowledge_val = getattr(graph_result, "show_knowledge", None)
                doc_paths_val = getattr(graph_result, "document_paths", None) or []
                # 发送 show_knowledge + references + document_paths 元数据
                meta_event: Dict[str, Any] = {'type': 'metadata'}
                if show_knowledge_val is not None:
                    meta_event['show_knowledge'] = show_knowledge_val
                if refs_for_meta:
                    meta_event['references'] = refs_for_meta
                if doc_paths_val:
                    meta_event['document_paths'] = doc_paths_val
                if len(meta_event) > 1:
                    try:
                        yield f"data: {json.dumps(meta_event, ensure_ascii=False)}\n\n"
                    except Exception:
                        pass
                # 将工作流回复内容也包装为 SSE 格式，确保前端能正确解析（与 metadata 格式一致）
                if reply_content:
                    yield f"data: {json.dumps({'type': 'content', 'content': reply_content}, ensure_ascii=False)}\n\n"
                full_response = reply_content
                metadata = {"references": refs_for_meta} if refs_for_meta else None
                ai_message = ChatMessage(
                    id=uuid.uuid4(),
                    session_id=uuid.UUID(session_id),
                    role="assistant",
                    content=full_response,
                    tokens_used=0,
                    model_response=None,
                    message_metadata=metadata,
                    create_time=datetime.utcnow(),
                )
                self.db.add(ai_message)
                await self.db.execute(
                    update(ChatSession).where(ChatSession.id == uuid.UUID(session_id)).values(update_time=datetime.utcnow())
                )
                await self.db.commit()
                # 将 AI 最终回复记录到长期记忆缓冲区
                if full_response:
                    await self._record_answer_to_memory(work_flow_for_run, session_id, full_response)
                return
            # 工作流执行完毕但未产生回复
            no_output_msg = "工作流已执行完毕但未产生回复。请检查工作流配置。"
            yield no_output_msg
            ai_message = ChatMessage(
                id=uuid.uuid4(),
                session_id=uuid.UUID(session_id),
                role="assistant",
                content=no_output_msg,
                tokens_used=0,
                model_response=None,
                create_time=datetime.utcnow(),
            )
            self.db.add(ai_message)
            await self.db.execute(
                update(ChatSession).where(ChatSession.id == uuid.UUID(session_id)).values(update_time=datetime.utcnow())
            )
            await self.db.commit()
            return

        # === 非工作流应用：简单应用 RAG + LLM ===
        context_text = ""
        references: List[Dict[str, Any]] = []
        user_message_for_prompt = chat_request.message
        if knowledge_id_list:
            context_text, references = await self._do_rag_retrieval(
                knowledge_id_list,
                knowledge_setting,
                user_message_for_prompt,
            )
            if context_text:
                print(f"✅ [RAG] 召回 {len(references)} 个片段，注入上下文")

        # 构建消息
        system_prompt = "You are a helpful AI assistant."
        if context_text:
            system_prompt = (
                "You are an intelligent assistant. Use the following context to answer the user's question.\n"
                "If the answer is not in the context, say you don't know, but try to be helpful.\n\n"
                f"Context:\n{context_text}\n\n"
            )
        # 将上传文件内容注入用户消息，让 LLM 能够参考文件内容
        if document_texts_for_ctx:
            user_message_for_prompt = (
                f"{user_message_for_prompt}\n\n"
                f"以下是用户上传的文件内容，请参考：\n\n{document_texts_for_ctx}"
            )
        messages = await self.get_messages(session_id, user_id, limit=max(20, history_limit))
        ai_messages = [{"role": "system", "content": system_prompt}]
        for msg in messages[-history_limit:]:
            if msg.role != "system":
                ai_messages.append({"role": msg.role, "content": msg.content})
        if not ai_messages or ai_messages[-1].get("content") != user_message_for_prompt:
            ai_messages.append({"role": "user", "content": user_message_for_prompt})

        full_response = ""
        try:
            # 在开始流式输出前，先发送一段元数据 JSON（供前端知识来源组件使用）
            if references:
                print(f"✅ [STREAM] 准备发送 references 元数据, 数量: {len(references)}")
                meta_payload: Dict[str, Any] = {
                    "type": "metadata",
                    "references": references,
                    "reference_count": len(references),
                }
                # 附带 show_knowledge 控制
                if graph_result and getattr(graph_result, "show_knowledge", None) is not None:
                    meta_payload["show_knowledge"] = graph_result.show_knowledge
                try:
                    yield f"data: {json.dumps(meta_payload, ensure_ascii=False)}\n\n"
                except Exception as meta_err:
                    print(f"⚠️ [RAG] 发送引用元数据失败: {meta_err}")

            async for chunk in ai_model_service.stream_chat_completion(
                messages=ai_messages,
                model_provider=session.model_provider,
                model_name=session.model_name,
                temperature=chat_request.temperature or 0.7,
                max_tokens=chat_request.max_tokens or 2048,
                model_id=chat_request.model_id or model_id,
                db_session=self.db
            ):
                full_response += chunk
                yield chunk
        except Exception as e:
            error_msg = f"\n\n[System Error]: {str(e)}"
            yield error_msg
            full_response += error_msg
        finally:
            if full_response:
                try:
                    tokens_used = ai_model_service.estimate_tokens(full_response)
                    metadata = None
                    if references:
                        metadata = {
                            "references": references,
                            "reference_count": len(references),
                        }
                    ai_message = ChatMessage(
                        id=uuid.uuid4(),
                        session_id=uuid.UUID(session_id),
                        role="assistant",
                        content=full_response,
                        tokens_used=tokens_used,
                        model_response=session.model_name,
                        message_metadata=metadata,
                        create_time=datetime.utcnow()
                    )
                    self.db.add(ai_message)
                    await self.db.execute(
                        update(ChatSession)
                        .where(ChatSession.id == uuid.UUID(session_id))
                        .values(update_time=datetime.utcnow())
                    )
                    await self.db.commit()
                except Exception as save_err:
                    print(f"❌ 保存聊天记录失败: {save_err}")
                    await self.db.rollback()

    # ================= Application Chat (The Core RAG Method) =================

    async def application_chat(self, application_id: str, chat_request: ChatRequest, user_id: str) -> Dict[str, Any]:
        """应用聊天：先按应用设置做知识库检索，再将召回 chunk 按提示词模板传给大模型，最后返回回答与引用供前端知识来源展示"""
        try:
            # 1. 查找应用
            from apps.application.models.application import Application
            application = None
            if application_id and not application_id.startswith("debug-"):
                 try:
                    result = await self.db.execute(select(Application).where(Application.id == uuid.UUID(application_id)))
                    application = result.scalar_one_or_none()
                 except Exception:
                    pass

            # 2. 确定模型 & 知识库设置
            model_id: Optional[str] = None
            knowledge_id_list: List[str] = []
            knowledge_setting: Dict[str, Any] = {}
            app_type: Optional[str] = None

            if application:
                app_dict: Dict[str, Any] = application.__dict__ if hasattr(application, "__dict__") else dict(application)
                app_type = app_dict.get("type")

                if app_type == "WORK_FLOW":
                    print(f"🔍 [WORKFLOW] application_chat - 检测到工作流应用: application_id={application_id}")
                    # 工作流应用：完全由工作流引擎控制
                    model_id = application.model_id
                else:
                    # 非工作流应用：沿用应用级
                    model_id = application.model_id
                    raw_kl = getattr(application, "knowledge_id_list", None)
                    if isinstance(raw_kl, (list, tuple)):
                        knowledge_id_list = list(raw_kl)
                    elif raw_kl is not None:
                        knowledge_id_list = [str(raw_kl)] if raw_kl else []
                    else:
                        knowledge_id_list = []
                    knowledge_setting = application.knowledge_setting or {}

            else:
                pass

            if not model_id:
                model_id = await self._get_default_llm_model_id()
            
            # 3. 处理会话 (Session)
            session = None
            if chat_request.session_id:
                session = await self.get_session_by_id(chat_request.session_id, user_id)

            if not session:
                provider = "openai"
                model_name = "gpt-3.5-turbo"
                if model_id:
                     m_info = await self._get_model_from_registry(model_id, self.db)
                     if m_info:
                         provider = m_info.get("provider") or "openai"
                         model_name = m_info.get("model_name") or "gpt-3.5-turbo"

                session_data = ChatSessionCreate(
                    name="新对话",
                    model_provider=provider,
                    model_name=model_name,
                    knowledge_id=chat_request.knowledge_id
                )
                session = await self.create_session(session_data, user_id)
            
            real_session_id = str(session.id)

            # 5. 保存用户消息
            user_message = ChatMessageCreate(content=chat_request.message, role="user")
            await self.add_message(real_session_id, user_message, user_id)
            await self.update_session_name_if_new(real_session_id, chat_request.message)

            # 高级编排 / 文件上传处理
            history_limit_app = 10
            # 提取上传文件内容（所有应用类型通用）
            document_texts_for_ctx_app = None
            file_list_for_ctx_app = None
            print(f"📎 [FILE] chat_request.file_list = {chat_request.file_list}")
            if chat_request.file_list:
                from apps.oss.file_reader import extract_files_content
                file_list_for_ctx_app = chat_request.file_list
                extracted_app = extract_files_content(chat_request.file_list)
                print(f"📎 [FILE] extracted_app = {extracted_app}")
                doc_parts_app = [f"[{e['name']}]\n{e['content']}" for e in extracted_app if e.get("content")]
                if doc_parts_app:
                    document_texts_for_ctx_app = "\n\n---\n\n".join(doc_parts_app)
                    print(f"📎 [FILE] document_texts_for_ctx_app 长度 = {len(document_texts_for_ctx_app)}")
                else:
                    print(f"📎 [FILE] 未提取到文件内容（doc_parts_app 为空）")
            if application:
                app_dict_app = application.__dict__ if hasattr(application, "__dict__") else dict(application)
                if app_dict_app.get("type") == "WORK_FLOW":
                    work_flow_app = (app_dict_app.get("work_flow") or {}).copy()
                    wf_nodes_app = work_flow_app.get("nodes") or []
                    # dialogue_number 仅用于构建历史上下文
                    ai_node_app = next((n for n in wf_nodes_app if n.get("type") == "ai-chat-node"), None)
                    if ai_node_app:
                        node_data_app = (ai_node_app.get("properties") or {}).get("node_data") or {}
                        dn_app = node_data_app.get("dialogue_number", 5)
                        if isinstance(dn_app, (int, float)) and dn_app >= 0:
                            history_limit_app = min(50, max(2, int(dn_app) * 2))
                    history_context_app: Optional[str] = None
                    msgs_app = await self.get_messages(real_session_id, user_id, limit=history_limit_app)
                    if msgs_app:
                        parts_app = [f"{m.role}: {m.content}" for m in msgs_app[-history_limit_app:] if getattr(m, "content", None)]
                        history_context_app = "\n".join(parts_app) if parts_app else None
                    ws_id_app = getattr(application, "workspace_id", None) or "default"
                    graph_result_app = await self._run_workflow_graph(
                        work_flow_app,
                        question=chat_request.message,
                        chat_id=real_session_id,
                        history_context=history_context_app,
                        workspace_id=ws_id_app,
                        user_id=user_id,
                        file_list=file_list_for_ctx_app,
                        document_texts=document_texts_for_ctx_app,
                    )
                    workflow_debug_app = None
                    if graph_result_app is not None:
                        workflow_debug_app = {
                            "node_connection_state": getattr(graph_result_app, "node_connection_state", None),
                            "orchestration_error": getattr(graph_result_app, "orchestration_error", None),
                        }
                    # 编排异常：不退化到 AI，直接返回错误信息与节点连接状态
                    if graph_result_app is not None and getattr(graph_result_app, "orchestration_error", None):
                        err_msg = graph_result_app.orchestration_error or "编排执行异常"
                        conn_state = getattr(graph_result_app, "node_connection_state", None) or {}
                        summary = conn_state.get("summary", "")
                        reply_content_app = (
                            f"【编排异常】{err_msg}\n\n"
                            f"当前节点连接状态：{summary}\n\n"
                            "请检查工作流配置与连线后重试。F12 控制台可查看完整 workflow_debug。"
                        )
                        ai_message_finished = ChatMessageCreate(content=reply_content_app, role="assistant")
                        await self.add_message(real_session_id, ai_message_finished, user_id)
                        return {
                            "content": reply_content_app,
                            "message": reply_content_app,
                            "tokens_used": 0,
                            "model": None,
                            "application_id": application_id,
                            "chat_id": real_session_id,
                            "references": [],
                            "reference_count": 0,
                            "workflow_debug": workflow_debug_app,
                        }
                    if graph_result_app and graph_result_app.finished:
                        reply_content_f = graph_result_app.reply_content or ""
                        refs_app = getattr(graph_result_app, "references", None) or []
                        show_knowledge_app = getattr(graph_result_app, "show_knowledge", None)
                        ai_message_finished = ChatMessageCreate(
                            content=reply_content_f,
                            role="assistant",
                        )
                        await self.add_message(real_session_id, ai_message_finished, user_id)
                        result_dict: Dict[str, Any] = {
                            "content": reply_content_f,
                            "message": reply_content_f,
                            "tokens_used": 0,
                            "model": None,
                            "application_id": application_id,
                            "chat_id": real_session_id,
                            "references": refs_app,
                            "reference_count": len(refs_app),
                            "workflow_debug": workflow_debug_app,
                        }
                        if show_knowledge_app is not None:
                            result_dict["show_knowledge"] = show_knowledge_app
                        # 将 AI 最终回复记录到长期记忆缓冲区
                        if reply_content_f:
                            await self._record_answer_to_memory(work_flow_app, real_session_id, reply_content_f)
                        return result_dict
                    # 工作流执行完毕但未产生回复
                    no_output_msg = "工作流已执行完毕但未产生回复。请检查工作流配置。"
                    ai_message_finished = ChatMessageCreate(content=no_output_msg, role="assistant")
                    await self.add_message(real_session_id, ai_message_finished, user_id)
                    return {
                        "content": no_output_msg,
                        "message": no_output_msg,
                        "tokens_used": 0,
                        "model": None,
                        "application_id": application_id,
                        "chat_id": real_session_id,
                        "references": [],
                        "reference_count": 0,
                        "workflow_debug": workflow_debug_app,
                    }

            # === 非工作流应用：简单应用 RAG + LLM ===
            context_text = ""
            references: List[Dict[str, Any]] = []
            user_message_for_prompt = chat_request.message
            if knowledge_id_list:
                context_text, references = await self._do_rag_retrieval(
                    knowledge_id_list,
                    knowledge_setting,
                    user_message_for_prompt,
                )

            # 调用 AI
            msg_limit = 20
            messages = await self.get_messages(real_session_id, user_id, limit=msg_limit)
            ai_messages = []

            # [Context Injection] 优先使用应用设置中的提示词模板（与设置界面一致）
            system_prompt = "You are a helpful AI assistant."
            if context_text:
                tpl = None
                if application and getattr(application, "model_setting", None) and isinstance(application.model_setting, dict):
                    tpl = application.model_setting.get("prompt") or ""
                if tpl:
                    system_prompt = tpl.replace("{data}", context_text).replace("{question}", user_message_for_prompt)
                else:
                    system_prompt = (
                        "You are an intelligent assistant. Use the following context to answer the user's question.\n"
                        "If the answer is not in the context, say you don't know, but try to be helpful.\n\n"
                        f"Context:\n{context_text}\n\n"
                    )

            ai_messages.append({"role": "system", "content": system_prompt})

            # 将上传文件内容注入用户消息，让 LLM 能够参考文件内容
            if document_texts_for_ctx_app:
                print(f"📎 [FILE] 注入文件内容到用户消息，长度: {len(document_texts_for_ctx_app)}")
                user_message_for_prompt = (
                    f"{user_message_for_prompt}\n\n"
                    f"以下是用户上传的文件内容，请参考：\n\n{document_texts_for_ctx_app}"
                )
            else:
                print(f"📎 [FILE] document_texts_for_ctx_app 为空，不注入文件内容")

            for msg in messages[-20:]:
                if msg.role != "system":
                    ai_messages.append({"role": msg.role, "content": msg.content})

            if not ai_messages or ai_messages[-1]["content"] != user_message_for_prompt:
                ai_messages.append({"role": "user", "content": user_message_for_prompt})

            model_name_record = session.model_name
            provider_record = session.model_provider

            ai_response = await ai_model_service.chat_completion(
                messages=ai_messages,
                model_provider=provider_record,
                model_name=model_name_record,
                model_id=model_id,
                db_session=self.db,
                temperature=chat_request.temperature or 0.7,
                max_tokens=chat_request.max_tokens or 2048,
                stream=False
            )
            
            # 6. 保存 AI 消息
            ai_message = ChatMessageCreate(content=ai_response["content"], role="assistant")
            ai_msg_resp = await self.add_message(real_session_id, ai_message, user_id)
            
            await self.db.execute(
                update(ChatMessage)
                .where(ChatMessage.id == uuid.UUID(ai_msg_resp.id))
                .values(
                    tokens_used=ai_response.get("tokens_used", 0),
                    model_response=ai_response.get("model", model_name_record)
                )
            )
            await self.db.commit()

            references_to_return = references

            response_data = {
                "content": ai_response["content"],
                "message": ai_response["content"],
                "tokens_used": ai_response.get("tokens_used", 0),
                "model": ai_response.get("model", model_name_record),
                "application_id": application_id,
                "chat_id": real_session_id,
                "references": references_to_return,
                "reference_count": len(references_to_return),
            }
            return response_data
            
        except Exception as e:
            print(f"❌ [ChatService] Application chat failed: {e}")
            import traceback
            traceback.print_exc()
            raise e

    # ================= Historical Data =================

    async def get_historical_conversations(self, user_id: str, current_page: int = 1, page_size: int = 30) -> Dict[str, Any]:
        """获取用户的历史对话列表"""
        try:
            skip = (current_page - 1) * page_size

            count_result = await self.db.execute(
                select(func.count(ChatSession.id))
                .where(ChatSession.user_id == _safe_uuid(user_id))
                .where(ChatSession.is_active == True)
            )
            total = count_result.scalar() or 0

            sessions = await self.list_sessions(user_id, skip, page_size)

            record_list = []
            for s in sessions:
                record_list.append(s.model_dump(mode='json') if hasattr(s, 'model_dump') else s.dict())

            return {
                "records": record_list,
                "total": total,
                "current_page": current_page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size if page_size > 0 else 0
            }
        except Exception as e:
            print(f"❌ 获取历史对话失败: {e}")
            import traceback
            traceback.print_exc()
            raise Exception(f"获取历史对话失败: {str(e)}")

    async def delete_historical_conversation(self, chat_id: str, user_id: str) -> Dict[str, Any]:
        """删除指定的历史对话 - 软删除"""
        try:
            session = await self.get_session_by_id(chat_id, user_id)
            if not session:
                raise Exception("对话不存在或无权限删除")
            
            await self.db.execute(
                update(ChatSession)
                .where(ChatSession.id == uuid.UUID(chat_id))
                .values(is_active=False, update_time=datetime.utcnow())
            )
            
            await self.db.commit()
            
            return {
                "message": "对话已删除",
                "deleted_session_id": chat_id,
                "user_id": user_id
            }
        except Exception as e:
            await self.db.rollback()
            raise Exception(f"删除对话失败: {str(e)}")

    async def clear_historical_conversations(self, user_id: str) -> Dict[str, Any]:
        """清空用户的所有历史对话 (软删除)"""
        try:
            stmt = update(ChatSession).where(
                ChatSession.user_id == _safe_uuid(user_id)
            ).where(
                ChatSession.is_active == True
            ).values(
                is_active=False,
                update_time=datetime.utcnow()
            )
            
            result = await self.db.execute(stmt)
            await self.db.commit()
            
            return {
                "message": "所有历史对话已清空",
                "deleted_sessions": result.rowcount,
                "user_id": user_id
            }
        except Exception as e:
            await self.db.rollback()
            raise e

    async def get_or_create_config(self, user_id: str) -> ChatConfigResponse:
        """获取或创建用户聊天配置"""
        result = await self.db.execute(
            select(ChatConfig)
            .where(ChatConfig.user_id == _safe_uuid(user_id))
        )
        config = result.scalar_one_or_none()
        
        if not config:
            config = ChatConfig(
                id=uuid.uuid4(),
                user_id=_safe_uuid(user_id),
                default_model_provider="oneapi",
                default_model_name="gpt-3.5-turbo",
                max_tokens=2048,
                temperature=7,
                top_p=10
            )
            self.db.add(config)
            await self.db.commit()
            await self.db.refresh(config)
        
        return ChatConfigResponse(
            id=str(config.id),
            user_id=str(config.user_id),
            default_model_provider=config.default_model_provider,
            default_model_name=config.default_model_name,
            max_tokens=config.max_tokens,
            temperature=config.temperature / 10.0,
            top_p=config.top_p / 10.0,
            create_time=config.create_time,
            update_time=config.update_time
        )
    
    async def update_config(self, user_id: str, config_data: ChatConfigUpdate) -> ChatConfigResponse:
        """更新用户聊天配置"""
        config = await self.get_or_create_config(user_id)
        
        update_data = config_data.dict(exclude_unset=True)
        if update_data:
            if "temperature" in update_data:
                update_data["temperature"] = int(update_data["temperature"] * 10)
            if "top_p" in update_data:
                update_data["top_p"] = int(update_data["top_p"] * 10)
            
            await self.db.execute(
                update(ChatConfig)
                .where(ChatConfig.user_id == _safe_uuid(user_id))
                .values(**update_data, update_time=datetime.utcnow())
            )
            await self.db.commit()
        
        return await self.get_or_create_config(user_id)

    async def get_historical_conversation_records(self, chat_id: str, user_id: str, current_page: int = 1, page_size: int = 30) -> Dict[str, Any]:
        """[Fixed] 获取指定对话的记录（聚合User+Assistant）"""
        print(f"\n======== [DEBUG START] 获取会话记录 chat_id: {chat_id} ========")
        try:
            session = await self.get_session_by_id(chat_id, user_id)
            if not session:
                print(f"!! [DEBUG ERROR] 会话不存在或无权限: {chat_id}")
                raise Exception("对话不存在或无权限访问")
            
            # 1. 获取该会话所有消息
            all_messages_result = await self.db.execute(
                select(ChatMessage)
                .where(ChatMessage.session_id == uuid.UUID(chat_id))
                .order_by(ChatMessage.create_time.asc())
            )
            all_messages = all_messages_result.scalars().all()
            
            print(f">> [DEBUG] 数据库查到原始消息数: {len(all_messages)}")

            # 2. 聚合逻辑
            records = []
            current_record = None

            for msg in all_messages:
                if msg.role == "user":
                    if current_record:
                        records.append(current_record)
                    
                    current_record = {
                        "id": str(msg.id),
                        "chat_id": str(msg.session_id),
                        "content": msg.content,
                        "problem_text": msg.content,
                        "model_response": "",
                        "answer_text": "",
                        "create_time": msg.create_time,
                        "tokens_used": 0
                    }
                
                elif msg.role == "assistant":
                    meta = msg.message_metadata or {}
                    if current_record:
                        current_record["model_response"] = msg.content
                        current_record["answer_text"] = msg.content
                        current_record["tokens_used"] += msg.tokens_used

                        # 透传引用/知识来源字段，供前端历史记录知识来源展示
                        if isinstance(meta, dict):
                            refs = meta.get("references") or meta.get("paragraph_list")
                            if refs:
                                current_record["references"] = refs
                                current_record["paragraph_list"] = refs
                                current_record["reference_count"] = meta.get("reference_count", len(refs))

                        records.append(current_record)
                        current_record = None 
                    else:
                        record = {
                            "id": str(msg.id),
                            "chat_id": str(msg.session_id),
                            "content": "",
                            "problem_text": "",
                            "model_response": msg.content,
                            "answer_text": msg.content,
                            "create_time": msg.create_time,
                            "tokens_used": msg.tokens_used
                        }
                        if isinstance(meta, dict):
                            refs = meta.get("references") or meta.get("paragraph_list")
                            if refs:
                                record["references"] = refs
                                record["paragraph_list"] = refs
                                record["reference_count"] = meta.get("reference_count", len(refs))
                        records.append(record)

            if current_record:
                records.append(current_record)

            print(f">> [DEBUG] 聚合后记录数: {len(records)}")
            
            total = len(records)
            start = (current_page - 1) * page_size
            end = start + page_size
            paged_records = records[start:end]

            print("======== [DEBUG END] ========\n")
            
            return {
                "records": paged_records,
                "total": total,
                "current_page": current_page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size if page_size > 0 else 0
            }
        except Exception as e:
            print(f"!! [DEBUG EXCEPTION] Error: {str(e)}")
            raise Exception(f"获取对话记录失败: {str(e)}")
    
    
    async def _get_model_from_registry(self, model_id: str, db_session) -> Optional[Dict[str, Any]]:
        try:
            from apps.models_provider.services.model_service import ModelService
            model_service = ModelService(db_session)
            model_info = await model_service.get_model_by_id(model_id)
            return model_info
        except Exception as e:
            return None
    
    async def vote_chat_record(self, chat_id: str, chat_record_id: str, vote_data: dict, user_id: str) -> Dict[str, Any]:
        return {
            "message": "投票成功",
            "chat_id": chat_id,
            "chat_record_id": chat_record_id,
            "vote_data": vote_data,
            "user_id": user_id
        }
    
    async def get_conversation_details(self, chat_id: str, chat_record_id: str, user_id: str) -> Dict[str, Any]:
        try:
            session = await self.get_session_by_id(chat_id, user_id)
            if not session:
                raise Exception("对话不存在或无权限访问")
            
            result = await self.db.execute(
                select(ChatMessage)
                .where(ChatMessage.id == uuid.UUID(chat_record_id))
                .where(ChatMessage.session_id == uuid.UUID(chat_id))
            )
            message = result.scalar_one_or_none()
            
            if not message:
                raise Exception("消息记录不存在")
            
            return {
                "session": {
                    "id": str(session.id),
                    "name": session.name,
                    "create_time": session.create_time
                },
                "message": {
                    "id": str(message.id),
                    "role": message.role,
                    "content": message.content,
                    "tokens_used": message.tokens_used,
                    "create_time": message.create_time
                }
            }
        except Exception as e:
            raise Exception(f"获取对话详情失败: {str(e)}")