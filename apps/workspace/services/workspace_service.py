"""
工作空间服务层
"""
import uuid
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import selectinload, joinedload

from apps.workspace.models.workspace import (
    Workspace, WorkspaceMember, WorkspaceStatus, WorkspaceMemberRole,
    WorkspaceCreate, WorkspaceUpdate, WorkspaceMemberCreate, WorkspaceMemberUpdate
)
from apps.users.models.user import User as UserModel


class WorkspaceService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_workspace(self, workspace_data: WorkspaceCreate) -> Dict[str, Any]:
        """创建工作空间"""
        try:
            workspace = Workspace(
                id=str(uuid.uuid4()),
                name=workspace_data.name,
                description=workspace_data.description or "",
                owner_id=workspace_data.owner_id,
                workspace_type=workspace_data.workspace_type,
                status=WorkspaceStatus.ACTIVE,
                meta={},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(workspace)
            await self.db.commit()
            await self.db.refresh(workspace)
            
            # 自动添加创建者为工作空间成员（所有者角色）
            member = WorkspaceMember(
                workspace_id=workspace.id,
                user_id=workspace_data.owner_id,
                role=WorkspaceMemberRole.OWNER,
                join_time=datetime.utcnow(),
                is_active=True,
                meta={},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(member)
            await self.db.commit()
            
            return {
                "id": workspace.id,
                "name": workspace.name,
                "description": workspace.description,
                "owner_id": workspace.owner_id,
                "status": workspace.status,
                "meta": workspace.meta,
                "create_time": workspace.create_time,
                "update_time": workspace.update_time
            }
        except Exception as e:
            print(f"创建工作空间失败: {e}")
            raise
    
    async def get_workspace_by_id(self, workspace_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取工作空间"""
        try:
            result = await self.db.execute(
                select(Workspace).where(Workspace.id == workspace_id)
            )
            workspace = result.scalar_one_or_none()
            
            if not workspace:
                return None
            
            return {
                "id": workspace.id,
                "name": workspace.name,
                "description": workspace.description,
                "owner_id": str(workspace.owner_id),
                "workspace_type": getattr(workspace, "workspace_type", "personal"),
                "status": workspace.status,
                "meta": workspace.meta,
                "create_time": workspace.create_time,
                "update_time": workspace.update_time
            }
        except Exception as e:
            print(f"获取工作空间失败: {e}")
            return None
    
    async def get_workspace_list(self) -> List[Dict[str, Any]]:
        """获取工作空间列表（含 owner 名称与 user_count）"""
        try:
            result = await self.db.execute(
                select(Workspace)
                .where(Workspace.status != WorkspaceStatus.DELETED)
                .order_by(Workspace.create_time.desc())
            )
            workspaces = result.scalars().all()
            if not workspaces:
                return []
            owner_ids = list({ws.owner_id for ws in workspaces})
            # 批量查所有者用户名
            owner_map = {}
            user_result = await self.db.execute(
                select(UserModel.id, UserModel.username).where(UserModel.id.in_(owner_ids))
            )
            for row in user_result.fetchall():
                owner_map[str(row[0])] = row[1] or str(row[0])
            # 批量查成员数量
            count_result = await self.db.execute(
                select(WorkspaceMember.workspace_id, func.count(WorkspaceMember.user_id).label("cnt"))
                .where(WorkspaceMember.workspace_id.in_([ws.id for ws in workspaces]))
                .group_by(WorkspaceMember.workspace_id)
            )
            count_map = {row[0]: row[1] for row in count_result.fetchall()}
            return [
                {
                    "id": ws.id,
                    "name": ws.name,
                    "description": ws.description or "",
                    "owner_id": str(ws.owner_id),
                    "owner": owner_map.get(str(ws.owner_id), str(ws.owner_id)),
                    "workspace_type": getattr(ws, "workspace_type", "personal") or "personal",
                    "status": ws.status,
                    "user_count": count_map.get(ws.id, 0),
                    "meta": ws.meta or {},
                    "create_time": ws.create_time.isoformat() if ws.create_time else None,
                    "update_time": ws.update_time.isoformat() if ws.update_time else None,
                }
                for ws in workspaces
            ]
        except Exception as e:
            print(f"获取工作空间列表失败: {e}")
            return []
    
    async def get_workspaces_by_user(self, user_id: str) -> List[Dict[str, Any]]:
        """获取用户所属且已启用的工作空间列表；始终包含 default 共享工作区（所有用户可访问）。禁用的工作空间不在此列表，无法被选中访问。"""
        try:
            result = await self.db.execute(
                select(Workspace)
                .join(WorkspaceMember, Workspace.id == WorkspaceMember.workspace_id)
                .where(
                    WorkspaceMember.user_id == user_id,
                    WorkspaceMember.is_active == True,
                    Workspace.status == WorkspaceStatus.ACTIVE
                )
                .order_by(Workspace.create_time.desc())
            )
            workspaces = result.scalars().all()
            out = [
                {
                    "id": ws.id,
                    "name": ws.name,
                    "description": ws.description or "",
                    "owner_id": str(ws.owner_id),
                    "workspace_type": getattr(ws, "workspace_type", "personal") or "personal",
                    "status": ws.status,
                    "meta": ws.meta or {},
                    "create_time": ws.create_time,
                    "update_time": ws.update_time
                }
                for ws in workspaces
            ]
            ids = {w["id"] for w in out}
            if "default" not in ids:
                default_ws = await self.get_workspace_by_id("default")
                if default_ws and (default_ws.get("status") or "").lower() == WorkspaceStatus.ACTIVE.value:
                    default_ws.setdefault("workspace_type", "shared")
                    out.insert(0, default_ws)
            return out
        except Exception as e:
            print(f"获取用户工作空间列表失败: {e}")
            return []
    
    async def update_workspace(self, workspace_id: str, workspace_data: WorkspaceUpdate) -> Optional[Dict[str, Any]]:
        """更新工作空间"""
        try:
            update_data = {}
            for field, value in workspace_data.dict(exclude_unset=True).items():
                if value is not None:
                    update_data[field] = value
            
            if update_data:
                update_data["update_time"] = datetime.utcnow()
                await self.db.execute(
                    update(Workspace)
                    .where(Workspace.id == workspace_id)
                    .values(**update_data)
                )
                await self.db.commit()
            
            return await self.get_workspace_by_id(workspace_id)
        except Exception as e:
            print(f"更新工作空间失败: {e}")
            return None
    
    async def delete_workspace(self, workspace_id: str) -> bool:
        """删除工作空间（软删除）"""
        try:
            await self.db.execute(
                update(Workspace)
                .where(Workspace.id == workspace_id)
                .values(status=WorkspaceStatus.DELETED, update_time=datetime.utcnow())
            )
            await self.db.commit()
            return True
        except Exception as e:
            print(f"删除工作空间失败: {e}")
            return False
    
    async def get_workspace_users(self, workspace_id: str) -> List[Dict[str, Any]]:
        """获取工作空间用户列表"""
        try:
            result = await self.db.execute(
                select(WorkspaceMember, UserModel)
                .join(UserModel, WorkspaceMember.user_id == UserModel.id)
                .where(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.is_active == True
                )
                .order_by(WorkspaceMember.join_time.desc())
            )
            members = result.all()
            
            user_list = []
            for member, user in members:
                # 处理角色字段 - 如果是JSON字符串则解析为列表
                role_value = user.role
                if isinstance(role_value, str):
                    try:
                        role_value = json.loads(role_value)
                    except json.JSONDecodeError:
                        role_value = [role_value] if role_value else []
                
                user_list.append({
                    "id": str(user.id),
                    "username": user.username,
                    "nick_name": user.nick_name,
                    "email": user.email,
                    "role": role_value,
                    "is_active": user.is_active,
                    "create_time": user.create_time.isoformat() if user.create_time else None,
                    "update_time": user.update_time.isoformat() if user.update_time else None,
                    "workspace_role": member.role,
                    "join_time": member.join_time.isoformat() if member.join_time else None
                })
            
            return user_list
        except Exception as e:
            print(f"获取工作空间用户列表失败: {e}")
            return []
    
    async def get_workspace_users_page(self, workspace_id: str, current_page: int = 1, page_size: int = 10) -> Dict[str, Any]:
        """分页获取工作空间用户列表"""
        try:
            # 获取所有用户
            all_users = await self.get_workspace_users(workspace_id)
            
            # 计算分页
            total = len(all_users)
            start_index = (current_page - 1) * page_size
            end_index = start_index + page_size
            page_users = all_users[start_index:end_index]
            
            return {
                "total": total,
                "records": page_users,
                "current": current_page,
                "size": page_size
            }
        except Exception as e:
            print(f"分页获取工作空间用户列表失败: {e}")
            return {
                "total": 0,
                "records": [],
                "current": current_page,
                "size": page_size
            }
    
    async def add_workspace_members(self, workspace_id: str, member_data: WorkspaceMemberCreate) -> bool:
        """添加工作空间成员"""
        try:
            for user_id in member_data.user_ids:
                # 检查是否已经是成员
                existing_member = await self.db.execute(
                    select(WorkspaceMember)
                    .where(
                        WorkspaceMember.workspace_id == workspace_id,
                        WorkspaceMember.user_id == user_id
                    )
                )
                
                if existing_member.scalar_one_or_none():
                    # 如果已存在，更新为活跃状态
                    await self.db.execute(
                        update(WorkspaceMember)
                        .where(
                            WorkspaceMember.workspace_id == workspace_id,
                            WorkspaceMember.user_id == user_id
                        )
                        .values(
                            is_active=True,
                            role=member_data.role,
                            update_time=datetime.utcnow()
                        )
                    )
                else:
                    # 创建新成员
                    member = WorkspaceMember(
                        workspace_id=workspace_id,
                        user_id=user_id,
                        role=member_data.role,
                        join_time=datetime.utcnow(),
                        is_active=True,
                        meta={},
                        create_time=datetime.utcnow(),
                        update_time=datetime.utcnow()
                    )
                    self.db.add(member)
            
            await self.db.commit()
            return True
        except Exception as e:
            print(f"添加工作空间成员失败: {e}")
            return False
    
    async def remove_workspace_member(self, workspace_id: str, user_id: str) -> bool:
        """移除工作空间成员"""
        try:
            await self.db.execute(
                update(WorkspaceMember)
                .where(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.user_id == user_id
                )
                .values(is_active=False, update_time=datetime.utcnow())
            )
            await self.db.commit()
            return True
        except Exception as e:
            print(f"移除工作空间成员失败: {e}")
            return False
    
    async def update_workspace_member_role(self, workspace_id: str, user_id: str, role: str) -> bool:
        """更新工作空间成员角色"""
        try:
            await self.db.execute(
                update(WorkspaceMember)
                .where(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.user_id == user_id
                )
                .values(role=role, update_time=datetime.utcnow())
            )
            await self.db.commit()
            return True
        except Exception as e:
            print(f"更新工作空间成员角色失败: {e}")
            return False
    
    async def get_user_workspace_role(self, workspace_id: str, user_id: str) -> Optional[str]:
        """获取用户在工作空间中的角色"""
        try:
            result = await self.db.execute(
                select(WorkspaceMember.role)
                .where(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.user_id == user_id,
                    WorkspaceMember.is_active == True
                )
            )
            role = result.scalar_one_or_none()
            return role
        except Exception as e:
            print(f"获取用户工作空间角色失败: {e}")
            return None
    
    async def is_user_in_workspace(self, workspace_id: str, user_id: str) -> bool:
        """检查用户是否在工作空间中（统一转 UUID 避免与库中 UUID 列比较失败）"""
        try:
            uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
            result = await self.db.execute(
                select(WorkspaceMember)
                .where(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.user_id == uid,
                    WorkspaceMember.is_active == True
                )
            )
            return result.scalar_one_or_none() is not None
        except Exception as e:
            print(f"检查用户工作空间成员关系失败: {e}")
            return False

    async def require_workspace_member_access(self, workspace_id: str, user_id: str) -> None:
        """校验用户必须是工作空间所有者或成员，否则抛出 HTTPException。工作空间为禁用状态时无法访问。default 共享工作区所有登录用户可访问。"""
        from fastapi import HTTPException, status
        workspace = await self.get_workspace_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工作空间不存在")
        # 工作空间为禁用状态时不允许访问（default 共享区除外）
        ws_status = (workspace.get("status") or "").lower()
        if workspace_id != "default" and ws_status != WorkspaceStatus.ACTIVE.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="该工作空间已禁用，无法访问")
        workspace_type = (workspace.get("workspace_type") or "personal").lower()
        # default 共享工作区：所有用户均可访问
        if workspace_id == "default" and workspace_type == "shared":
            return
        owner_id = str(workspace.get("owner_id", ""))
        user_id_str = str(user_id)
        # 所有者始终可访问
        if owner_id == user_id_str:
            return
        # 成员可访问（与「可访问工作区列表」一致：列表中可见即可访问）
        if await self.is_user_in_workspace(workspace_id, user_id_str):
            return
        # 个人工作区：非所有者且非成员则无权限
        if workspace_type == "personal":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权限访问该工作空间")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权限访问该工作空间")
    
    async def create_personal_workspace_for_user(
        self, user_id: str, username: str, *, skip_commit: bool = False
    ) -> Dict[str, Any]:
        """为新用户自动创建个人工作区。skip_commit=True 时不提交，由调用方统一提交（用于与创建用户同事务）。"""
        try:
            uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
            # 检查用户是否已有个人工作区
            existing_workspace = await self.db.execute(
                select(Workspace)
                .where(
                    Workspace.owner_id == uid,
                    Workspace.workspace_type == "personal"
                )
            )
            
            if existing_workspace.scalar_one_or_none():
                print(f"用户 {username} 已有个人工作区，跳过创建")
                return None
            
            # 创建个人工作区
            personal_workspace = Workspace(
                id=str(uuid.uuid4()),
                name=f"{username}的个人工作区",
                description=f"{username}的专属个人工作区",
                owner_id=uid,
                workspace_type="personal",
                status=WorkspaceStatus.ACTIVE,
                meta={"auto_created": True},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(personal_workspace)
            if skip_commit:
                await self.db.flush()
            else:
                await self.db.commit()
            await self.db.refresh(personal_workspace)
            
            # 自动添加用户为工作空间成员（所有者角色）
            member = WorkspaceMember(
                workspace_id=personal_workspace.id,
                user_id=uid,
                role=WorkspaceMemberRole.OWNER,
                join_time=datetime.utcnow(),
                is_active=True,
                meta={},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(member)
            if not skip_commit:
                await self.db.commit()
            
            workspace_dict = {
                "id": personal_workspace.id,
                "name": personal_workspace.name,
                "description": personal_workspace.description,
                "owner_id": str(personal_workspace.owner_id),
                "workspace_type": personal_workspace.workspace_type,
                "status": personal_workspace.status,
                "meta": personal_workspace.meta,
                "create_time": personal_workspace.create_time.isoformat() if personal_workspace.create_time else None,
                "update_time": personal_workspace.update_time.isoformat() if personal_workspace.update_time else None
            }
            print(f"✅ 为用户 {username} 创建个人工作区成功: {workspace_dict}")
            return workspace_dict
        except Exception as e:
            print(f"❌ 为用户 {username} 创建个人工作区失败: {e}")
            raise