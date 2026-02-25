"""
模型管理模型
"""
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pydantic import BaseModel

from apps.common.database.database import Base


class ModelStatus(str, Enum):
    SUCCESS = "SUCCESS"           # 成功
    ERROR = "ERROR"               # 失败
    DOWNLOAD = "DOWNLOAD"         # 下载中
    PAUSE_DOWNLOAD = "PAUSE_DOWNLOAD" # 暂停下载


class Model(Base):
    """模型数据"""
    __tablename__ = "model"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(128), nullable=False, index=True, comment="名称")
    status = Column(String(20), default=ModelStatus.SUCCESS, index=True, comment="设置类型")
    model_type = Column(String(128), nullable=False, index=True, comment="模型类型")
    model_name = Column(String(128), nullable=False, index=True, comment="模型名称")
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=True, comment="用户ID")
    provider = Column(String(128), nullable=False, index=True, comment="供应商")
    credential = Column(Text, default="", comment="模型认证信息")
    meta = Column(JSON, default=dict, comment="模型元数据,用于存储下载,或者错误信息")
    model_params_form = Column(JSON, default=list, comment="模型参数配置")
    workspace_id = Column(String(64), nullable=False, default="default", index=True, comment="工作空间id")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 唯一约束 - 同一用户在同一工作空间中模型名称必须唯一
    __table_args__ = (
        UniqueConstraint('name', 'user_id', 'workspace_id', name='uq_model_name_user_workspace'),
    )


# Pydantic模型
class ModelCreate(BaseModel):
    """创建模型请求模型"""
    name: str
    model_type: str
    model_name: str
    provider: str
    credential: Optional[Dict[str, Any]] = {}
    meta: Optional[Dict[str, Any]] = {}
    model_params_form: Optional[List[Dict[str, Any]]] = []
    workspace_id: str = "default"


class ModelUpdate(BaseModel):
    """更新模型请求模型"""
    name: Optional[str] = None
    status: Optional[str] = None
    model_type: Optional[str] = None
    model_name: Optional[str] = None
    provider: Optional[str] = None
    credential: Optional[Any] = None  # Changed to Any to handle both dict and string
    meta: Optional[Dict[str, Any]] = None
    model_params_form: Optional[List[Dict[str, Any]]] = None


class ModelResponse(BaseModel):
    """模型响应模型"""
    id: str
    name: str
    status: str
    model_type: str
    model_name: str
    user_id: Optional[str] = None
    provider: str
    credential: str
    meta: Dict[str, Any]
    model_params_form: List[Dict[str, Any]]
    workspace_id: str
    create_time: datetime
    update_time: datetime


class ModelTypeResponse(BaseModel):
    """模型类型响应模型"""
    type: str
    name: str
    description: str


class ModelListResponse(BaseModel):
    """模型列表响应模型"""
    models: List[ModelResponse]
    total: int


class ModelParamsFormResponse(BaseModel):
    """模型参数表单响应模型"""
    form: List[Dict[str, Any]]
    default_values: Dict[str, Any] 