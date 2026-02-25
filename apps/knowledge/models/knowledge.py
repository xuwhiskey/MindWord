"""
知识库模型
"""
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, JSON, ForeignKey, Float, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pydantic import BaseModel

from apps.common.database.database import Base


class KnowledgeType(int, Enum):
    BASE = 0  # 通用类型
    WEB = 1   # web站点类型
    LARK = 2  # 飞书类型
    YUQUE = 3 # 语雀类型


class TaskType(int, Enum):
    EMBEDDING = 1        # 向量
    GENERATE_PROBLEM = 2 # 生成问题
    SYNC = 3             # 同步


class State(str, Enum):
    PENDING = '0'    # 等待
    STARTED = '1'    # 执行中
    SUCCESS = '2'    # 成功
    FAILURE = '3'    # 失败
    REVOKE = '4'     # 取消任务
    REVOKED = '5'    # 取消成功
    IGNORED = 'n'    # 忽略


class KnowledgeScope(str, Enum):
    SHARED = "SHARED"      # 共享
    WORKSPACE = "WORKSPACE" # 工作空间可用


class HitHandlingMethod(str, Enum):
    optimization = 'optimization'      # 模型优化
    directly_return = 'directly_return' # 直接返回


class KnowledgeFolder(Base):
    """知识库文件夹模型"""
    __tablename__ = "knowledge_folder"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(64), nullable=False, index=True, comment="文件夹名称")
    description = Column(String(200), nullable=True, comment="描述")
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=True, comment="用户ID")
    workspace_id = Column(String(64), nullable=False, default="default", index=True, comment="工作空间ID")
    parent_id = Column(UUID(as_uuid=True), ForeignKey("knowledge_folder.id"), nullable=True, comment="父文件夹ID")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    children = relationship("KnowledgeFolder", backref="parent", remote_side=[id])
    knowledge_bases = relationship("Knowledge", back_populates="folder")


class Knowledge(Base):
    """知识库模型"""
    __tablename__ = "knowledge"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(64), nullable=False, default="default", index=True, comment="工作空间ID")
    folder_id = Column(UUID(as_uuid=True), ForeignKey("knowledge_folder.id"), nullable=False, comment="文件夹ID")
    name = Column(String(128), nullable=False, index=True, comment="知识库名称")
    description = Column(String(512), default="", comment="知识库描述")
    type = Column(Integer, default=KnowledgeType.BASE, comment="知识库类型")
    scope = Column(String(20), default=KnowledgeScope.WORKSPACE, comment="知识库范围")
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=True, comment="用户ID")
    model_id = Column(String(64), nullable=True, comment="模型ID")
    embedding_model_id = Column(String(64), nullable=True, comment="向量模型ID")
    status = Column(String(20), default="", comment="任务状态")
    status_meta = Column(JSON, default=dict, comment="状态元数据")
    hit_handling_method = Column(String(20), default=HitHandlingMethod.optimization, comment="命中处理方法")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    folder = relationship("KnowledgeFolder", back_populates="knowledge_bases")
    documents = relationship("Document", back_populates="knowledge")


class Document(Base):
    """文档模型"""
    __tablename__ = "document"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    knowledge_id = Column(UUID(as_uuid=True), ForeignKey("knowledge.id"), nullable=False, comment="知识库ID")
    name = Column(String(128), nullable=False, index=True, comment="文档名称")
    description = Column(String(512), default="", comment="文档描述")
    type = Column(String(20), default="", comment="文档类型")
    status = Column(String(20), default="", comment="任务状态")
    is_active = Column(Boolean, default=True, comment="是否启用")
    status_meta = Column(JSON, default=dict, comment="状态元数据")
    source_file = Column(String(256), nullable=True, comment="源文件路径")
    source_file_hash = Column(String(64), nullable=True, comment="源文件哈希")
    source_file_size = Column(Integer, default=0, comment="源文件大小")
    source_file_type = Column(String(100), nullable=True, comment="源文件类型")
    source_file_url = Column(String(512), nullable=True, comment="源文件URL")
    source_file_meta = Column(JSON, default=dict, comment="源文件元数据")
    source_file_content = Column(LargeBinary, nullable=True, comment="源文件二进制内容")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    knowledge = relationship("Knowledge", back_populates="documents")
    paragraphs = relationship("Paragraph", back_populates="document")


class Paragraph(Base):
    """段落模型"""
    __tablename__ = "paragraph"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("document.id"), nullable=False, comment="文档ID")
    content = Column(Text, nullable=False, comment="段落内容")
    content_hash = Column(String(64), nullable=True, comment="内容哈希")
    content_length = Column(Integer, default=0, comment="内容长度")
    position = Column(Integer, default=0, comment="段落位置")
    status = Column(String(20), default="", comment="任务状态")
    status_meta = Column(JSON, default=dict, comment="状态元数据")
    is_active = Column(Boolean, default=True, comment="是否启用")
    embedding = Column(JSON, nullable=True, comment="向量嵌入")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    document = relationship("Document", back_populates="paragraphs")


# Pydantic模型
class KnowledgeFolderCreate(BaseModel):
    """创建知识库文件夹请求模型"""
    name: str
    desc: Optional[str] = None
    workspace_id: str = "default"
    parent_id: Optional[str] = None


class KnowledgeFolderUpdate(BaseModel):
    """更新知识库文件夹请求模型"""
    name: Optional[str] = None
    desc: Optional[str] = None
    parent_id: Optional[str] = None


class KnowledgeFolderResponse(BaseModel):
    """知识库文件夹响应模型"""
    id: str
    name: str
    desc: Optional[str] = None
    workspace_id: str
    parent_id: Optional[str] = None
    create_time: datetime
    update_time: datetime


class KnowledgeCreate(BaseModel):
    """创建知识库请求模型"""
    name: str
    description: Optional[str] = ""
    type: int = KnowledgeType.BASE
    scope: str = KnowledgeScope.WORKSPACE
    folder_id: str = "default"
    workspace_id: str = "default"
    model_id: Optional[str] = None
    embedding_model_id: Optional[str] = None
    hit_handling_method: str = HitHandlingMethod.optimization
    # 网页知识库特有字段
    source_url: Optional[str] = None
    selector: Optional[str] = None


class KnowledgeUpdate(BaseModel):
    """更新知识库请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    type: Optional[int] = None
    scope: Optional[str] = None
    folder_id: Optional[str] = None
    model_id: Optional[str] = None
    embedding_model_id: Optional[str] = None
    hit_handling_method: Optional[str] = None


class KnowledgeResponse(BaseModel):
    """知识库响应模型"""
    id: str
    name: str
    description: str
    type: int
    scope: str
    folder_id: str
    workspace_id: str
    model_id: Optional[str] = None
    embedding_model_id: Optional[str] = None
    status: str
    status_meta: Dict[str, Any]
    hit_handling_method: str
    create_time: datetime
    update_time: datetime


class DocumentCreate(BaseModel):
    """创建文档请求模型"""
    name: str
    description: Optional[str] = ""
    type: str = ""
    knowledge_id: str
    source_file: Optional[str] = None
    source_file_url: Optional[str] = None


class DocumentUpdate(BaseModel):
    """更新文档请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    type: Optional[str] = None
    is_active: Optional[bool] = None


class DocumentResponse(BaseModel):
    """文档响应模型"""
    id: str
    name: str
    description: str
    type: str
    knowledge_id: str
    status: str
    is_active: bool
    status_meta: Dict[str, Any]
    source_file: Optional[str] = None
    source_file_hash: Optional[str] = None
    source_file_size: int
    source_file_type: Optional[str] = None
    source_file_url: Optional[str] = None
    source_file_meta: Dict[str, Any]
    create_time: datetime
    update_time: datetime


class ParagraphCreate(BaseModel):
    """创建段落请求模型"""
    content: str
    document_id: str
    position: int = 0


class ParagraphUpdate(BaseModel):
    """更新段落请求模型"""
    content: Optional[str] = None
    position: Optional[int] = None


class ParagraphResponse(BaseModel):
    """段落响应模型"""
    id: str
    content: str
    content_hash: Optional[str] = None
    content_length: int
    position: int
    document_id: str
    status: str
    status_meta: Dict[str, Any]
    embedding: Optional[Dict[str, Any]] = None
    create_time: datetime
    update_time: datetime