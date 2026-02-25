"""
模型提供者相关模型
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from pydantic import BaseModel
import uuid

from apps.common.database.database import Base


class ModelType(str, Enum):
    LLM = "LLM"                     # 大语言模型
    EMBEDDING = "EMBEDDING"         # 向量模型
    TTS = "TTS"                     # 语音合成
    STT = "STT"                     # 语音识别
    IMAGE = "IMAGE"                 # 图像生成


class ProviderStatus(str, Enum):
    ACTIVE = "ACTIVE"               # 激活
    INACTIVE = "INACTIVE"           # 未激活


class ModelProvider(Base):
    """模型提供者"""
    __tablename__ = "model_provider"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(128), nullable=False, index=True, comment="提供者名称")
    code = Column(String(64), nullable=False, unique=True, comment="提供者代码")
    description = Column(Text, default="", comment="提供者描述")
    icon = Column(String(256), default="", comment="提供者图标")
    status = Column(String(20), default=ProviderStatus.ACTIVE, comment="状态")
    config = Column(JSON, default=dict, comment="提供者配置")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")


class ModelTypeInfo(Base):
    """模型类型信息"""
    __tablename__ = "model_type_info"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_code = Column(String(64), nullable=False, index=True, comment="提供者代码")
    type = Column(String(20), nullable=False, comment="模型类型")
    name = Column(String(128), nullable=False, comment="类型名称")
    description = Column(Text, default="", comment="类型描述")
    icon = Column(String(256), default="", comment="类型图标")
    is_active = Column(Boolean, default=True, comment="是否激活")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")


# Pydantic模型
class ProviderCreate(BaseModel):
    """创建提供者请求模型"""
    name: str
    code: str
    description: Optional[str] = ""
    icon: Optional[str] = ""
    status: Optional[str] = ProviderStatus.ACTIVE
    config: Optional[Dict[str, Any]] = {}


class ProviderUpdate(BaseModel):
    """更新提供者请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    status: Optional[str] = None
    config: Optional[Dict[str, Any]] = None


class ProviderResponse(BaseModel):
    """提供者响应模型"""
    id: str
    name: str
    code: str
    description: str
    icon: str
    status: str
    config: Dict[str, Any]
    create_time: datetime
    update_time: datetime


class ModelTypeInfoCreate(BaseModel):
    """创建模型类型信息请求模型"""
    provider_code: str
    type: str
    name: str
    description: Optional[str] = ""
    icon: Optional[str] = ""
    is_active: Optional[bool] = True


class ModelTypeInfoUpdate(BaseModel):
    """更新模型类型信息请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    is_active: Optional[bool] = None


class ModelTypeInfoResponse(BaseModel):
    """模型类型信息响应模型"""
    id: str
    provider_code: str
    type: str
    name: str
    description: str
    icon: str
    is_active: bool
    create_time: datetime
    update_time: datetime 