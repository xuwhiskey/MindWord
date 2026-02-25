"""
创建应用相关表的数据库迁移
"""
import asyncio
from sqlalchemy import text, create_engine
from sqlalchemy.orm import sessionmaker

from apps.common.config.settings import get_settings

async def create_application_tables():
    """创建应用相关表"""
    settings = get_settings()
    database_url = settings.database_url
    
    print(f"🔍 从settings获取数据库URL: {database_url}")
    
    # 创建同步数据库引擎
    engine = create_engine(database_url, echo=True)
    
    try:
        with engine.begin() as conn:
            # 检查应用文件夹表是否已存在
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'application_folder'
                );
            """))
            folder_table_exists = result.scalar()
            
            if not folder_table_exists:
                print("🚀 开始创建应用文件夹表...")
                
                # 创建应用文件夹表
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS application_folder (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        name VARCHAR(64) NOT NULL,
                        desc VARCHAR(200),
                        user_id UUID REFERENCES "user"(id),
                        workspace_id VARCHAR(64) NOT NULL DEFAULT 'default',
                        parent_id UUID REFERENCES application_folder(id),
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """))
                
                # 创建索引
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_folder_name ON application_folder(name);
                """))
                
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_folder_workspace_id ON application_folder(workspace_id);
                """))
                
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_folder_user_id ON application_folder(user_id);
                """))
                
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_folder_parent_id ON application_folder(parent_id);
                """))
                
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_folder_create_time ON application_folder(create_time);
                """))
                
                # 插入默认文件夹
                conn.execute(text("""
                    INSERT INTO application_folder (id, name, desc, user_id, workspace_id, parent_id, create_time, update_time)
                    VALUES (
                        gen_random_uuid(),
                        '默认文件夹',
                        '系统默认应用文件夹',
                        (SELECT id FROM "user" WHERE username = 'admin' LIMIT 1),
                        'default',
                        NULL,
                        CURRENT_TIMESTAMP,
                        CURRENT_TIMESTAMP
                    )
                    ON CONFLICT (name) DO NOTHING;
                """))
                
                # 获取默认文件夹的UUID
                result = conn.execute(text("""
                    SELECT id FROM application_folder WHERE name = '默认文件夹' LIMIT 1;
                """))
                default_folder_id = result.scalar()
                
                # 创建应用表时使用正确的folder_id类型
                if default_folder_id:
                    print(f"✅ 默认文件夹ID: {default_folder_id}")
                else:
                    print("❌ 无法获取默认文件夹ID")
                
                print("✅ 应用文件夹表创建成功")
            else:
                print("✅ 应用文件夹表已存在，跳过创建")
            
            # 检查应用表是否已存在
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'application'
                );
            """))
            app_table_exists = result.scalar()
            
            if not app_table_exists:
                print("🚀 开始创建应用表...")
                
                # 创建应用表
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS application (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        workspace_id VARCHAR(64) NOT NULL DEFAULT 'default',
                        folder_id UUID REFERENCES application_folder(id),
                        is_publish BOOLEAN DEFAULT FALSE,
                        name VARCHAR(128) NOT NULL,
                        desc VARCHAR(512) DEFAULT '',
                        prologue TEXT DEFAULT '',
                        dialogue_number INTEGER DEFAULT 0,
                        user_id UUID REFERENCES "user"(id),
                        model_id VARCHAR(64),
                        knowledge_setting JSONB DEFAULT '{}',
                        model_setting JSONB DEFAULT '{}',
                        model_params_setting JSONB DEFAULT '{}',
                        tts_model_params_setting JSONB DEFAULT '{}',
                        problem_optimization BOOLEAN DEFAULT FALSE,
                        icon VARCHAR(256) DEFAULT './favicon.ico',
                        work_flow JSONB DEFAULT '{}',
                        type VARCHAR(256) DEFAULT 'SIMPLE',
                        problem_optimization_prompt TEXT DEFAULT '()里面是用户问题,根据上下文回答揣测用户问题({question}) 要求: 输出一个补全问题,并且放在<data></data>标签中',
                        tts_model_id VARCHAR(64),
                        stt_model_id VARCHAR(64),
                        tts_model_enable BOOLEAN DEFAULT FALSE,
                        stt_model_enable BOOLEAN DEFAULT FALSE,
                        tts_type VARCHAR(20) DEFAULT 'BROWSER',
                        tts_autoplay BOOLEAN DEFAULT FALSE,
                        stt_autosend BOOLEAN DEFAULT FALSE,
                        clean_time INTEGER DEFAULT 180,
                        publish_time TIMESTAMP,
                        file_upload_enable BOOLEAN DEFAULT FALSE,
                        file_upload_setting JSONB DEFAULT '{}',
                        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """))
                
                # 创建索引
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_workspace_id ON application(workspace_id);
                """))
                
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_name ON application(name);
                """))
                
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_folder_id ON application(folder_id);
                """))
                
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_user_id ON application(user_id);
                """))
                
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_application_create_time ON application(create_time);
                """))
                
                print("✅ 应用表创建成功")
            else:
                print("✅ 应用表已存在，跳过创建")
            
    except Exception as e:
        print(f"❌ 创建应用相关表失败: {e}")
        raise
    finally:
        engine.dispose()

if __name__ == "__main__":
    asyncio.run(create_application_tables()) 