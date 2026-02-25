"""飞书集成 — 数据模型"""

from typing import Optional
from pydantic import BaseModel


class FeishuAppConfig(BaseModel):
    """飞书应用配置"""
    app_id: str
    app_secret: str
    encrypt_key: Optional[str] = None
    verification_token: Optional[str] = None


class FeishuSendRequest(BaseModel):
    """发送消息请求"""
    receive_id: str
    receive_id_type: str = "chat_id"  # chat_id | open_id | user_id
    msg_type: str = "text"            # text | post | interactive
    content: str                      # JSON 字符串


class FeishuWebhookEvent(BaseModel):
    """Webhook 事件基础结构"""
    schema_: Optional[str] = None
    header: Optional[dict] = None
    event: Optional[dict] = None
    # URL Verification
    challenge: Optional[str] = None
    token: Optional[str] = None
    type: Optional[str] = None
