"""
OSS存储路由
"""
import os
import uuid
from pathlib import Path
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query, Form
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response

router = APIRouter(prefix="/oss", tags=["文件存储"])

# 上传目录：存放在 oss 模块下的 uploads，按 file_id 存文件，同名的 .content_type 存 MIME
_UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
_ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/svg+xml", "image/webp"}
# 聊天附件允许的文件类型
_ALLOWED_CHAT_EXTENSIONS = {
    ".txt", ".md", ".csv", ".html", ".json", ".log",
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".ppt",
    ".mp3", ".wav", ".ogg", ".aac", ".m4a",
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp",
}
_CHAT_FILE_MAX_SIZE = 10 * 1024 * 1024  # 10MB


def _ensure_upload_dir():
    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _get_file_path(file_id: str) -> Path:
    return _UPLOAD_DIR / file_id


def _get_content_type_path(file_id: str) -> Path:
    return _UPLOAD_DIR / f"{file_id}.content_type"


@router.post("/file")
async def upload_file(
    file: UploadFile = File(...),
    source_id: str = Form(""),
    source_type: str = Form(""),
    current_user: User = Depends(get_current_active_user),
):
    """单文件上传（FormData: file, source_id, source_type），返回可访问的 URL 路径"""
    _ensure_upload_dir()
    content_type = file.content_type or "application/octet-stream"
    if content_type not in _ALLOWED_IMAGE_TYPES and not content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持图片格式：JPG、PNG、SVG、WebP",
        )
    size = 0
    chunk_size = 1024 * 1024
    file_id = str(uuid.uuid4())
    path = _get_file_path(file_id)
    ct_path = _get_content_type_path(file_id)
    try:
        with open(path, "wb") as f:
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                size += len(chunk)
                if size > 2 * 1024 * 1024:
                    if path.exists():
                        path.unlink(missing_ok=True)
                    if ct_path.exists():
                        ct_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="图片大小不能超过 2MB",
                    )
                f.write(chunk)
        ct_path.write_text(content_type, encoding="utf-8")
    except HTTPException:
        raise
    except Exception as e:
        if path.exists():
            path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"上传失败: {str(e)}",
        )
    url = f"/oss/file/{file_id}"
    return success_response(data=url)


@router.post("/chat-file")
async def upload_chat_file(
    file: UploadFile = File(...),
    source_id: str = Form(""),
    source_type: str = Form(""),
    current_user: User = Depends(get_current_active_user),
):
    """聊天附件上传（支持文档、图片、音频等），返回可访问的 URL 路径"""
    _ensure_upload_dir()
    # 检查文件扩展名
    original_name = file.filename or "unknown"
    ext = Path(original_name).suffix.lower()
    if ext and ext not in _ALLOWED_CHAT_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件格式: {ext}",
        )
    content_type = file.content_type or "application/octet-stream"
    size = 0
    chunk_size = 1024 * 1024
    file_id = str(uuid.uuid4())
    # 保留原始扩展名，方便后续读取
    stored_name = f"{file_id}{ext}" if ext else file_id
    path = _UPLOAD_DIR / stored_name
    ct_path = _get_content_type_path(file_id)
    # 同时存储原始文件名映射
    meta_path = _UPLOAD_DIR / f"{file_id}.meta"
    try:
        with open(path, "wb") as f:
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                size += len(chunk)
                if size > _CHAT_FILE_MAX_SIZE:
                    if path.exists():
                        path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"文件大小不能超过 {_CHAT_FILE_MAX_SIZE // (1024*1024)}MB",
                    )
                f.write(chunk)
        ct_path.write_text(content_type, encoding="utf-8")
        meta_path.write_text(f"{original_name}\n{stored_name}", encoding="utf-8")
    except HTTPException:
        raise
    except Exception as e:
        if path.exists():
            path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"上传失败: {str(e)}",
        )
    url = f"/oss/file/{stored_name}"
    return success_response(data=url)


@router.get("/file/{file_id}")
async def get_file(
    file_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取文件：若本地存在则返回文件内容，否则返回 JSON 详情（兼容）"""
    path = _get_file_path(file_id)
    ct_path = _get_content_type_path(file_id)
    if path.is_file():
        media_type = "application/octet-stream"
        if ct_path.is_file():
            media_type = ct_path.read_text(encoding="utf-8").strip() or media_type
        # 尝试读取原始文件名（由 upload_chat_file 或 document_generate 写入）
        base_file_id = file_id.rsplit(".", 1)[0] if "." in file_id else file_id
        meta_path = _UPLOAD_DIR / f"{base_file_id}.meta"
        original_name = file_id
        if meta_path.is_file():
            meta_lines = meta_path.read_text(encoding="utf-8").strip().splitlines()
            if meta_lines:
                original_name = meta_lines[0]
        return FileResponse(path, media_type=media_type, filename=original_name)
    try:
        return success_response(data={
            "id": file_id,
            "filename": "example.pdf",
            "size": 1024000,
            "type": "pdf",
            "url": f"/oss/file/{file_id}",
            "upload_time": "2024-01-01T00:00:00Z",
            "uploader": current_user.username,
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/file/{file_id}/download")
async def download_file(
    file_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """下载文件（需认证）"""
    path = _get_file_path(file_id)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    ct_path = _get_content_type_path(file_id)
    media_type = "application/octet-stream"
    if ct_path.is_file():
        media_type = ct_path.read_text(encoding="utf-8").strip() or media_type
    base_file_id = file_id.rsplit(".", 1)[0] if "." in file_id else file_id
    meta_path = _UPLOAD_DIR / f"{base_file_id}.meta"
    original_name = file_id
    if meta_path.is_file():
        meta_lines = meta_path.read_text(encoding="utf-8").strip().splitlines()
        if meta_lines:
            original_name = meta_lines[0]
    return FileResponse(path, media_type=media_type, filename=original_name)


@router.delete("/file/{file_id}")
async def delete_file(
    file_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """删除文件"""
    try:
        # 这里应该实现文件删除逻辑
        return success_response(data={"message": f"File {file_id} deleted successfully"})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/file/batch_upload")
async def batch_upload_files(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """批量上传文件"""
    try:
        # 这里应该实现批量文件上传逻辑
        uploaded_files = []
        for file in files:
            uploaded_files.append({
                "file_id": f"file_{len(uploaded_files)}",
                "filename": file.filename,
                "size": file.size,
                "url": f"/oss/file/file_{len(uploaded_files)}"
            })
        
        return success_response(data={
            "uploaded_files": uploaded_files,
            "total": len(uploaded_files)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/file/batch_delete")
async def batch_delete_files(
    file_ids: List[str],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """批量删除文件"""
    try:
        # 这里应该实现批量文件删除逻辑
        return success_response(data={
            "deleted_files": file_ids,
            "total": len(file_ids)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/file/search")
async def search_files(
    keyword: str = Query(..., description="搜索关键词"),
    file_type: Optional[str] = Query(None, description="文件类型"),
    current_page: int = Query(1, description="当前页"),
    page_size: int = Query(30, description="每页数量"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """搜索文件"""
    try:
        # 这里应该实现文件搜索逻辑
        return success_response(data={
            "files": [
                {
                    "id": "file_123456",
                    "filename": "example.pdf",
                    "size": 1024000,
                    "type": "pdf",
                    "url": "/oss/file/file_123456",
                    "upload_time": "2024-01-01T00:00:00Z",
                    "uploader": current_user.username,
                    "relevance_score": 0.95
                }
            ],
            "total": 1,
            "current": current_page,
            "size": page_size,
            "keyword": keyword
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# 保留原有的基础接口
@router.post("/upload")
async def upload_file_legacy(
    file: UploadFile = File(...),
    source_id: str = Form(""),
    source_type: str = Form(""),
    current_user: User = Depends(get_current_active_user),
):
    """上传文件（兼容接口）"""
    return await upload_file(file, source_id, source_type, current_user)


@router.get("/files")
async def get_file_list_legacy(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取文件列表（兼容接口）"""
    return await search_files("", None, 1, 30, current_user, db)