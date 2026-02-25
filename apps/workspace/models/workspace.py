"""
工作空间模型
"""
import uuid
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pydantic import BaseModel

from apps.common.database.database import Base


class WorkspaceStatus(str, Enum):
    ACTIVE = "active"      # 活跃
    INACTIVE = "inactive"  # 非活跃
    DELETED = "deleted"    # 已删除


class WorkspaceType(str, Enum):
    PERSONAL = "personal"      # 个人工作区（每用户一个）
    SHARED = "shared"          # 共享工作区（兼容旧数据）
    GROUP = "group"            # 组工作区（多人协作）
    GLOBAL = "global"          # 全局工作区（全平台可见）


class WorkspaceMemberRole(str, Enum):
    OWNER = "OWNER"                    # 所有者
    ADMIN = "ADMIN"                    # 管理员
    WORKSPACE_MANAGE = "WORKSPACE_MANAGE"  # 工作空间管理员
    USER = "USER"                      # 普通用户


class Workspace(Base):
    """工作空间模型"""
    __tablename__ = "workspace"
    
    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()), comment="工作空间ID")
    name = Column(String(128), nullable=False, index=True, comment="工作空间名称")
    description = Column(String(512), default="", comment="工作空间描述")
    owner_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False, comment="所有者ID")
    workspace_type = Column(String(20), default=WorkspaceType.PERSONAL, index=True, comment="工作空间类型")
    status = Column(String(20), default=WorkspaceStatus.ACTIVE, index=True, comment="工作空间状态")
    meta = Column(JSON, default=dict, comment="工作空间元数据")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    owner = relationship("User", backref="owned_workspaces")
    members = relationship("WorkspaceMember", back_populates="workspace")


class WorkspaceMember(Base):
    """工作空间成员模型"""
    __tablename__ = "workspace_member"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="成员关系ID")
    workspace_id = Column(String(64), ForeignKey("workspace.id"), nullable=False, comment="工作空间ID")
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False, comment="用户ID")
    role = Column(String(50), default=WorkspaceMemberRole.USER, comment="成员角色")
    join_time = Column(DateTime, default=datetime.utcnow, comment="加入时间")
    is_active = Column(Boolean, default=True, comment="是否活跃")
    meta = Column(JSON, default=dict, comment="成员元数据")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    workspace = relationship("Workspace", back_populates="members")
    user = relationship("User", backref="workspace_memberships")
    
    # 唯一约束 - 同一用户在同一工作空间中只能有一个成员关系
    __table_args__ = (
        UniqueConstraint('workspace_id', 'user_id', name='uq_workspace_member'),
    )


# Pydantic模型
class WorkspaceCreate(BaseModel):
    """创建工作空间请求模型"""
    name: str
    description: Optional[str] = ""
    owner_id: str
    workspace_type: str = WorkspaceType.PERSONAL


class WorkspaceUpdate(BaseModel):
    """更新工作空间请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    workspace_type: Optional[str] = None
    status: Optional[str] = None


class WorkspaceResponse(BaseModel):
    """工作空间响应模型"""
    id: str
    name: str
    description: str
    owner_id: str
    workspace_type: str
    status: str
    meta: Dict[str, Any]
    create_time: datetime
    update_time: datetime


class WorkspaceMemberCreate(BaseModel):
    """创建工作空间成员请求模型"""
    user_ids: List[str]
    role: str = WorkspaceMemberRole.USER


class WorkspaceMemberUpdate(BaseModel):
    """更新工作空间成员请求模型"""
    role: Optional[str] = None
    is_active: Optional[bool] = None


class WorkspaceMemberResponse(BaseModel):
    """工作空间成员响应模型"""
    id: str
    workspace_id: str
    user_id: str
    role: str
    join_time: datetime
    is_active: bool
    meta: Dict[str, Any]
    create_time: datetime
    update_time: datetime
    # 用户信息
    username: Optional[str] = None
    nick_name: Optional[str] = None
    email: Optional[str] = None


class WorkspaceUserResponse(BaseModel):
    """工作空间用户响应模型"""
    id: str
    username: str
    nick_name: str
    email: Optional[str] = None
    role: List[str]
    is_active: bool
    create_time: datetime
    update_time: datetime 