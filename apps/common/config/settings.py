"""
FastAPI配置管理
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置"""
    
    # 基础配置
    app_name: str = "MindWord"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")
    
    # 服务器配置
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    
    # 数据库配置
    database_url: str = Field(
        default="postgresql://postgres:postgrespwd@127.0.0.1:5433/db-default",
        env="DATABASE_URL"
    )
    
    # 数据库连接配置
    db_host: str = Field(default="127.0.0.1", env="DB_HOST")
    db_port: int = Field(default=5433, env="DB_PORT")
    db_user: str = Field(default="postgres", env="DB_USER")
    db_password: str = Field(default="postgrespwd", env="DB_PASSWORD")
    db_name: str = Field(default="db-default", env="DB_NAME")
    
    # 开发环境配置
    use_mock_database: bool = Field(
        default=True,  # 默认使用模拟数据库
        env="USE_MOCK_DATABASE"
    )
    
    # Redis配置
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        env="REDIS_URL"
    )
    
    # JWT配置
    secret_key: str = Field(
        default="your-secret-key-here",
        env="SECRET_KEY"
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # 文件上传配置
    upload_dir: str = "uploads"
    max_file_size: int = 100 * 1024 * 1024  # 100MB
    
    # 日志配置
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # Sandbox 配置
    sandbox_enabled: bool = Field(default=True, env="SANDBOX_ENABLED")
    sandbox_docker_image: str = Field(default="python:3.11-slim", env="SANDBOX_DOCKER_IMAGE")
    sandbox_memory_limit: str = Field(default="256m", env="SANDBOX_MEMORY_LIMIT")
    sandbox_cpu_limit: str = Field(default="1.0", env="SANDBOX_CPU_LIMIT")
    sandbox_timeout: int = Field(default=30, env="SANDBOX_TIMEOUT")
    sandbox_network_enabled: bool = Field(default=True, env="SANDBOX_NETWORK_ENABLED")

    # 跨域配置
    cors_origins: list = ["*"]
    
    # 会话配置
    session_timeout: int = 3600  # 1小时
    
    # 管理路径配置
    admin_path: str = "/admin"
    chat_path: str = "/chat"
    
    # One-API 统一模型网关配置（除 Ollama 外的模型均通过 One-API 调用）
    one_api_base_url: str = Field(
        default="http://one-api:3000",
        env="ONE_API_BASE_URL",
        description="One-API 服务地址，Docker 内默认 http://one-api:3000，本地开发用 http://localhost:3005"
    )
    one_api_api_key: str = Field(
        default="",
        env="ONE_API_API_KEY",
        description="One-API API Key（可选，创建 One-API 模型时可单独配置）"
    )
    
    
    class Config:
        env_file = [".env", "env.local", "env.development"]  # 支持多个环境文件
        case_sensitive = False
        extra = "allow"  # 允许额外的字段


# 全局设置实例
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """获取设置实例"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings 