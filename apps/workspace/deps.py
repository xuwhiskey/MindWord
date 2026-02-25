"""
工作空间依赖：供应用、知识库、模型等模块做工作区隔离（仅成员可访问）
"""
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.workspace.services.workspace_service import WorkspaceService


async def require_workspace_access(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
) -> None:
    """依赖：仅工作空间所有者或成员可访问；个人工作区仅所有者可访问。非成员请求将得到 403。"""
    ws = WorkspaceService(db)
    await ws.require_workspace_member_access(workspace_id, str(current_user.id))
