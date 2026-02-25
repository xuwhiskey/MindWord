"""
统一响应格式
"""
from typing import Any, Optional, Dict, List
from pydantic import BaseModel
from fastapi.responses import JSONResponse


class ResponseModel(BaseModel):
    """统一响应模型"""
    code: int = 200
    message: str = "Success"
    data: Optional[Any] = None


class PageModel(BaseModel):
    """分页模型"""
    total: int
    records: List[Any]
    current: int
    size: int


def success_response(data: Any = None, message: str = "Success", **kwargs) -> ResponseModel:
    """成功响应"""
    return ResponseModel(
        code=200,
        message=message,
        data=data,
        **kwargs
    )


def error_response(message: str = "Error", code: int = 500, **kwargs) -> ResponseModel:
    """错误响应"""
    return ResponseModel(
        code=code,
        message=message,
        **kwargs
    )


def page_response(
    records: List[Any],
    total: int,
    current_page: int,
    page_size: int,
    **kwargs
) -> ResponseModel:
    """分页响应"""
    page_data = PageModel(
        total=total,
        records=records,
        current=current_page,
        size=page_size
    )
    return success_response(data=page_data, **kwargs)


class APIResponse(JSONResponse):
    """API响应类"""
    
    def __init__(
        self,
        content: Any = None,
        status_code: int = 200,
        headers: Optional[Dict[str, str]] = None,
        media_type: Optional[str] = None,
        background: Optional[Any] = None,
    ):
        if isinstance(content, ResponseModel):
            super().__init__(
                content=content.dict(),
                status_code=status_code,
                headers=headers,
                media_type=media_type,
                background=background,
            )
        else:
            super().__init__(
                content=content,
                status_code=status_code,
                headers=headers,
                media_type=media_type,
                background=background,
            ) 