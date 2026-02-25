"""
聊天功能数据模型
"""
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import Column, String, Text, Boolean, DateTime, Integer, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pydantic import BaseModel

from apps.common.database.database import Base


class ChatSession(Base):
    """聊天会话数据库模型"""
    __tablename__ = "chat_session"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False, default="新对话")
    knowledge_id = Column(UUID(as_uuid=True), ForeignKey("knowledge.id"), nullable=True, index=True)
    model_provider = Column(String(100), nullable=False, default="oneapi")
    model_name = Column(String(100), nullable=False, default="gpt-3.5-turbo")
    is_active = Column(Boolean, default=True, index=True)
    create_time = Column(DateTime, default=datetime.utcnow, index=True)
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)
    
    # 关联关系
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    """聊天消息数据库模型"""
    __tablename__ = "chat_message"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_session.id"), nullable=False, index=True)
    role = Column(String(20), nullable=False, index=True)  # user, assistant, system
    content = Column(Text, nullable=False)
    tokens_used = Column(Integer, default=0)
    model_response = Column(String(100), nullable=True)
    message_metadata = Column(JSON, nullable=True)  # 存储额外信息，如模型参数等
    create_time = Column(DateTime, default=datetime.utcnow, index=True)
    
    # 关联关系
    session = relationship("ChatSession", back_populates="messages")


class ChatConfig(Base):
    """聊天配置数据库模型"""
    __tablename__ = "chat_config"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False, index=True)
    default_model_provider = Column(String(100), nullable=False, default="oneapi")
    default_model_name = Column(String(100), nullable=False, default="gpt-3.5-turbo")
    max_tokens = Column(Integer, default=2048)
    temperature = Column(Integer, default=7)  # 0-10, 对应0.0-1.0
    top_p = Column(Integer, default=10)  # 0-10, 对应0.0-1.0
    create_time = Column(DateTime, default=datetime.utcnow, index=True)
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)


# Pydantic模型
class ChatSessionCreate(BaseModel):
    """创建聊天会话请求模型"""
    name: Optional[str] = "新对话"
    knowledge_id: Optional[str] = None
    model_provider: str = "oneapi"
    model_name: str = "gpt-3.5-turbo"


class ChatSessionUpdate(BaseModel):
    """更新聊天会话请求模型"""
    name: Optional[str] = None
    is_active: Optional[bool] = None


class ChatSessionResponse(BaseModel):
    """聊天会话响应模型"""
    id: str
    user_id: str
    name: str
    knowledge_id: Optional[str] = None
    model_provider: str
    model_name: str
    is_active: bool
    create_time: datetime
    update_time: datetime
    message_count: int = 0
    
    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    """创建聊天消息请求模型"""
    content: str
    role: str = "user"


class ChatMessageResponse(BaseModel):
    """聊天消息响应模型"""
    id: str
    session_id: str
    role: str
    content: str
    tokens_used: int
    model_response: Optional[str] = None
    message_metadata: Optional[dict] = None
    create_time: datetime
    
    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    """聊天请求模型"""
    session_id: Optional[str] = None
    message: str
    knowledge_id: Optional[str] = None
    model_provider: Optional[str] = None
    model_name: Optional[str] = None
    model_id: Optional[str] = None  # 添加模型ID字段
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    application_id: Optional[str] = None  # 对话界面绑定应用，用于 RAG 召回知识库
    file_list: Optional[List[Dict[str, Any]]] = None  # 上传文件列表 [{name, url, file_id}]


class ChatResponse(BaseModel):
    """聊天响应模型"""
    session_id: str
    message_id: str
    content: str
    tokens_used: int
    model_response: str


class ChatConfigCreate(BaseModel):
    """创建聊天配置请求模型"""
    default_model_provider: str = "oneapi"
    default_model_name: str = "gpt-3.5-turbo"
    max_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 1.0


class ChatConfigUpdate(BaseModel):
    """更新聊天配置请求模型"""
    default_model_provider: Optional[str] = None  # 默认 oneapi
    default_model_name: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None


class ChatConfigResponse(BaseModel):
    """聊天配置响应模型"""
    id: str
    user_id: str
    default_model_provider: str
    default_model_name: str
    max_tokens: int
    temperature: float
    top_p: float
    create_time: datetime
    update_time: datetime
    
    class Config:
        from_attributes = True 