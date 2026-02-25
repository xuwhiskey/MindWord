"""
日志中间件
"""
import time
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """日志中间件"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # 记录请求信息
        logger.info(
            f"Request: {request.method} {request.url.path} "
            f"Client: {request.client.host if request.client else 'unknown'}"
        )
        
        try:
            response = await call_next(request)
            
            # 记录响应信息
            process_time = time.time() - start_time
            logger.info(
                f"Response: {response.status_code} "
                f"Process Time: {process_time:.3f}s"
            )
            
            return response
            
        except Exception as e:
            # 记录错误信息
            process_time = time.time() - start_time
            logger.error(
                f"Error: {str(e)} "
                f"Process Time: {process_time:.3f}s"
            )
            raise 