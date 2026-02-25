"""
工作空间路由
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response, error_response
from apps.workspace.models.workspace import (
    WorkspaceCreate, WorkspaceUpdate, WorkspaceMemberCreate, WorkspaceMemberUpdate
)
from apps.workspace.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspace", tags=["工作空间管理"])


async def require_workspace_member(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """依赖：仅工作空间所有者或成员可访问；个人工作区仅所有者可访问。"""
    ws_service = WorkspaceService(db)
    await ws_service.require_workspace_member_access(workspace_id, str(current_user.id))


# ==================== 工作空间管理 ====================

@router.post("")
async def create_workspace(
    workspace_data: WorkspaceCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """创建工作空间"""
    try:
        workspace_service = WorkspaceService(db)
        workspace = await workspace_service.create_workspace(workspace_data)
        return success_response(data=workspace)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建工作空间失败: {str(e)}"
        )


@router.get("")
async def get_workspace_list(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取工作空间列表"""
    try:
        workspace_service = WorkspaceService(db)
        workspaces = await workspace_service.get_workspace_list()
        return success_response(data=workspaces)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作空间列表失败: {str(e)}"
        )


@router.get("/by_user")
async def get_workspaces_by_user(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取当前用户所属的工作空间列表；若尚无任何工作空间则自动创建个人工作空间"""
    try:
        workspace_service = WorkspaceService(db)
        workspaces = await workspace_service.get_workspaces_by_user(str(current_user.id))
        if not workspaces:
            try:
                await workspace_service.create_personal_workspace_for_user(str(current_user.id), current_user.username or str(current_user.id))
                workspaces = await workspace_service.get_workspaces_by_user(str(current_user.id))
            except Exception as e:
                print(f"⚠️ 自动创建个人工作空间失败: {e}")
        return success_response(data=workspaces or [])
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取用户工作空间列表失败: {str(e)}"
        )


@router.get("/current_user")
async def get_current_user_workspaces(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取当前用户的工作空间（兼容性API）；若尚无任何工作空间则自动创建个人工作空间"""
    try:
        workspace_service = WorkspaceService(db)
        workspaces = await workspace_service.get_workspaces_by_user(str(current_user.id))
        if not workspaces:
            try:
                await workspace_service.create_personal_workspace_for_user(str(current_user.id), current_user.username or str(current_user.id))
                workspaces = await workspace_service.get_workspaces_by_user(str(current_user.id))
            except Exception as e:
                print(f"⚠️ 自动创建个人工作空间失败: {e}")
        return success_response(data=workspaces or [])
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取当前用户工作空间失败: {str(e)}"
        )


@router.get("/{workspace_id}")
async def get_workspace_detail(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_member),
):
    """获取工作空间详情（仅所有者或成员可访问）"""
    try:
        workspace_service = WorkspaceService(db)
        workspace = await workspace_service.get_workspace_by_id(workspace_id)
        
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工作空间不存在"
            )
        
        return success_response(data=workspace)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作空间详情失败: {str(e)}"
        )


@router.put("/{workspace_id}")
async def update_workspace(
    workspace_id: str,
    workspace_data: WorkspaceUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_member),
):
    """更新工作空间（仅所有者或成员可访问）"""
    try:
        workspace_service = WorkspaceService(db)
        workspace = await workspace_service.update_workspace(workspace_id, workspace_data)
        
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工作空间不存在"
            )
        
        return success_response(data=workspace)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新工作空间失败: {str(e)}"
        )


@router.delete("/{workspace_id}")
async def delete_workspace(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_member),
):
    """删除工作空间（仅所有者或成员可访问）"""
    try:
        workspace_service = WorkspaceService(db)
        success = await workspace_service.delete_workspace(workspace_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工作空间不存在"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除工作空间失败: {str(e)}"
        )


# ==================== 工作空间成员管理 ====================

@router.get("/{workspace_id}/user_list")
async def get_workspace_users(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_member),
):
    """获取工作空间用户列表（仅所有者或成员可访问）"""
    try:
        workspace_service = WorkspaceService(db)
        users = await workspace_service.get_workspace_users(workspace_id)
        return success_response(data=users)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作空间用户列表失败: {str(e)}"
        )


@router.get("/{workspace_id}/user_list/{current_page}/{page_size}")
async def get_workspace_users_page(
    workspace_id: str,
    current_page: int,
    page_size: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_member),
):
    """分页获取工作空间用户列表"""
    try:
        workspace_service = WorkspaceService(db)
        users = await workspace_service.get_workspace_users_page(workspace_id, current_page, page_size)
        return success_response(data=users)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作空间用户列表失败: {str(e)}"
        )


@router.post("/{workspace_id}/add_member")
async def add_workspace_members(
    workspace_id: str,
    member_data: WorkspaceMemberCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_member),
):
    """添加工作空间成员"""
    try:
        workspace_service = WorkspaceService(db)
        success = await workspace_service.add_workspace_members(workspace_id, member_data)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="添加成员失败"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"添加工作空间成员失败: {str(e)}"
        )


@router.post("/{workspace_id}/remove_member/{user_id}")
async def remove_workspace_member(
    workspace_id: str,
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_member),
):
    """移除工作空间成员"""
    try:
        workspace_service = WorkspaceService(db)
        success = await workspace_service.remove_workspace_member(workspace_id, user_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="移除成员失败"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"移除工作空间成员失败: {str(e)}"
        )


@router.put("/{workspace_id}/member/{user_id}/role")
async def update_workspace_member_role(
    workspace_id: str,
    user_id: str,
    role_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_member),
):
    """更新工作空间成员角色"""
    try:
        workspace_service = WorkspaceService(db)
        success = await workspace_service.update_workspace_member_role(
            workspace_id, user_id, role_data.get("role")
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="更新成员角色失败"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新工作空间成员角色失败: {str(e)}"
        )


# ==================== 前端需要的API路径 ====================

@router.get("/workspace/{workspace_id}/user_list")
async def get_workspace_users_frontend(
    workspace_id: str,
    db: AsyncSession = Depends(get_async_db)
):
    """获取工作空间用户列表（前端API）"""
    print(f"🔍 工作空间用户列表API被调用: workspace_id = {workspace_id}")
    try:
        workspace_service = WorkspaceService(db)
        users = await workspace_service.get_workspace_users(workspace_id)
        print(f"✅ 工作空间用户列表API返回数据: {users}")
        return success_response(data=users)
    except Exception as e:
        print(f"❌ 工作空间用户列表API错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作空间用户列表失败: {str(e)}"
        )


# ==================== 兼容性API ====================

@router.get("/test")
async def test_workspace_api():
    """测试工作区API是否正常工作"""
    return success_response(data={
        "message": "Workspace API is working!",
        "timestamp": datetime.utcnow().isoformat()
    }) 