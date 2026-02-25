"""
角色与权限服务：RBAC 查询与维护
"""
import uuid
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func, text
from sqlalchemy.orm import selectinload

from apps.system_manage.models.rbac import Role, Permission, RolePermission, UserRole
from apps.users.models.user import User as UserModel


class RoleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_roles(self) -> List[Dict[str, Any]]:
        """获取所有角色（含 role_name、user_count、permission_count 以兼容前端）"""
        result = await self.db.execute(select(Role).order_by(Role.create_time))
        roles = result.scalars().all()
        out = []
        for r in roles:
            rid = str(r.id)
            users = await self.get_users_with_role(rid)
            perm_count = await self.db.execute(select(func.count()).select_from(RolePermission).where(RolePermission.role_id == r.id))
            out.append({
                "id": rid,
                "name": r.name,
                "role_name": r.name,
                "code": r.code,
                "description": r.description or "",
                "is_system": r.is_system,
                "user_count": len(users),
                "permission_count": perm_count.scalar() or 0,
                "create_time": r.create_time.isoformat() if r.create_time else None,
                "update_time": r.update_time.isoformat() if r.update_time else None,
            })
        return out

    async def get_role_by_id(self, role_id: str) -> Optional[Dict[str, Any]]:
        """根据 ID 获取角色"""
        result = await self.db.execute(select(Role).where(Role.id == role_id))
        r = result.scalar_one_or_none()
        if not r:
            return None
        return {
            "id": str(r.id),
            "name": r.name,
            "code": r.code,
            "description": r.description or "",
            "is_system": r.is_system,
            "create_time": r.create_time.isoformat() if r.create_time else None,
            "update_time": r.update_time.isoformat() if r.update_time else None,
        }

    async def get_role_ids_from_codes_or_ids(self, codes_or_ids: List[str]) -> List[str]:
        """将前端的 role 列表（可能是 role code 或 role id）解析为 role id 列表"""
        if not codes_or_ids:
            return []
        ids = []
        for x in (x for x in codes_or_ids if x):
            try:
                uuid.UUID(str(x))
                # 是 UUID 格式，当作 role_id
                r = await self.get_role_by_id(str(x))
                if r:
                    ids.append(r["id"])
            except ValueError:
                # 当作 code 查询
                result = await self.db.execute(select(Role).where(Role.code == str(x)))
                r = result.scalar_one_or_none()
                if r:
                    ids.append(str(r.id))
        return ids

    async def list_permissions(self) -> List[Dict[str, Any]]:
        """获取所有权限"""
        result = await self.db.execute(select(Permission).order_by(Permission.resource_type, Permission.action))
        perms = result.scalars().all()
        return [
            {
                "id": str(p.id),
                "name": p.name,
                "code": p.code,
                "resource_type": p.resource_type,
                "action": p.action,
                "description": p.description or "",
            }
            for p in perms
        ]

    async def get_role_permission_ids(self, role_id: str) -> List[str]:
        """获取角色绑定的权限 ID 列表"""
        result = await self.db.execute(
            select(RolePermission.permission_id).where(RolePermission.role_id == role_id)
        )
        return [str(row[0]) for row in result.fetchall()]

    async def set_role_permissions(self, role_id: str, permission_ids: List[str]) -> bool:
        """设置角色权限（先删后增）"""
        rid = uuid.UUID(role_id) if isinstance(role_id, str) else role_id
        await self.db.execute(delete(RolePermission).where(RolePermission.role_id == rid))
        for pid in permission_ids:
            rp = RolePermission(
                id=uuid.uuid4(),
                role_id=rid,
                permission_id=uuid.UUID(pid) if isinstance(pid, str) else pid,
            )
            self.db.add(rp)
        await self.db.commit()
        return True

    async def list_user_roles(self, user_id: str, scope: Optional[str] = None, scope_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取用户的角色列表（可按 scope/scope_id 筛选）"""
        stmt = select(UserRole, Role).join(Role, UserRole.role_id == Role.id).where(UserRole.user_id == user_id)
        if scope:
            stmt = stmt.where(UserRole.scope == scope)
        if scope_id is not None:
            stmt = stmt.where(UserRole.scope_id == scope_id)
        result = await self.db.execute(stmt)
        rows = result.all()
        return [
            {
                "id": str(ur.id),
                "user_id": str(ur.user_id),
                "role_id": str(ur.role_id),
                "role_name": r.name,
                "role_code": r.code,
                "scope": ur.scope,
                "scope_id": ur.scope_id,
            }
            for ur, r in rows
        ]

    async def assign_user_role(self, user_id: str, role_id: str, scope: str = "global", scope_id: Optional[str] = None) -> Dict[str, Any]:
        """为用户分配角色"""
        ur = UserRole(
            user_id=uuid.UUID(user_id) if isinstance(user_id, str) else user_id,
            role_id=uuid.UUID(role_id) if isinstance(role_id, str) else role_id,
            scope=scope,
            scope_id=scope_id,
        )
        self.db.add(ur)
        await self.db.commit()
        await self.db.refresh(ur)
        return {
            "id": str(ur.id),
            "user_id": user_id,
            "role_id": role_id,
            "scope": scope,
            "scope_id": scope_id,
        }

    async def remove_user_role(self, user_role_id: str) -> bool:
        """移除用户的角色分配"""
        result = await self.db.execute(delete(UserRole).where(UserRole.id == user_role_id))
        await self.db.commit()
        return result.rowcount > 0

    async def set_user_roles(self, user_id: str, role_ids: List[str], scope: str = "global", scope_id: Optional[str] = None) -> bool:
        """设置用户角色（先删该 scope 下再增）"""
        stmt = delete(UserRole).where(UserRole.user_id == user_id, UserRole.scope == scope)
        if scope_id is None:
            stmt = stmt.where(UserRole.scope_id.is_(None))
        else:
            stmt = stmt.where(UserRole.scope_id == scope_id)
        await self.db.execute(stmt)
        for rid in role_ids:
            ur = UserRole(
                user_id=uuid.UUID(user_id) if isinstance(user_id, str) else user_id,
                role_id=uuid.UUID(rid) if isinstance(rid, str) else rid,
                scope=scope,
                scope_id=scope_id,
            )
            self.db.add(ur)
        await self.db.commit()
        return True

    async def create_role(self, name: str, code: str, description: str = "", is_system: bool = False) -> Dict[str, Any]:
        """创建角色"""
        r = Role(name=name, code=code, description=description, is_system=is_system)
        self.db.add(r)
        await self.db.commit()
        await self.db.refresh(r)
        return {
            "id": str(r.id),
            "name": r.name,
            "code": r.code,
            "description": r.description or "",
            "is_system": r.is_system,
            "create_time": r.create_time.isoformat() if r.create_time else None,
            "update_time": r.update_time.isoformat() if r.update_time else None,
        }

    async def update_role(self, role_id: str, name: Optional[str] = None, description: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """更新角色（仅允许改 name、description）"""
        result = await self.db.execute(select(Role).where(Role.id == role_id))
        r = result.scalar_one_or_none()
        if not r:
            return None
        if name is not None:
            r.name = name
        if description is not None:
            r.description = description
        await self.db.commit()
        await self.db.refresh(r)
        return await self.get_role_by_id(str(r.id))

    async def delete_role(self, role_id: str) -> bool:
        """删除角色（系统预置角色不可删除）"""
        result = await self.db.execute(select(Role).where(Role.id == role_id))
        r = result.scalar_one_or_none()
        if not r:
            return False
        if r.is_system:
            return False
        await self.db.execute(delete(UserRole).where(UserRole.role_id == role_id))
        await self.db.execute(delete(RolePermission).where(RolePermission.role_id == role_id))
        await self.db.execute(delete(Role).where(Role.id == role_id))
        await self.db.commit()
        return True

    async def get_users_with_role(self, role_id: str) -> List[Dict[str, Any]]:
        """获取拥有该角色的用户列表：来自 user_role 表 + user.role(JSON) 中含该角色 code 的用户"""
        role_detail = await self.get_role_by_id(role_id)
        if not role_detail:
            return []
        role_code = role_detail.get("code") or ""
        # 1. 来自 user_role 表（scope=global）
        stmt = (
            select(UserModel, UserRole)
            .join(UserRole, UserRole.user_id == UserModel.id)
            .where(UserRole.role_id == role_id, UserRole.scope == "global", UserRole.scope_id.is_(None))
        )
        result = await self.db.execute(stmt)
        rows = result.all()
        seen_ids = set()
        out = []
        for u, ur in rows:
            uid = str(u.id)
            seen_ids.add(uid)
            out.append({
                "id": uid,
                "username": u.username,
                "nick_name": u.nick_name or "",
                "email": u.email or "",
                "join_time": ur.create_time.isoformat() if ur.create_time else None,
            })
        # 2. 来自 user.role(JSON)：角色存为 code 列表的用户（兼容未同步到 user_role 的数据）
        if role_code:
            try:
                r = await self.db.execute(
                    text(
                        'SELECT id, username, nick_name, email, create_time FROM "user" '
                        'WHERE role IS NOT NULL AND trim(role) != \'\' AND role::jsonb ? :code'
                    ),
                    {"code": role_code},
                )
                for row in r.fetchall():
                    uid = str(row[0])
                    if uid in seen_ids:
                        continue
                    seen_ids.add(uid)
                    out.append({
                        "id": uid,
                        "username": row[1] or "",
                        "nick_name": (row[2] or "") if row[2] is not None else "",
                        "email": (row[3] or "") if row[3] is not None else "",
                        "join_time": row[4].isoformat() if row[4] else None,
                    })
            except Exception:
                pass
        return out
