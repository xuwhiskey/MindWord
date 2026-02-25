"""
RBAC 模型：角色、权限、角色-权限、用户-角色
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from apps.common.database.database import Base


class Role(Base):
    """角色表"""
    __tablename__ = "role"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="角色ID")
    name = Column(String(64), nullable=False, index=True, comment="角色名称")
    code = Column(String(64), nullable=False, unique=True, index=True, comment="角色编码，如 ADMIN/USER")
    description = Column(String(256), default="", comment="角色描述")
    is_system = Column(Boolean, default=False, comment="是否系统预置（不可删除）")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    permissions = relationship("RolePermission", back_populates="role", cascade="all, delete-orphan")


class Permission(Base):
    """权限表"""
    __tablename__ = "permission"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="权限ID")
    name = Column(String(64), nullable=False, index=True, comment="权限名称")
    code = Column(String(128), nullable=False, unique=True, index=True, comment="权限编码，如 user:read")
    resource_type = Column(String(32), nullable=False, index=True, comment="资源类型：user/role/workspace/application/tool/knowledge/model/operate_log")
    action = Column(String(32), nullable=False, index=True, comment="操作：read/create/update/delete/share/member")
    description = Column(String(256), default="", comment="权限描述")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    roles = relationship("RolePermission", back_populates="permission", cascade="all, delete-orphan")


class RolePermission(Base):
    """角色-权限关联表"""
    __tablename__ = "role_permission"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="ID")
    role_id = Column(UUID(as_uuid=True), ForeignKey("role.id", ondelete="CASCADE"), nullable=False, index=True, comment="角色ID")
    permission_id = Column(UUID(as_uuid=True), ForeignKey("permission.id", ondelete="CASCADE"), nullable=False, index=True, comment="权限ID")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")

    role = relationship("Role", back_populates="permissions")
    permission = relationship("Permission", back_populates="roles")

    __table_args__ = (UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),)


class UserRole(Base):
    """用户-角色关联表（支持全局角色与工作空间内角色）"""
    __tablename__ = "user_role"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="ID")
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True, comment="用户ID")
    role_id = Column(UUID(as_uuid=True), ForeignKey("role.id", ondelete="CASCADE"), nullable=False, index=True, comment="角色ID")
    scope = Column(String(32), default="global", index=True, comment="作用域：global 全局 / workspace 工作空间内")
    scope_id = Column(String(64), nullable=True, index=True, comment="作用域ID，如 workspace_id，scope=workspace 时有效")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    __table_args__ = (UniqueConstraint("user_id", "role_id", "scope", "scope_id", name="uq_user_role_scope"),)
