"""
聊天端用户认证路由（/chat/api/user/*）
供前端聊天页匿名/密码登录，与 request/chat 的 baseURL /chat/api 对应。
"""
from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from apps.common.database.database import get_async_db
from apps.common.result.response import success_response
from apps.common.auth.jwt_auth import create_access_token

router = APIRouter(prefix="/user", tags=["聊天用户"])


class ChatLoginRequest(BaseModel):
    """聊天端登录请求：匿名时 username=anonymous, password=access_token；密码登录时 username=access_token, password=用户密码"""
    username: str = ""
    password: str = ""


def _get_application_id_from_access_token(access_token: str) -> Optional[str]:
    """从 access_token 解析 application_id。格式：demo-token-{application_id}"""
    if not access_token or not access_token.startswith("demo-token-"):
        return None
    return access_token[len("demo-token-"):].strip() or None


@router.post("/login")
async def chat_user_login(
    body: ChatLoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_async_db),
):
    """
    聊天端登录。前端调用 POST /chat/api/user/login。
    - 匿名：username='anonymous', password=应用 access_token（demo-token-{application_id}）
    - 密码：username=access_token, password=用户密码（若后续接入对话用户体系可在此校验）
    返回 JWT，前端作为 Bearer 写入请求头。
    """
    try:
        if body.username == "anonymous":
            access_token = (body.password or "").strip()
            application_id = _get_application_id_from_access_token(access_token)
            if not application_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="无效的 access_token（应为 demo-token-{application_id}）",
                )
            from apps.application.services.application_service import ApplicationService
            application_service = ApplicationService(db)
            application = await application_service.get_application_by_id(application_id)
            if not application:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="应用不存在",
                )
            # 签发 JWT，供后续请求携带
            # user_id 使用应用创建者的 user_id，确保是有效 UUID
            app_user_id = str(application.get("user_id", "")) if isinstance(application, dict) else str(getattr(application, "user_id", ""))
            token_data = {"sub": "anonymous", "user_id": app_user_id, "access_token": access_token}
            token = create_access_token(token_data, expires_delta=timedelta(days=7))
            return success_response(data={"token": token})
        # 密码登录：可在此接入对话用户校验（username 可为 access_token 或真实用户名）
        # 当前与匿名一致：将 password 视为 access_token 做校验并签发 JWT
        access_token = (body.password or body.username or "").strip()
        if access_token.startswith("demo-token-"):
            application_id = _get_application_id_from_access_token(access_token)
            if application_id:
                from apps.application.services.application_service import ApplicationService
                application_service = ApplicationService(db)
                application = await application_service.get_application_by_id(application_id)
                if application:
                    app_user_id = str(application.get("user_id", "")) if isinstance(application, dict) else str(getattr(application, "user_id", ""))
                    token_data = {"sub": body.username or "user", "user_id": app_user_id, "access_token": access_token}
                    token = create_access_token(token_data, expires_delta=timedelta(days=7))
                    return success_response(data={"token": token})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
