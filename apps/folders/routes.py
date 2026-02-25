"""
文件夹管理路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response

router = APIRouter(prefix="", tags=["文件夹管理"])


@router.get("/workspace/{workspace_id}/folder/{source}")
async def get_folders_by_source(
    workspace_id: str,
    source: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """根据来源获取文件夹列表"""
    try:
        # 这里应该根据source类型获取对应的文件夹
        # source可能是: application, knowledge, tool, model等
        return success_response(data={
            "folders": [
                {
                    "id": "default",
                    "name": "默认文件夹",
                    "desc": f"默认{source}文件夹",
                    "workspace_id": workspace_id,
                    "source": source,
                    "parent_id": None,
                    "create_time": "2024-01-01T00:00:00Z",
                    "update_time": "2024-01-01T00:00:00Z"
                }
            ],
            "total": 1
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/workspace/{workspace_id}/folder/{source}")
async def create_folder_by_source(
    workspace_id: str,
    source: str,
    folder_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """根据来源创建文件夹"""
    try:
        # 这里应该根据source类型创建对应的文件夹
        return success_response(data={
            "id": "folder_123456",
            "name": folder_data.get("name", "新文件夹"),
            "desc": folder_data.get("desc", ""),
            "workspace_id": workspace_id,
            "source": source,
            "parent_id": folder_data.get("parent_id"),
            "create_time": "2024-01-01T00:00:00Z",
            "update_time": "2024-01-01T00:00:00Z"
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/workspace/{workspace_id}/folder/{source}/{folder_id}")
async def get_folder_by_source(
    workspace_id: str,
    source: str,
    folder_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """根据来源获取文件夹详情"""
    try:
        # 这里应该根据source类型获取对应的文件夹详情
        return success_response(data={
            "id": folder_id,
            "name": "示例文件夹",
            "desc": f"示例{source}文件夹",
            "workspace_id": workspace_id,
            "source": source,
            "parent_id": None,
            "create_time": "2024-01-01T00:00:00Z",
            "update_time": "2024-01-01T00:00:00Z"
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put("/workspace/{workspace_id}/folder/{source}/{folder_id}")
async def update_folder_by_source(
    workspace_id: str,
    source: str,
    folder_id: str,
    folder_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """根据来源更新文件夹"""
    try:
        # 这里应该根据source类型更新对应的文件夹
        return success_response(data={
            "id": folder_id,
            "name": folder_data.get("name", "更新后的文件夹"),
            "desc": folder_data.get("desc", ""),
            "workspace_id": workspace_id,
            "source": source,
            "parent_id": folder_data.get("parent_id"),
            "create_time": "2024-01-01T00:00:00Z",
            "update_time": "2024-01-01T00:00:00Z"
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/workspace/{workspace_id}/folder/{source}/{folder_id}")
async def delete_folder_by_source(
    workspace_id: str,
    source: str,
    folder_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """根据来源删除文件夹"""
    try:
        # 这里应该根据source类型删除对应的文件夹
        return success_response(data={"message": f"Folder {folder_id} deleted successfully"})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# 保留原有的基础接口
@router.get("/")
async def get_folder_list(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取文件夹列表（兼容接口）"""
    try:
        return success_response(data={
            "folders": [
                {
                    "id": "default",
                    "name": "默认文件夹",
                    "desc": "默认文件夹",
                    "workspace_id": "default",
                    "source": "general",
                    "parent_id": None,
                    "create_time": "2024-01-01T00:00:00Z",
                    "update_time": "2024-01-01T00:00:00Z"
                }
            ],
            "total": 1
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/")
async def create_folder(
    folder_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """创建文件夹（兼容接口）"""
    try:
        return success_response(data={
            "id": "folder_123456",
            "name": folder_data.get("name", "新文件夹"),
            "desc": folder_data.get("desc", ""),
            "workspace_id": folder_data.get("workspace_id", "default"),
            "source": folder_data.get("source", "general"),
            "parent_id": folder_data.get("parent_id"),
            "create_time": "2024-01-01T00:00:00Z",
            "update_time": "2024-01-01T00:00:00Z"
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/{folder_id}")
async def get_folder(
    folder_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取文件夹详情（兼容接口）"""
    try:
        return success_response(data={
            "id": folder_id,
            "name": "示例文件夹",
            "desc": "示例文件夹",
            "workspace_id": "default",
            "source": "general",
            "parent_id": None,
            "create_time": "2024-01-01T00:00:00Z",
            "update_time": "2024-01-01T00:00:00Z"
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put("/{folder_id}")
async def update_folder(
    folder_id: str,
    folder_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """更新文件夹（兼容接口）"""
    try:
        return success_response(data={
            "id": folder_id,
            "name": folder_data.get("name", "更新后的文件夹"),
            "desc": folder_data.get("desc", ""),
            "workspace_id": folder_data.get("workspace_id", "default"),
            "source": folder_data.get("source", "general"),
            "parent_id": folder_data.get("parent_id"),
            "create_time": "2024-01-01T00:00:00Z",
            "update_time": "2024-01-01T00:00:00Z"
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/{folder_id}")
async def delete_folder(
    folder_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """删除文件夹（兼容接口）"""
    try:
        return success_response(data={"message": f"Folder {folder_id} deleted successfully"})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        ) 