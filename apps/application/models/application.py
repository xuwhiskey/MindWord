"""
应用模型
"""
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pydantic import BaseModel

from apps.common.database.database import Base


class ApplicationFolder(Base):
    """应用文件夹模型"""
    __tablename__ = "application_folder"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(64), nullable=False, index=True, comment="文件夹名称")
    desc = Column(String(200), nullable=True, comment="描述")
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=True, comment="用户ID")
    workspace_id = Column(String(64), nullable=False, default="default", index=True, comment="工作空间ID")
    parent_id = Column(UUID(as_uuid=True), ForeignKey("application_folder.id"), nullable=True, comment="父文件夹ID")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    children = relationship("ApplicationFolder", backref="parent", remote_side=[id])
    applications = relationship("Application", back_populates="folder")


class Application(Base):
    """应用模型"""
    __tablename__ = "application"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(64), nullable=False, default="default", index=True, comment="工作空间ID")
    folder_id = Column(UUID(as_uuid=True), ForeignKey("application_folder.id"), nullable=True, comment="文件夹ID")
    is_publish = Column(Boolean, default=False, comment="是否发布")
    name = Column(String(128), nullable=False, index=True, comment="应用名称")
    desc = Column(String(512), default="", comment="应用描述")
    prologue = Column(Text, default="", comment="开场白")
    dialogue_number = Column(Integer, default=0, comment="会话数量")
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=True, comment="用户ID")
    model_id = Column(String(64), nullable=True, comment="模型ID")
    knowledge_setting = Column(JSON, default=lambda: {
        'top_n': 3, 
        'similarity': 0.6, 
        'max_paragraph_char_number': 5000, 
        'search_mode': 'embedding',
        'no_references_setting': {
            'status': 'ai_questioning',
            'value': '{question}'
        }
    }, comment="数据集参数设置")
    model_setting = Column(JSON, default=lambda: {
        'prompt': '已知信息：\n{data}\n\n根据上述信息，请回答用户的问题。如果无法从中得到答案，请说 "根据已知信息无法回答该问题"。\n\n用户问题：{question}',
        'no_references_prompt': '{question}',
        'reasoning_content_start': '<think>',
        'reasoning_content_end': '</think>',
        'reasoning_content_enable': False,
    }, comment="模型参数相关设置")
    model_params_setting = Column(JSON, default=dict, comment="模型参数相关设置")
    tts_model_params_setting = Column(JSON, default=dict, comment="TTS模型参数相关设置")
    problem_optimization = Column(Boolean, default=False, comment="问题优化")
    icon = Column(String(256), default="./favicon.ico", comment="应用icon")
    work_flow = Column(JSON, default=dict, comment="工作流数据")
    type = Column(String(256), default="SIMPLE", comment="应用类型")
    problem_optimization_prompt = Column(Text, default="()里面是用户问题,根据上下文回答揣测用户问题({question}) 要求: 输出一个补全问题,并且放在<data></data>标签中", comment="问题优化提示词")
    tts_model_id = Column(String(64), nullable=True, comment="TTS模型ID")
    stt_model_id = Column(String(64), nullable=True, comment="STT模型ID")
    tts_model_enable = Column(Boolean, default=False, comment="语音合成模型是否启用")
    stt_model_enable = Column(Boolean, default=False, comment="语音识别模型是否启用")
    tts_type = Column(String(20), default="BROWSER", comment="语音播放类型")
    tts_autoplay = Column(Boolean, default=False, comment="自动播放")
    stt_autosend = Column(Boolean, default=False, comment="自动发送")
    clean_time = Column(Integer, default=180, comment="清理时间")
    publish_time = Column(DateTime, nullable=True, comment="发布时间")
    file_upload_enable = Column(Boolean, default=False, comment="文件上传是否启用")
    file_upload_setting = Column(JSON, default=dict, comment="文件上传相关设置")
    knowledge_id_list = Column(JSON, default=lambda: [], comment="关联的知识库ID列表")
    knowledge_list = Column(JSON, default=lambda: [], comment="关联的知识库详细信息列表")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    folder = relationship("ApplicationFolder", back_populates="applications")


# Pydantic模型
class ApplicationFolderCreate(BaseModel):
    """创建应用文件夹请求模型"""
    name: str
    desc: Optional[str] = None
    workspace_id: str = "default"
    parent_id: Optional[str] = None


class ApplicationFolderUpdate(BaseModel):
    """更新应用文件夹请求模型"""
    name: Optional[str] = None
    desc: Optional[str] = None
    parent_id: Optional[str] = None


class ApplicationFolderResponse(BaseModel):
    """应用文件夹响应模型"""
    id: str
    name: str
    desc: Optional[str] = None
    workspace_id: str
    parent_id: Optional[str] = None
    create_time: datetime
    update_time: datetime


class ApplicationCreate(BaseModel):
    """创建应用请求模型"""
    name: str
    desc: Optional[str] = ""
    prologue: Optional[str] = ""
    workspace_id: str = "default"
    type: str = "SIMPLE"
    model_id: Optional[str] = None
    folder_id: Optional[str] = None
    knowledge_setting: Optional[Dict[str, Any]] = None
    model_setting: Optional[Dict[str, Any]] = None
    work_flow: Optional[Dict[str, Any]] = None
    knowledge_id_list: Optional[List[str]] = []
    knowledge_list: Optional[List[Dict[str, Any]]] = []


class ApplicationUpdate(BaseModel):
    """更新应用请求模型"""
    name: Optional[str] = None
    desc: Optional[str] = None
    prologue: Optional[str] = None
    folder_id: Optional[str] = None
    type: Optional[str] = None
    model_id: Optional[str] = None
    knowledge_setting: Optional[Dict[str, Any]] = None
    model_setting: Optional[Dict[str, Any]] = None
    model_params_setting: Optional[Dict[str, Any]] = None
    dialogue_number: Optional[int] = None
    is_publish: Optional[bool] = None
    work_flow: Optional[Dict[str, Any]] = None
    knowledge_id_list: Optional[List[str]] = []
    knowledge_list: Optional[List[Dict[str, Any]]] = []
    stt_model_id: Optional[str] = None
    tts_model_id: Optional[str] = None
    stt_model_enable: Optional[bool] = None
    tts_model_enable: Optional[bool] = None
    tts_type: Optional[str] = None
    tts_autoplay: Optional[bool] = None
    stt_autosend: Optional[bool] = None
    problem_optimization: Optional[bool] = None
    problem_optimization_prompt: Optional[str] = None


class ApplicationResponse(BaseModel):
    """应用响应模型"""
    id: str
    name: str
    desc: Optional[str] = None
    prologue: Optional[str] = None
    folder_id: Optional[str] = None
    workspace_id: Optional[str] = None
    is_publish: Optional[bool] = None
    type: Optional[str] = None
    model_id: Optional[str] = None
    knowledge_setting: Optional[Dict[str, Any]] = None
    model_setting: Optional[Dict[str, Any]] = None
    dialogue_number: Optional[int] = None
    icon: Optional[str] = None
    knowledge_id_list: Optional[List[str]] = []
    knowledge_list: Optional[List[Dict[str, Any]]] = []
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None 