"""
创建 license 表
"""
import asyncio
from sqlalchemy import text
from apps.common.database.database import get_async_db


async def create_license_table():
    """创建 license 授权表（单行设计）"""
    async for db in get_async_db():
        try:
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS license (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    license_key TEXT NOT NULL,
                    edition VARCHAR(16) NOT NULL DEFAULT 'CE',
                    licensee VARCHAR(256) DEFAULT '',
                    issued_at TIMESTAMP,
                    expires_at TIMESTAMP,
                    is_valid BOOLEAN DEFAULT FALSE,
                    activated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    activated_by UUID
                );
            """))
            await db.commit()
            print("✅ License 表创建成功")
        except Exception as e:
            print(f"❌ 创建 License 表失败: {e}")
            await db.rollback()
            raise
        finally:
            await db.close()
        break


if __name__ == "__main__":
    asyncio.run(create_license_table())
