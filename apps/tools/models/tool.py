"""
工具模型
"""
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pydantic import BaseModel

from apps.common.database.database import Base


class ToolScope(str, Enum):
    SHARED = "SHARED"      # 共享
    WORKSPACE = "WORKSPACE" # 工作空间可用
    INTERNAL = "INTERNAL"   # 内置


class ToolType(str, Enum):
    INTERNAL = "INTERNAL" # 内置
    CUSTOM = "CUSTOM"     # 自定义


class ToolFolder(Base):
    """工具文件夹模型"""
    __tablename__ = "tool_folder"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(64), nullable=False, index=True, comment="文件夹名称")
    desc = Column(String(200), nullable=True, comment="描述")
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False, comment="用户ID")
    workspace_id = Column(String(64), nullable=False, default="default", index=True, comment="工作空间ID")
    parent_id = Column(UUID(as_uuid=True), ForeignKey("tool_folder.id"), nullable=True, comment="父文件夹ID")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    children = relationship("ToolFolder", backref="parent", remote_side=[id])
    tools = relationship("Tool", back_populates="folder")


class Tool(Base):
    """工具模型"""
    __tablename__ = "tool"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False, comment="用户ID")
    name = Column(String(64), nullable=False, index=True, comment="工具名称")
    desc = Column(String(128), default="", comment="描述")
    code = Column(Text, default="", comment="python代码")
    input_field_list = Column(JSON, default=list, comment="输入字段列表")
    init_field_list = Column(JSON, default=list, comment="启动字段列表")
    icon = Column(String(256), default="", comment="工具库icon")
    is_active = Column(Boolean, default=True, index=True, comment="是否激活")
    scope = Column(String(20), default=ToolScope.WORKSPACE, index=True, comment="可用范围")
    tool_type = Column(String(20), default=ToolType.CUSTOM, index=True, comment="工具类型")
    template_id = Column(String(64), nullable=True, index=True, comment="模版id")
    folder_id = Column(UUID(as_uuid=True), ForeignKey("tool_folder.id"), nullable=True, comment="文件夹id")
    workspace_id = Column(String(64), nullable=False, default="default", index=True, comment="工作空间id")
    init_params = Column(Text, nullable=True, comment="初始化参数")
    label = Column(String(128), nullable=True, index=True, comment="标签")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    folder = relationship("ToolFolder", back_populates="tools")


# Pydantic模型
class ToolFolderCreate(BaseModel):
    """创建工具文件夹请求模型"""
    name: str
    desc: Optional[str] = None
    workspace_id: str = "default"
    parent_id: Optional[str] = None


class ToolFolderUpdate(BaseModel):
    """更新工具文件夹请求模型"""
    name: Optional[str] = None
    desc: Optional[str] = None
    parent_id: Optional[str] = None


class ToolFolderResponse(BaseModel):
    """工具文件夹响应模型"""
    id: str
    name: str
    desc: Optional[str] = None
    user_id: str
    workspace_id: str
    parent_id: Optional[str] = None
    create_time: datetime
    update_time: datetime


class ToolCreate(BaseModel):
    """创建工具请求模型"""
    name: str
    desc: Optional[str] = None
    code: Optional[str] = None
    icon: Optional[str] = None
    label: Optional[str] = None
    is_active: Optional[bool] = True
    scope: str = ToolScope.WORKSPACE
    tool_type: str = ToolType.CUSTOM
    template_id: Optional[str] = None
    workspace_id: str = "default"
    input_field_list: Optional[List[Dict[str, Any]]] = []
    init_field_list: Optional[List[Dict[str, Any]]] = []
    init_params: Optional[str] = None


class ToolUpdate(BaseModel):
    """更新工具请求模型"""
    name: Optional[str] = None
    desc: Optional[str] = None
    code: Optional[str] = None
    icon: Optional[str] = None
    label: Optional[str] = None
    is_active: Optional[bool] = None
    scope: Optional[str] = None
    tool_type: Optional[str] = None
    template_id: Optional[str] = None
    input_field_list: Optional[List[Dict[str, Any]]] = None
    init_field_list: Optional[List[Dict[str, Any]]] = None
    init_params: Optional[str] = None


class ToolResponse(BaseModel):
    """工具响应模型"""
    id: str
    user_id: str
    name: str
    desc: str
    code: str
    input_field_list: List[Dict[str, Any]]
    init_field_list: List[Dict[str, Any]]
    icon: str
    is_active: bool
    scope: str
    tool_type: str
    template_id: Optional[str] = None
    folder_id: Optional[str] = None  # 保留字段但始终为None
    workspace_id: str
    init_params: Optional[str] = None
    label: Optional[str] = None
    create_time: datetime
    update_time: datetime 