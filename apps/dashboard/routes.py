"""
主控制台 / 仪表盘路由（统计数据等）
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import APIRouter

from apps.common.database.database import get_async_db

router = APIRouter(prefix="/dashboard", tags=["仪表盘"])


async def _get_application_count(db: AsyncSession) -> int:
    try:
        from apps.application.models.application import Application
        result = await db.execute(select(func.count(Application.id)))
        return result.scalar() or 0
    except Exception:
        return 0


async def _get_knowledge_count(db: AsyncSession) -> int:
    try:
        from apps.knowledge.models.knowledge import Knowledge
        result = await db.execute(select(func.count(Knowledge.id)))
        return result.scalar() or 0
    except Exception:
        return 0


async def _get_tool_count(db: AsyncSession) -> int:
    try:
        from apps.tools.models.tool import Tool
        result = await db.execute(select(func.count(Tool.id)))
        return result.scalar() or 0
    except Exception:
        return 0


async def _get_model_count(db: AsyncSession) -> int:
    try:
        from apps.models_provider.models.model import Model
        result = await db.execute(select(func.count(Model.id)))
        return result.scalar() or 0
    except Exception:
        return 0


async def _get_document_count(db: AsyncSession) -> int:
    try:
        from apps.knowledge.models.knowledge import Document
        result = await db.execute(select(func.count(Document.id)))
        return result.scalar() or 0
    except Exception:
        return 0


async def _get_chat_count(db: AsyncSession) -> int:
    try:
        from apps.chat.models.chat import ChatSession
        result = await db.execute(select(func.count(ChatSession.id)))
        return result.scalar() or 0
    except Exception:
        return 0


@router.get("/statistics")
async def get_dashboard_statistics():
    """获取主控制台统计数据"""
    try:
        async for db in get_async_db():
            try:
                application_count = await _get_application_count(db)
                knowledge_count = await _get_knowledge_count(db)
                tool_count = await _get_tool_count(db)
                model_count = await _get_model_count(db)
                document_count = await _get_document_count(db)
                chat_count = await _get_chat_count(db)
                break
            except Exception as e:
                print(f"❌ 查询统计数据失败: {e}")
                application_count = knowledge_count = tool_count = 0
                model_count = document_count = chat_count = 0
                break

        return {
            "code": 200,
            "message": "success",
            "data": {
                "application_count": application_count,
                "knowledge_count": knowledge_count,
                "tool_count": tool_count,
                "model_count": model_count,
                "document_count": document_count,
                "chat_count": chat_count,
            },
        }
    except Exception as e:
        print(f"❌ 主控制台统计数据API错误: {e}")
        return {
            "code": 500,
            "message": f"获取统计数据失败: {str(e)}",
            "data": None,
        }
