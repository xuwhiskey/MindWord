"""
资源分享模型：应用/工具/模型/知识库分享到组工作空间或全局工作空间
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from apps.common.database.database import Base


class ResourceShare(Base):
    """资源分享表：记录资源被分享到哪个工作空间"""
    __tablename__ = "resource_share"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="ID")
    workspace_id = Column(String(64), ForeignKey("workspace.id", ondelete="CASCADE"), nullable=False, index=True, comment="工作空间ID（仅 group/global）")
    resource_type = Column(String(32), nullable=False, index=True, comment="资源类型：application/tool/knowledge/model")
    resource_id = Column(String(64), nullable=False, index=True, comment="资源ID")
    shared_by_user_id = Column(UUID(as_uuid=True), ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True, comment="分享者用户ID")
    create_time = Column(DateTime, default=datetime.utcnow, comment="创建时间")

    __table_args__ = (UniqueConstraint("workspace_id", "resource_type", "resource_id", name="uq_resource_share"),)
