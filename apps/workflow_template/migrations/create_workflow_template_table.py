"""
创建工作流模板表
"""
import asyncio
from sqlalchemy import text
from apps.common.database.database import get_async_db


async def create_workflow_template_table():
    """创建工作流模板表"""
    async for db in get_async_db():
        try:
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS workflow_template (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name VARCHAR(128) NOT NULL,
                    description TEXT DEFAULT '',
                    workflow_data JSONB NOT NULL,
                    user_id UUID,
                    is_builtin BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            await db.commit()
            print("✅ 工作流模板表创建成功")
        except Exception as e:
            print(f"❌ 创建工作流模板表失败: {e}")
            await db.rollback()
            raise
        finally:
            await db.close()
        break


if __name__ == "__main__":
    asyncio.run(create_workflow_template_table())
