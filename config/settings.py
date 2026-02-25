"""
MindWord 配置管理
"""
import os
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""
    
    # 基础配置
    DEBUG: bool = Field(default=True, env="DEBUG")
    SECRET_KEY: str = Field(default="your-secret-key-here", env="SECRET_KEY")
    API_HOST: str = Field(default="0.0.0.0", env="API_HOST")
    API_PORT: int = Field(default=8000, env="API_PORT")
    
    # 日志配置
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_FILE: str = Field(default="logs/app.log", env="LOG_FILE")
    
    # 文件上传配置
    UPLOAD_DIR: str = Field(default="uploads", env="UPLOAD_DIR")
    MAX_FILE_SIZE: int = Field(default=104857600, env="MAX_FILE_SIZE")
    
    # 会话配置
    SESSION_TIMEOUT: int = Field(default=3600, env="SESSION_TIMEOUT")
    
    # 管理路径配置
    ADMIN_PATH: str = Field(default="/admin", env="ADMIN_PATH")
    CHAT_PATH: str = Field(default="/chat", env="CHAT_PATH")
    
    # 数据库配置
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgrespwd@127.0.0.1:5433/db-default",
        env="DATABASE_URL"
    )
    DB_HOST: str = Field(default="127.0.0.1", env="DB_HOST")
    DB_PORT: str = Field(default="5433", env="DB_PORT")
    DB_USER: str = Field(default="postgres", env="DB_USER")
    DB_PASSWORD: str = Field(default="postgrespwd", env="DB_PASSWORD")
    DB_NAME: str = Field(default="db-default", env="DB_NAME")
    USE_MOCK_DATABASE: bool = Field(default=False, env="USE_MOCK_DATABASE")
    
    # Redis配置
    REDIS_URL: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    
    # CORS配置
    CORS_ORIGINS: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://localhost:8080", 
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8080",
            "http://127.0.0.1:5173",
            "*"  # 开发环境允许所有来源
        ],
        env="CORS_ORIGINS"
    )
    
    # 文件路径配置
    STATIC_FILES_PATH: str = Field(default="ui/dist", env="STATIC_FILES_PATH")
    ADMIN_APP_PATH: str = Field(default="ui/dist/admin", env="ADMIN_APP_PATH")
    CHAT_APP_PATH: str = Field(default="ui/dist/chat", env="CHAT_APP_PATH")
    
    # 默认用户配置
    DEFAULT_ADMIN_USERNAME: str = Field(default="admin", env="DEFAULT_ADMIN_USERNAME")
    DEFAULT_ADMIN_PASSWORD: str = Field(default="MindWord@123", env="DEFAULT_ADMIN_PASSWORD")
    DEFAULT_ADMIN_EMAIL: str = Field(default="admin@mindword.com", env="DEFAULT_ADMIN_EMAIL")
    
    # 应用配置
    APP_TITLE: str = Field(default="MindWord API", env="APP_TITLE")
    APP_DESCRIPTION: str = Field(default="MindWord知识库管理系统API", env="APP_DESCRIPTION")
    APP_VERSION: str = Field(default="2.0.0", env="APP_VERSION")
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


# 创建全局配置实例
settings = Settings()


def get_database_url() -> str:
    """获取数据库URL"""
    if settings.USE_MOCK_DATABASE:
        return "sqlite:///./mock.db"
    
    # 如果提供了完整的DATABASE_URL，直接使用
    if settings.DATABASE_URL and not settings.DATABASE_URL.startswith("postgresql://"):
        return settings.DATABASE_URL
    
    # 否则从组件构建
    return f"postgresql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"


def get_cors_origins() -> List[str]:
    """获取CORS允许的源"""
    if "*" in settings.CORS_ORIGINS:
        return ["*"]
    return settings.CORS_ORIGINS


def print_config_summary():
    """打印配置摘要"""
    print("🔧 MindWord 配置摘要:")
    print(f"  📍 服务器地址: {settings.API_HOST}:{settings.API_PORT}")
    print(f"  🐛 调试模式: {settings.DEBUG}")
    print(f"  🗄️  数据库: {get_database_url()}")
    print(f"  🔄 模拟数据库: {settings.USE_MOCK_DATABASE}")
    print(f"  🔐 默认管理员: {settings.DEFAULT_ADMIN_USERNAME}")
    print("=" * 50) 