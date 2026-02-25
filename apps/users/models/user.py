"""
用户模型
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from pydantic import BaseModel, EmailStr, field_validator, model_validator

from apps.common.database.database import Base


class User(Base):
    """用户数据库模型"""
    __tablename__ = "user"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=True, index=True)
    phone = Column(String(20), default="", index=True)
    nick_name = Column(String(150), unique=True, index=True)
    username = Column(String(150), unique=True, index=True)
    password = Column(String(150))
    role = Column(Text)  # 使用Text类型存储JSON格式的角色列表
    source = Column(String(10), default="LOCAL", index=True)
    is_active = Column(Boolean, default=True, index=True)
    language = Column(String(10), nullable=True, default=None)
    create_time = Column(DateTime, default=datetime.utcnow, index=True)
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)


class UserCreate(BaseModel):
    """创建用户请求模型"""
    email: EmailStr
    username: str
    password: str
    nick_name: str
    phone: str = ""
    role: list = ["USER"]  # 默认为用户角色列表
    language: str = "zh"


class UserUpdate(BaseModel):
    """更新用户请求模型"""
    email: Optional[EmailStr] = None
    nick_name: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[list] = None  # 支持角色列表
    password: Optional[str] = None  # 支持密码更新
    is_active: Optional[bool] = None
    language: Optional[str] = None


class UserResponse(BaseModel):
    """用户响应模型"""
    id: str
    email: str = None
    username: str
    nick_name: str
    phone: str = ""
    role: list  # 角色列表
    is_active: bool
    language: str = None
    create_time: datetime
    update_time: datetime
    
    @field_validator('id', mode='before')
    @classmethod
    def validate_id(cls, v):
        """确保ID是字符串格式"""
        if isinstance(v, uuid.UUID):
            return str(v)
        return v
    
    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    """登录请求模型"""
    username: str
    password: str
    captcha: str


class LoginResponse(BaseModel):
    """登录响应模型"""
    code: int
    message: str
    data: dict


class CaptchaResponse(BaseModel):
    """验证码响应模型"""
    captcha: str 