"""
长期记忆数据模型
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID

from apps.common.database.database import Base


class LongTermMemory(Base):
    """长期记忆数据库模型"""
    __tablename__ = "long_term_memory"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chat_id = Column(String(128), nullable=False, index=True)
    node_id = Column(String(128), nullable=False)
    memory_point = Column(Integer, nullable=False, default=0)
    summary = Column(Text, nullable=True)
    full_content = Column(Text, nullable=False, default="")
    char_count = Column(Integer, nullable=False, default=0)
    create_time = Column(DateTime, default=datetime.utcnow, index=True)
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("idx_ltm_chat_node", "chat_id", "node_id"),
        Index("idx_ltm_chat_node_point", "chat_id", "node_id", "memory_point"),
    )
