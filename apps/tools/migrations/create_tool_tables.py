"""
创建工具相关表的数据库迁移
"""
import asyncio
from sqlalchemy import text, create_engine
from sqlalchemy.orm import sessionmaker

from apps.common.config.settings import get_settings

async def create_tool_tables():
    """创建工具相关表"""
    settings = get_settings()
    database_url = settings.database_url
    
    print(f"🔍 从settings获取数据库URL: {database_url}")
    
    # 创建同步数据库引擎
    engine = create_engine(database_url, echo=True)
    
    try:
        with engine.begin() as conn:
            # 检查表是否已存在
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'tool_folder'
                );
            """))
            table_exists = result.scalar()
            
            if table_exists:
                print("✅ 工具文件夹表已存在，跳过创建")
                return
            
            print("🚀 开始创建工具文件夹表...")
            
            # 创建工具文件夹表
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS tool_folder (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name VARCHAR(64) NOT NULL,
                    desc VARCHAR(200),
                    user_id UUID NOT NULL REFERENCES "user"(id),
                    workspace_id VARCHAR(64) NOT NULL DEFAULT 'default',
                    parent_id UUID REFERENCES tool_folder(id),
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            # 创建索引
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_tool_folder_name ON tool_folder(name);
            """))
            
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_tool_folder_workspace_id ON tool_folder(workspace_id);
            """))
            
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_tool_folder_user_id ON tool_folder(user_id);
            """))
            
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_tool_folder_parent_id ON tool_folder(parent_id);
            """))
            
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_tool_folder_create_time ON tool_folder(create_time);
            """))
            
            # 插入默认文件夹
            conn.execute(text("""
                INSERT INTO tool_folder (id, name, desc, user_id, workspace_id, parent_id, create_time, update_time)
                VALUES (
                    'default',
                    '默认文件夹',
                    '系统默认工具文件夹',
                    (SELECT id FROM "user" WHERE username = 'admin' LIMIT 1),
                    'default',
                    NULL,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                )
                ON CONFLICT (id) DO NOTHING;
            """))
            
            print("✅ 工具文件夹表创建成功")
            
    except Exception as e:
        print(f"❌ 创建工具文件夹表失败: {e}")
        raise
    finally:
        engine.dispose()

if __name__ == "__main__":
    asyncio.run(create_tool_tables()) 