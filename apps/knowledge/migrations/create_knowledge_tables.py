"""
创建知识库相关表的数据库迁移
"""
import asyncio
from sqlalchemy import text, create_engine
from sqlalchemy.orm import sessionmaker

from apps.common.config.settings import get_settings

async def create_default_data(conn):
    """创建默认数据"""
    try:
        # 插入默认文件夹
        conn.execute(text("""
            INSERT INTO knowledge_folder (id, name, description, user_id, workspace_id, parent_id, create_time, update_time)
            VALUES (
                gen_random_uuid(),
                '默认文件夹',
                '系统默认知识库文件夹',
                (SELECT id FROM "user" WHERE username = 'admin' LIMIT 1),
                'default',
                NULL,
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP
            );
        """))
        
        # 获取刚插入的文件夹ID
        folder_result = conn.execute(text("SELECT id FROM knowledge_folder WHERE name = '默认文件夹' LIMIT 1;"))
        folder_id = folder_result.scalar()
        
        if folder_id:
            print(f"📁 默认文件夹创建成功，ID: {folder_id}")
            
            # 插入默认知识库
            conn.execute(text("""
                INSERT INTO knowledge (id, workspace_id, folder_id, name, description, type, scope, user_id, embedding_model_id, hit_handling_method, create_time, update_time)
                VALUES (
                    gen_random_uuid(),
                    'default',
                    :folder_id,
                    '默认知识库',
                    '系统默认知识库',
                    0,
                    'WORKSPACE',
                    (SELECT id FROM "user" WHERE username = 'admin' LIMIT 1),
                    'text-embedding-ada-002',
                    'optimization',
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                );
            """), {"folder_id": folder_id})
            
            # 获取刚插入的知识库ID
            knowledge_result = conn.execute(text("SELECT id FROM knowledge WHERE name = '默认知识库' LIMIT 1;"))
            knowledge_id = knowledge_result.scalar()
            
            if knowledge_id:
                print(f"📚 默认知识库创建成功，ID: {knowledge_id}")
                
                # 插入默认Milvus集合配置
                conn.execute(text("""
                    INSERT INTO milvus_collection (knowledge_id, collection_name, embedding_dim, index_type, metric_type, status, config, create_time, update_time)
                    VALUES (
                        :knowledge_id,
                        'knowledge_default',
                        1536,
                        'IVF_FLAT',
                        'COSINE',
                        'active',
                        '{"nlist": 1024, "metric_type": "COSINE"}',
                        CURRENT_TIMESTAMP,
                        CURRENT_TIMESTAMP
                    );
                """), {"knowledge_id": knowledge_id})
                
                print(f"🔢 默认Milvus集合配置创建成功")
            else:
                print("⚠️ 默认知识库创建失败")
        else:
            print("⚠️ 默认文件夹创建失败")
    except Exception as e:
        print(f"❌ 创建默认数据失败: {e}")
        raise

async def create_knowledge_tables():
    """创建知识库相关表"""
    settings = get_settings()
    database_url = settings.database_url
    
    print(f"🔍 从settings获取数据库URL: {database_url}")
    
    # 创建同步数据库引擎
    engine = create_engine(database_url, echo=True)
    
    try:
        with engine.begin() as conn:
            print("🚀 开始检查知识库相关表...")

            # -1. 兼容旧版本：扩展各表 status 字段长度到 VARCHAR(20)，避免 \"vectorizing\" 等状态写入失败
            try:
                conn.execute(text("ALTER TABLE knowledge  ALTER COLUMN status TYPE VARCHAR(20);"))
                conn.execute(text("ALTER TABLE document   ALTER COLUMN status TYPE VARCHAR(20);"))
                conn.execute(text("ALTER TABLE paragraph  ALTER COLUMN status TYPE VARCHAR(20);"))
                print("✅ 已将 knowledge/document/paragraph 的 status 字段扩展为 VARCHAR(20)")
            except Exception as e:
                print(f"⚠️ 扩展 status 字段长度时出错（可忽略，可能已是 VARCHAR(20)）: {e}")
            
            # 0. 检查表是否已存在且结构正确
            tables_to_check = [
                'knowledge_folder',
                'knowledge',
                'document',
                'paragraph',
                'milvus_collection',
                'vector_embedding'
            ]
            
            all_tables_exist = True
            for table in tables_to_check:
                try:
                    result = conn.execute(text(f"""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_schema = 'public' 
                            AND table_name = '{table}'
                        );
                    """))
                    table_exists = result.scalar()
                    
                    if table_exists:
                        print(f"✅ 表 {table} 已存在")
                    else:
                        print(f"❌ 表 {table} 不存在")
                        all_tables_exist = False
                except Exception as e:
                    print(f"⚠️ 检查表 {table} 时出错: {e}")
                    all_tables_exist = False
            
            # 如果所有表都存在，先补全可能缺失的字段（如 document.is_active）
            if all_tables_exist:
                print("🔍 检查并补全表结构缺失字段...")
                try:
                    # 文档表缺少 is_active 时补加
                    result = conn.execute(text("""
                        SELECT column_name FROM information_schema.columns
                        WHERE table_schema = 'public' AND table_name = 'document' AND column_name = 'is_active'
                    """))
                    if not result.scalar():
                        print("📄 文档表缺少 is_active 字段，正在添加...")
                        conn.execute(text("ALTER TABLE document ADD COLUMN is_active BOOLEAN DEFAULT TRUE;"))
                        print("✅ 已添加 document.is_active")
                    # 段落表缺少 is_active 时补加（一般已有，兼容旧库）
                    result = conn.execute(text("""
                        SELECT column_name FROM information_schema.columns
                        WHERE table_schema = 'public' AND table_name = 'paragraph' AND column_name = 'is_active'
                    """))
                    if not result.scalar():
                        print("📝 段落表缺少 is_active 字段，正在添加...")
                        conn.execute(text("ALTER TABLE paragraph ADD COLUMN is_active BOOLEAN DEFAULT TRUE;"))
                        print("✅ 已添加 paragraph.is_active")
                except Exception as e:
                    print(f"⚠️ 补全字段时出错: {e}")

            # 如果所有表都存在，检查关键字段是否存在
            if all_tables_exist:
                print("🔍 检查表结构完整性...")
                try:
                    # 检查关键字段是否存在
                    result = conn.execute(text("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = 'knowledge_folder' 
                        AND column_name = 'description'
                    """))
                    desc_field_exists = result.scalar()
                    
                    if desc_field_exists:
                        print("✅ 表结构完整，所有表已存在且字段正确")
                        print("🚀 跳过表创建，直接检查默认数据...")
                        
                        # 检查是否有默认数据
                        result = conn.execute(text("SELECT COUNT(*) FROM knowledge_folder WHERE name = '默认文件夹'"))
                        default_folder_count = result.scalar()
                        
                        if default_folder_count > 0:
                            print("✅ 默认数据已存在，无需重新创建")
                            print("🎉 知识库相关表初始化完成！")
                            return
                        else:
                            print("⚠️ 默认数据不存在，需要创建默认数据")
                            # 只创建默认数据，不重建表
                            print("🚀 开始创建默认数据...")
                            await create_default_data(conn)
                            print("🎉 默认数据创建完成！")
                            return
                    else:
                        print("⚠️ 表结构不完整，需要重新创建表")
                        all_tables_exist = False
                        
                except Exception as e:
                    print(f"⚠️ 检查表结构时出错: {e}")
                    all_tables_exist = False
            
            if all_tables_exist:
                print("✅ 所有表已存在且结构正确，跳过创建")
                return
            
            print("🚀 开始创建知识库相关表...")
            
            # 如果表存在但结构有问题，先删除有问题的表
            print("🗑️ 清理有问题的表...")
            tables_to_drop = [
                'vector_embedding',
                'milvus_collection',
                'paragraph',
                'document',
                'knowledge',
                'knowledge_folder'
            ]
            
            for table in tables_to_drop:
                try:
                    conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE;"))
                    print(f"🗑️ 删除表 {table}")
                except Exception as e:
                    print(f"⚠️ 删除表 {table} 时出错: {e}")
            
            # 1. 创建知识库文件夹表
            print("📁 创建知识库文件夹表...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS knowledge_folder (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name VARCHAR(64) NOT NULL,
                    description VARCHAR(200),
                    user_id UUID REFERENCES "user"(id),
                    workspace_id VARCHAR(64) NOT NULL DEFAULT 'default',
                    parent_id UUID REFERENCES knowledge_folder(id),
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            # 2. 创建知识库表
            print("📚 创建知识库表...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS knowledge (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    workspace_id VARCHAR(64) NOT NULL DEFAULT 'default',
                    folder_id UUID NOT NULL REFERENCES knowledge_folder(id),
                    name VARCHAR(128) NOT NULL,
                    description VARCHAR(512) DEFAULT '',
                    type INTEGER DEFAULT 0,
                    scope VARCHAR(20) DEFAULT 'WORKSPACE',
                    user_id UUID REFERENCES "user"(id),
                    model_id VARCHAR(64),
                    embedding_model_id VARCHAR(64),
                    status VARCHAR(20) DEFAULT '',
                    status_meta JSONB DEFAULT '{}',
                    hit_handling_method VARCHAR(20) DEFAULT 'optimization',
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            # 3. 创建文档表
            print("📄 创建文档表...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS document (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    knowledge_id UUID NOT NULL REFERENCES knowledge(id) ON DELETE CASCADE,
                    name VARCHAR(128) NOT NULL,
                    description VARCHAR(512) DEFAULT '',
                    type VARCHAR(20) DEFAULT '',
                    status VARCHAR(20) DEFAULT '',
                    is_active BOOLEAN DEFAULT TRUE,
                    status_meta JSONB DEFAULT '{}',
                    source_file VARCHAR(256),
                    source_file_hash VARCHAR(64),
                    source_file_size INTEGER DEFAULT 0,
                    source_file_type VARCHAR(100),
                    source_file_url VARCHAR(512),
                    source_file_meta JSONB DEFAULT '{}',
                    source_file_content BYTEA,
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            # 4. 创建段落表
            print("📝 创建段落表...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS paragraph (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    document_id UUID NOT NULL REFERENCES document(id) ON DELETE CASCADE,
                    content TEXT NOT NULL,
                    content_hash VARCHAR(64),
                    content_length INTEGER DEFAULT 0,
                    position INTEGER DEFAULT 0,
                    status VARCHAR(20) DEFAULT '',
                    status_meta JSONB DEFAULT '{}',
                    is_active BOOLEAN DEFAULT TRUE,
                    embedding JSONB,
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            # 6. 创建Milvus向量存储配置表
            print("🔢 创建Milvus向量存储配置表...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS milvus_collection (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    knowledge_id UUID NOT NULL REFERENCES knowledge(id) ON DELETE CASCADE,
                    collection_name VARCHAR(128) NOT NULL UNIQUE,
                    embedding_dim INTEGER DEFAULT 1536,
                    index_type VARCHAR(50) DEFAULT 'IVF_FLAT',
                    metric_type VARCHAR(50) DEFAULT 'COSINE',
                    status VARCHAR(20) DEFAULT 'active',
                    config JSONB DEFAULT '{}',
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            # 7. 创建向量嵌入记录表
            print("🧮 创建向量嵌入记录表...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS vector_embedding (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    knowledge_id UUID NOT NULL REFERENCES knowledge(id) ON DELETE CASCADE,
                    document_id UUID REFERENCES document(id) ON DELETE SET NULL,
                    paragraph_id UUID REFERENCES paragraph(id) ON DELETE SET NULL,
                    content_hash VARCHAR(64) NOT NULL,
                    embedding_vector JSONB NOT NULL,
                    embedding_model VARCHAR(64) NOT NULL,
                    embedding_dim INTEGER NOT NULL,
                    similarity_score FLOAT,
                    metadata JSONB DEFAULT '{}',
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            print("✅ 所有表创建完成，开始创建索引...")
            
            # 创建索引
            # 知识库文件夹表索引
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_folder_name ON knowledge_folder(name);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_folder_workspace_id ON knowledge_folder(workspace_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_folder_user_id ON knowledge_folder(user_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_folder_parent_id ON knowledge_folder(parent_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_folder_create_time ON knowledge_folder(create_time);
            """))
            
            # 知识库表索引
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_workspace_id ON knowledge(workspace_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_folder_id ON knowledge(folder_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_name ON knowledge(name);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_type ON knowledge(type);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_user_id ON knowledge(user_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_knowledge_create_time ON knowledge(create_time);
            """))
            
            # 文档表索引
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_document_knowledge_id ON document(knowledge_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_document_name ON document(name);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_document_type ON document(type);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_document_status ON document(status);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_document_create_time ON document(create_time);
            """))
            
            # 段落表索引
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_paragraph_document_id ON paragraph(document_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_paragraph_content_hash ON paragraph(content_hash);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_paragraph_position ON paragraph(position);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_paragraph_status ON paragraph(status);
            """))
            
            # Milvus集合表索引
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_milvus_collection_knowledge_id ON milvus_collection(knowledge_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_milvus_collection_name ON milvus_collection(collection_name);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_milvus_collection_status ON milvus_collection(status);
            """))
            
            # 向量嵌入表索引
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_vector_embedding_knowledge_id ON vector_embedding(knowledge_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_vector_embedding_document_id ON vector_embedding(document_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_vector_embedding_paragraph_id ON vector_embedding(paragraph_id);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_vector_embedding_content_hash ON vector_embedding(content_hash);
            """))
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_vector_embedding_model ON vector_embedding(embedding_model);
            """))
            
            print("✅ 所有索引创建完成，开始插入默认数据...")
            
            # 调用创建默认数据的函数
            await create_default_data(conn)
            
            print("✅ 默认数据插入完成")
            print("🎉 知识库相关表创建完成！")
            
    except Exception as e:
        print(f"❌ 创建知识库相关表失败: {e}")
        raise
    finally:
        engine.dispose()

if __name__ == "__main__":
    asyncio.run(create_knowledge_tables()) 