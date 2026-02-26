"""
聊天路由 - 修复版
"""
import os
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

# 引入 AsyncSessionLocal 用于手动创建会话
from apps.common.database.database import get_async_db, AsyncSessionLocal
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response
from apps.chat.models.chat import (
    ChatSessionCreate, ChatSessionUpdate, ChatSessionResponse,
    ChatMessageResponse, ChatRequest, ChatResponse,
    ChatConfigUpdate, ChatConfigResponse
)
from apps.chat.services.chat_service import ChatService
from apps.chat.services.ai_model_service import ai_model_service
from apps.knowledge.services.global_redis import redis_queue_manager, ensure_redis_connection

router = APIRouter(prefix="/chat", tags=["聊天"])

# 匿名用户占位 UUID —— 当 JWT 中没有有效 user_id 时的回退值
_PLACEHOLDER_UID = "00000000-0000-0000-0000-000000000001"


async def get_chat_user(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> User:
    """
    聊天路由专用认证依赖。
    如果 JWT 里的 user_id 是占位 UUID（旧 token / 解析失败），
    则通过 access_token 反查应用创建者的真实 user_id。
    """
    if current_user.id != _PLACEHOLDER_UID:
        return current_user

    access_token = current_user.access_token or ""
    print(f"🔍 get_chat_user: id={current_user.id}, access_token={access_token!r}")
    if access_token.startswith("demo-token-"):
        application_id = access_token[len("demo-token-"):].strip()
        if application_id:
            try:
                from apps.application.services.application_service import ApplicationService
                app_service = ApplicationService(db)
                application = await app_service.get_application_by_id(application_id)
                if application:
                    app_user_id = (
                        str(application.get("user_id", ""))
                        if isinstance(application, dict)
                        else str(getattr(application, "user_id", ""))
                    )
                    if app_user_id and app_user_id != "None":
                        print(f"🔄 匿名用户 user_id 已解析: {_PLACEHOLDER_UID} -> {app_user_id}")
                        return User(
                            id=app_user_id,
                            username=current_user.username,
                            role=current_user.role,
                            is_active=current_user.is_active,
                            access_token=current_user.access_token,
                        )
            except Exception as e:
                print(f"⚠️ 解析匿名用户 user_id 失败: {e}")

    return current_user


# 聊天功能使用的Redis连接确保函数
async def ensure_chat_redis_connection():
    """确保聊天功能的Redis连接"""
    await ensure_redis_connection()

@router.post("/")
async def chat(
    chat_request: ChatRequest,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """聊天接口（非流式）"""
    try:
        chat_service = ChatService(db)
        # 调用 Service 获取结果
        response = await chat_service.chat(chat_request, str(current_user.id))
        
        # 使用 success_response 包裹结果，解决前端格式报错
        return success_response(data=response) 
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.post("/stream")
async def stream_chat(
    chat_request: ChatRequest,
    current_user: User = Depends(get_chat_user)
    # 注意：这里去掉了 db 依赖，改为在内部手动创建
):
    """流式聊天接口。若请求带 application_id，则绑定应用知识库做 RAG 召回并流式返回。"""
    async def generate():
        async with AsyncSessionLocal() as db:
            chat_service = ChatService(db)
            try:
                application_id = getattr(chat_request, "application_id", None)
                if application_id:
                    async for chunk in chat_service.stream_application_chat(chat_request, str(current_user.id)):
                        yield chunk
                else:
                    async for chunk in chat_service.stream_chat(chat_request, str(current_user.id)):
                        yield chunk
            except Exception as e:
                yield f"\n\n[Error]: {str(e)}"

    try:
        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/embed")
async def chat_embed(
    request: Request,
    db: AsyncSession = Depends(get_async_db)
):
    """聊天嵌入接口"""
    try:
        return success_response(data={"message": "Chat embed endpoint"})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.post("/chat_message/{chat_id}")
async def debug_chat_message(
    chat_id: str,
    chat_data: dict,
    db: AsyncSession = Depends(get_async_db)
):
    """调试聊天消息接口（兼容旧版/无需认证）"""
    try:
        if not chat_id:
            raise HTTPException(status_code=400, detail="chat_id不能为空")

        user_message = chat_data.get("message", "")
        if not user_message:
            raise HTTPException(status_code=400, detail="用户消息不能为空")

        # 简单回显，实际逻辑建议统一走 Service
        response_data = {
            "message": f"Echo: {user_message}",
            "chat_id": chat_id,
            "timestamp": datetime.utcnow().isoformat(),
            "status": "success",
            "model": "echo-debug",
            "tokens_used": 0,
            "execution_details": {
                "info": "This is a simple echo response for debugging"
            }
        }
        return success_response(data=response_data)

    except HTTPException:
        raise
    except Exception as e:
        return success_response(data={
            "status": "error",
            "message": f"Error: {str(e)}",
            "chat_id": chat_id
        })

@router.post("/auth/anonymous")
async def anonymous_auth(
    request: Request,
    db: AsyncSession = Depends(get_async_db)
):
    """匿名认证接口"""
    try:
        return success_response(data={"message": "Anonymous auth endpoint"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def _get_application_id_from_access_token(access_token: str) -> Optional[str]:
    """从 access_token 解析 application_id"""
    if not access_token or not access_token.startswith("demo-token-"):
        return None
    return access_token[len("demo-token-"):].strip() or None

@router.get("/profile")
async def auth_profile(
    request: Request,
    db: AsyncSession = Depends(get_async_db)
):
    """聊天端 profile"""
    try:
        access_token = request.headers.get("X-Access-Token") or request.query_params.get("access_token")
        if access_token:
            application_id = _get_application_id_from_access_token(access_token)
            if application_id:
                from apps.application.services.application_service import ApplicationService
                application_service = ApplicationService(db)
                application = await application_service.get_application_by_id(application_id)
                if application:
                    return success_response(data=application)
            raise HTTPException(status_code=404, detail="应用不存在或 token 无效")
        
        from apps.common.auth.jwt_auth import get_current_user_optional
        current_user = await get_current_user_optional(request)
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="未认证",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return success_response(data={
            "id": str(current_user.id),
            "username": current_user.username,
            "email": getattr(current_user, "email", None),
            "nick_name": getattr(current_user, "nick_name", None) or current_user.username,
            "source": getattr(current_user, "source", "LOCAL"),
        })
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/application/profile")
async def application_profile(
    application_id: str,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """应用配置信息"""
    try:
        return success_response(data={"application_id": application_id})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/chat_message/{chat_id}")
async def get_chat_message(
    chat_id: str,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取聊天消息"""
    try:
        chat_service = ChatService(db)
        message = await chat_service.get_messages(chat_id, str(current_user.id), limit=1) 
        return success_response(data=message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/open")
async def open_chat(
    request: Request,
    db: AsyncSession = Depends(get_async_db)
):
    try:
        return success_response(data={"message": "Open chat endpoint"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/captcha")
async def get_captcha(
    db: AsyncSession = Depends(get_async_db)
):
    try:
        return success_response(data={"message": "Captcha endpoint"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{application_id}/chat/completions")
async def application_chat_completions(
    application_id: str,
    chat_request: ChatRequest,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """应用聊天完成接口"""
    try:
        chat_service = ChatService(db)
        response = await chat_service.application_chat(application_id, chat_request, str(current_user.id))
        return success_response(data=response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/vote/chat/{chat_id}/chat_record/{chat_record_id}")
async def vote_chat_record(
    chat_id: str,
    chat_record_id: str,
    vote_data: dict,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """投票聊天记录"""
    try:
        chat_service = ChatService(db)
        result = await chat_service.vote_chat_record(chat_id, chat_record_id, vote_data, str(current_user.id))
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 历史记录管理接口 ====================

@router.get("/historical_conversation")
async def get_historical_conversation(
    current_page: int = 1,
    page_size: int = 30,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取历史对话列表"""
    try:
        chat_service = ChatService(db)
        result = await chat_service.get_historical_conversations(
            user_id=str(current_user.id), 
            current_page=current_page, 
            page_size=page_size
        )
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/historical_conversation/clear")
async def clear_historical_conversation(
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """清空历史对话"""
    try:
        chat_service = ChatService(db)
        result = await chat_service.clear_historical_conversations(
            user_id=str(current_user.id)
        )
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/historical_conversation/{chat_id}")
async def delete_historical_conversation(
    chat_id: str,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """删除历史对话"""
    try:
        chat_service = ChatService(db)
        result = await chat_service.delete_historical_conversation(
            chat_id=chat_id, 
            user_id=str(current_user.id)
        )
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/historical_conversation_record/{chat_id}")
async def get_historical_conversation_record(
    chat_id: str,
    current_page: int = 1,
    page_size: int = 30,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取某个会话内的详细消息记录"""
    try:
        chat_service = ChatService(db)
        result = await chat_service.get_historical_conversation_records(
            chat_id=chat_id,
            user_id=str(current_user.id),
            current_page=current_page,
            page_size=page_size
        )
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 会话管理接口 (统一使用 success_response) ====================

@router.get("/sessions")
async def get_chat_sessions(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取聊天会话列表"""
    try:
        chat_service = ChatService(db)
        sessions = await chat_service.list_sessions(str(current_user.id), skip, limit)
        return success_response(data=sessions)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/sessions")
async def create_chat_session(
    session_data: ChatSessionCreate,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """创建聊天会话"""
    try:
        print(f"📌 创建会话 - current_user.id={current_user.id}, username={current_user.username}")
        chat_service = ChatService(db)
        session = await chat_service.create_session(session_data, str(current_user.id))
        return success_response(data=session)
    except Exception as e:
        print(f"❌ 创建聊天会话失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/sessions/{session_id}")
async def get_chat_session(
    session_id: str,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取聊天会话详情"""
    try:
        chat_service = ChatService(db)
        session = await chat_service.get_session_by_id(session_id, str(current_user.id))
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # 手动构建响应对象
        response_data = ChatSessionResponse(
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
        return success_response(data=response_data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/sessions/{session_id}")
async def update_chat_session(
    session_id: str,
    session_data: ChatSessionUpdate,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """更新聊天会话"""
    try:
        chat_service = ChatService(db)
        session = await chat_service.update_session(session_id, session_data, str(current_user.id))
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return success_response(data=session)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/sessions/{session_id}")
async def delete_chat_session(
    session_id: str,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """删除聊天会话"""
    try:
        chat_service = ChatService(db)
        success = await chat_service.delete_session(session_id, str(current_user.id))
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions/{session_id}/messages")
async def get_chat_messages(
    session_id: str,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取聊天消息列表"""
    try:
        chat_service = ChatService(db)
        messages = await chat_service.get_messages(session_id, str(current_user.id), skip, limit)
        return success_response(data=messages)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/config")
async def get_chat_config(
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取聊天配置"""
    try:
        chat_service = ChatService(db)
        config = await chat_service.get_or_create_config(str(current_user.id))
        return success_response(data=config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/config")
async def update_chat_config(
    config_data: ChatConfigUpdate,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """更新聊天配置"""
    try:
        chat_service = ChatService(db)
        config = await chat_service.update_config(str(current_user.id), config_data)
        return success_response(data=config)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/models")
async def get_available_models(
    provider: str = "openai",
    current_user: User = Depends(get_chat_user)
):
    """获取可用的模型列表"""
    try:
        models = await ai_model_service.get_available_models(provider)
        return success_response(data=models)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 调试聊天API (关键修复) ====================
# apps/chat/routes.py
@router.post("/application/chat/debug/{chat_id}")
async def debug_chat(
    chat_id: str,
    chat_data: dict,
    request: Request,
    current_user: User = Depends(get_chat_user),
    db: AsyncSession = Depends(get_async_db)
):
    """[DEBUG版] 调试聊天接口 - 修复多轮对话分裂"""
    print(f"\n⚡️ [ROUTE DEBUG] 进入 debug_chat 接口")
    print(f"   -> URL chat_id (AppID/DebugID): {chat_id}")
    
    # 打印请求体中的 session_id，这是前端传过来的上一轮的 ID
    body_session_id = chat_data.get("session_id")
    print(f"   -> Body session_id (Previous UUID): {body_session_id}")
    
    try:
        # 1. 解析 Application ID：优先 body 的 application_id；否则 URL 为 appId 时用 chat_id；URL 为 debug-xxx 时从字符串解析 appId
        real_app_id = chat_data.get("application_id")
        if not real_app_id:
            if chat_id.startswith("debug-"):
                parts = chat_id.split("-", 2)
                if len(parts) >= 2 and len(parts[1]) == 36:
                    real_app_id = parts[1]
                    print(f"   -> 从 debug URL 解析出 application_id: {real_app_id}")
            elif chat_id != "new" and len(chat_id) >= 32:
                real_app_id = chat_id
                print(f"   -> 使用 URL chat_id 作为 application_id: {real_app_id}")
        
        print(f"   -> Target App ID: {real_app_id}")
        print(f"   -> file_list from body: {chat_data.get('file_list')}")

        # 2. 决定传给 Service 的 session_id（仅用 Body 中的真实会话 UUID，不用 URL 的 app id）
        session_id_to_service = None
        if body_session_id and len(body_session_id) >= 32 and body_session_id != "new" and not body_session_id.startswith("debug-"):
            session_id_to_service = body_session_id
            print(f"   -> ✅ [Hit] 使用 Body 中的 Session ID: {session_id_to_service}")
        else:
            print(f"   -> 🆕 未发现有效 Session ID，将创建新会话")

        # 3. 构造请求
        chat_req = ChatRequest(
            message=chat_data.get("message"),
            session_id=session_id_to_service, # 传入解析后的 ID
            stream=False,
            # 确保透传其他参数
            model_provider=chat_data.get("model_provider"),
            model_name=chat_data.get("model_name"),
            knowledge_id=chat_data.get("knowledge_id"),
            file_list=chat_data.get("file_list"),
        )
        
        # 4. 调用 Service
        chat_service = ChatService(db)
        # 注意：这里传入 real_app_id
        response = await chat_service.application_chat(real_app_id, chat_req, str(current_user.id))
        
        # 5. 检查返回结果
        returned_chat_id = response.get("chat_id")
        print(f"⚡️ [ROUTE DEBUG] Service 返回结果:")
        print(f"   -> 最终返回 chat_id: {returned_chat_id}")
        
        # 再次确认：如果输入了 session_id 但返回的不一样，说明 Service 创建了新的（可能是旧ID无效）
        if session_id_to_service and returned_chat_id != session_id_to_service:
             print(f"   -> ⚠️ 注意：输入的 Session ID 无效或未找到，Service 创建了新会话")

        return success_response(data=response)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"❌ [ROUTE DEBUG] 出错: {e}")
        return success_response(data={
            "message": f"Error: {str(e)}",
            "status": "error",
            "chat_id": chat_id 
        })