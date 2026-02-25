"""
License 数据库模型
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from apps.common.database.database import Base


class License(Base):
    __tablename__ = "license"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    license_key = Column(Text, nullable=False)
    edition = Column(String(16), nullable=False, default="CE")
    licensee = Column(String(256), default="")
    issued_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    is_valid = Column(Boolean, default=False)
    activated_at = Column(DateTime, default=datetime.utcnow)
    activated_by = Column(UUID(as_uuid=True), nullable=True)
