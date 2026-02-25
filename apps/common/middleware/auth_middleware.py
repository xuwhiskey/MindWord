from typing import Optional
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response, JSONResponse  # 引入 JSONResponse

from apps.common.auth.jwt_auth import verify_token
import logging

# 建议添加日志记录以便排查
logger = logging.getLogger(__name__)

class AuthMiddleware(BaseHTTPMiddleware):
    """认证中间件"""
    
    async def dispatch(self, request: Request, call_next) -> Response:
        try:
            # 1. 跳过不需要认证的路径
            if self._should_skip_auth(request.url.path):
                request.state.skip_auth = True
                return await call_next(request)
            
            # 2. 获取认证头
            auth_header = request.headers.get("Authorization")
            if not auth_header:
                # 修改点：直接返回 JSONResponse
                return JSONResponse(
                    status_code=401, 
                    content={"detail": "Authorization header missing"}
                )
            
            # 3. 验证 Token 格式
            if not auth_header.startswith("Bearer "):
                # 修改点：直接返回 JSONResponse
                return JSONResponse(
                    status_code=401, 
                    content={"detail": "Invalid authorization header"}
                )
            
            token = auth_header[7:]  # 去掉 "Bearer " 前缀
            
            # 4. 验证 Token 有效性
            # 注意：verify_token 内部如果抛出异常未捕获，也会导致 500，这里最好确保 verify_token 只返回结果或能在下面捕获异常
            token_data = verify_token(token)
            
            if not token_data:
                # 修改点：直接返回 JSONResponse
                return JSONResponse(
                    status_code=401, 
                    content={"detail": "Invalid token or token expired"}
                )
            
            # 5. 将用户信息添加到请求状态中
            request.state.user = token_data
            
            return await call_next(request)

        except Exception as e:
            # 捕获所有未预料的异常，防止服务崩溃，并打印日志
            logger.error(f"Auth Middleware Error: {str(e)}")
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal Authentication Error"}
            )
    
    def _should_skip_auth(self, path: str) -> bool:
        # ... (你的原有代码)
        if path.startswith("/docs") or path.startswith("/redoc") or path == "/openapi.json" or path.startswith("/health"):
            return True
        if path.startswith("/api/user/login") or path.startswith("/api/user/captcha") or path.startswith("/api/user/register"):
            return True
        if path.startswith("/api/user/send-email") or path.startswith("/api/user/check-code") or path.startswith("/api/user/reset-password"):
            return True
        if path.startswith("/admin/api/user/login") or path.startswith("/admin/api/user/captcha") or path.startswith("/admin/api/user/register"):
            return True
        if path.startswith("/admin/api/user/send-email") or path.startswith("/admin/api/user/check-code") or path.startswith("/admin/api/user/reset-password"):
            return True
        if path.startswith("/chat/api/user/login") or path.startswith("/chat/api/user/captcha"):
            return True
        if path.startswith("/admin/api/chat/") and (path.endswith("/auth/anonymous") or path.endswith("/embed") or path.endswith("/captcha")):
            return True
        if path.startswith("/admin/api/application/enterprise/auth") or path.startswith("/api/sse/"):
            return True
        if path == "/":
            return True
        if path == "/admin" or path == "/chat":
            return True
        # 修复逻辑：排除非API的静态资源路径
        if path.startswith("/admin/") and not path.startswith("/admin/api/"):
            return True
        if path.startswith("/chat/") and not path.startswith("/chat/api/"):
            return True
        return False