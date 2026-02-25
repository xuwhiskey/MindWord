"""
创建长期记忆表的数据库迁移
"""
import asyncio
from sqlalchemy import text, create_engine

from apps.common.config.settings import get_settings


async def create_memory_tables():
    """创建长期记忆表"""
    settings = get_settings()
    database_url = settings.database_url

    engine = create_engine(database_url, echo=False)

    try:
        with engine.begin() as conn:
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_name = 'long_term_memory'
                );
            """))
            table_exists = result.scalar()

            if not table_exists:
                print("🚀 开始创建长期记忆表...")

                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS long_term_memory (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        chat_id VARCHAR(128) NOT NULL,
                        node_id VARCHAR(128) NOT NULL,
                        memory_point INTEGER NOT NULL DEFAULT 0,
                        summary TEXT,
                        full_content TEXT NOT NULL DEFAULT '',
                        char_count INTEGER NOT NULL DEFAULT 0,
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """))

                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_ltm_chat_id ON long_term_memory(chat_id);
                """))
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_ltm_chat_node ON long_term_memory(chat_id, node_id);
                """))
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_ltm_chat_node_point ON long_term_memory(chat_id, node_id, memory_point);
                """))
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_ltm_create_time ON long_term_memory(create_time);
                """))

                print("✅ 长期记忆表创建成功")
            else:
                print("✅ 长期记忆表已存在，跳过创建")

    except Exception as e:
        print(f"❌ 创建长期记忆表失败: {e}")
        raise
    finally:
        engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_memory_tables())
