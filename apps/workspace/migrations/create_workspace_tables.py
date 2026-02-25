"""
创建工作空间相关表的数据库迁移脚本
"""
import asyncio
from sqlalchemy import text
from apps.common.database.database import get_async_db


async def create_workspace_tables():
    """创建工作空间相关的数据库表"""
    async for db in get_async_db():
        try:
            # 检查是否已经初始化过
            result = await db.execute(text("SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'workspace';"))
            table_exists = result.scalar() > 0
            
            if table_exists:
                print("🔍 工作空间表已存在，跳过表创建")
            else:
                print("🔧 开始创建工作空间表...")
            
            # 创建工作空间表
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS workspace (
                    id VARCHAR(64) PRIMARY KEY,
                    name VARCHAR(128) NOT NULL,
                    description VARCHAR(512) DEFAULT '',
                    owner_id UUID NOT NULL REFERENCES "user"(id),
                    workspace_type VARCHAR(20) DEFAULT 'personal',
                    status VARCHAR(20) DEFAULT 'active',
                    meta JSONB DEFAULT '{}',
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            # 创建索引 - 分别执行每个索引创建语句
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_workspace_name ON workspace(name);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_workspace_status ON workspace(status);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_workspace_create_time ON workspace(create_time);"))
            
            # 创建工作空间成员表
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS workspace_member (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    workspace_id VARCHAR(64) NOT NULL REFERENCES workspace(id),
                    user_id UUID NOT NULL REFERENCES "user"(id),
                    role VARCHAR(50) DEFAULT 'USER',
                    join_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE,
                    meta JSONB DEFAULT '{}',
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(workspace_id, user_id)
                );
            """))
            
            # 创建索引 - 分别执行每个索引创建语句
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_workspace_member_workspace_id ON workspace_member(workspace_id);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_workspace_member_user_id ON workspace_member(user_id);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_workspace_member_is_active ON workspace_member(is_active);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_workspace_member_join_time ON workspace_member(join_time);"))

            if not table_exists:
                await db.commit()
                print("✅ 工作空间表创建成功")

            # 无论表是否已存在，都确保默认共享工作空间存在（仅当存在 admin 用户时插入）
            await db.execute(text("""
                INSERT INTO workspace (id, name, description, owner_id, workspace_type, status, meta, create_time, update_time)
                SELECT 'default', '共享工作空间', '系统默认共享工作空间，所有用户都可以访问', u.id, 'shared', 'active', '{}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                FROM "user" u
                WHERE u.username = 'admin' AND u.is_active = TRUE
                LIMIT 1
                ON CONFLICT (id) DO NOTHING
            """))
            await db.execute(text("""
                INSERT INTO workspace_member (id, workspace_id, user_id, role, join_time, is_active, meta, create_time, update_time)
                SELECT 
                    gen_random_uuid(),
                    'default',
                    u.id,
                    CASE 
                        WHEN u.username = 'admin' THEN 'OWNER'
                        ELSE 'USER'
                    END,
                    CURRENT_TIMESTAMP,
                    TRUE,
                    '{}',
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                FROM "user" u
                WHERE u.is_active = TRUE
                ON CONFLICT (workspace_id, user_id) DO NOTHING;
            """))
            await db.commit()
            print("✅ 默认工作空间已就绪")
            
        except Exception as e:
            print(f"❌ 创建工作空间表失败: {e}")
            await db.rollback()
            raise
        finally:
            await db.close()


if __name__ == "__main__":
    asyncio.run(create_workspace_tables()) 