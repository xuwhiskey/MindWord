"""
资源分享服务：将应用/工具/模型/知识库分享到组或全局工作空间
"""
import uuid
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, and_

from apps.system_manage.models.resource_share import ResourceShare
from apps.workspace.models.workspace import Workspace, WorkspaceType


RESOURCE_TYPES = ("application", "tool", "knowledge", "model")


class ResourceShareService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def share_to_workspace(
        self,
        workspace_id: str,
        resource_type: str,
        resource_id: str,
        shared_by_user_id: str,
    ) -> Dict[str, Any]:
        """将资源分享到指定工作空间（仅 group/global）。同一条 (workspace_id, resource_type, resource_id) 重复调用会返回已有记录。"""
        if resource_type not in RESOURCE_TYPES:
            raise ValueError(f"resource_type 必须是 {RESOURCE_TYPES} 之一")
        # 检查工作空间存在且为 group 或 global
        result = await self.db.execute(
            select(Workspace).where(
                Workspace.id == workspace_id,
                Workspace.workspace_type.in_([WorkspaceType.GLOBAL.value, WorkspaceType.GROUP.value]),
            )
        )
        ws = result.scalar_one_or_none()
        if not ws:
            raise ValueError("工作空间不存在或不是组/全局工作空间，无法分享")
        # 查是否已存在
        existing = await self.db.execute(
            select(ResourceShare).where(
                ResourceShare.workspace_id == workspace_id,
                ResourceShare.resource_type == resource_type,
                ResourceShare.resource_id == resource_id,
            )
        )
        row = existing.scalar_one_or_none()
        if row:
            return {
                "id": str(row.id),
                "workspace_id": row.workspace_id,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "shared_by_user_id": str(row.shared_by_user_id),
                "create_time": row.create_time.isoformat() if row.create_time else None,
            }
        uid = uuid.UUID(shared_by_user_id) if isinstance(shared_by_user_id, str) else shared_by_user_id
        share = ResourceShare(
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            shared_by_user_id=uid,
        )
        self.db.add(share)
        await self.db.flush()
        await self.db.refresh(share)
        return {
            "id": str(share.id),
            "workspace_id": share.workspace_id,
            "resource_type": share.resource_type,
            "resource_id": share.resource_id,
            "shared_by_user_id": str(share.shared_by_user_id),
            "create_time": share.create_time.isoformat() if share.create_time else None,
        }

    async def list_by_resource(self, resource_type: str, resource_id: str) -> List[Dict[str, Any]]:
        """按资源查询：该资源被分享到了哪些工作空间"""
        if resource_type not in RESOURCE_TYPES:
            return []
        result = await self.db.execute(
            select(ResourceShare).where(
                ResourceShare.resource_type == resource_type,
                ResourceShare.resource_id == resource_id,
            )
        )
        rows = result.scalars().all()
        return [
            {
                "id": str(r.id),
                "workspace_id": r.workspace_id,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "shared_by_user_id": str(r.shared_by_user_id),
                "create_time": r.create_time.isoformat() if r.create_time else None,
            }
            for r in rows
        ]

    async def list_by_workspace(
        self,
        workspace_id: str,
        resource_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """按工作空间查询：该空间下被分享的资源列表，可按 resource_type 筛选"""
        stmt = select(ResourceShare).where(ResourceShare.workspace_id == workspace_id)
        if resource_type and resource_type in RESOURCE_TYPES:
            stmt = stmt.where(ResourceShare.resource_type == resource_type)
        result = await self.db.execute(stmt)
        rows = result.scalars().all()
        return [
            {
                "id": str(r.id),
                "workspace_id": r.workspace_id,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "shared_by_user_id": str(r.shared_by_user_id),
                "create_time": r.create_time.isoformat() if r.create_time else None,
            }
            for r in rows
        ]

    async def unshare(self, workspace_id: str, resource_type: str, resource_id: str) -> bool:
        """取消分享：从工作空间移除该资源的分享记录"""
        result = await self.db.execute(
            delete(ResourceShare).where(
                ResourceShare.workspace_id == workspace_id,
                ResourceShare.resource_type == resource_type,
                ResourceShare.resource_id == resource_id,
            )
        )
        return result.rowcount > 0

    async def unshare_by_id(self, share_id: str) -> bool:
        """按分享记录 ID 取消分享"""
        result = await self.db.execute(delete(ResourceShare).where(ResourceShare.id == uuid.UUID(share_id)))
        return result.rowcount > 0
