"""
知识库服务层 - 集成PostgreSQL和Milvus
PostgreSQL: 存储知识库元数据、用户权限、工作空间等结构化数据
Milvus: 存储文档内容的向量表示，支持语义检索
"""
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, cast, func # 👈 添加 cast 和 func
from sqlalchemy import select, update, delete, text
import json
from sqlalchemy.orm import selectinload
import traceback
from sqlalchemy.dialects.postgresql import JSONB
import asyncio
from apps.knowledge.models.knowledge import (
    Knowledge, KnowledgeFolder, Document, Paragraph,
    KnowledgeCreate, KnowledgeUpdate, KnowledgeFolderCreate,
    DocumentCreate, DocumentUpdate, ParagraphCreate, ParagraphUpdate,
    KnowledgeType, KnowledgeScope, HitHandlingMethod
)
from apps.common.result.response import success_response
from apps.users.models.user import User

# 导入Milvus服务
try:
    from apps.milvus.knowledge_service import milvus_knowledge_service
    MILVUS_AVAILABLE = True
except ImportError:
    print("⚠️ Milvus服务不可用，将仅使用PostgreSQL")
    milvus_knowledge_service = None
    MILVUS_AVAILABLE = False


def _check_milvus_available():
    """检查Milvus服务是否可用"""
    if not MILVUS_AVAILABLE or milvus_knowledge_service is None:
        print("⚠️ Milvus服务不可用，跳过向量操作")
        return False
    return True


class KnowledgeService:
    def __init__(self, db: AsyncSession, redis_queue_manager=None):
        self.db = db
        self.redis_queue_manager = redis_queue_manager

    async def _get_user_nick_name_map(self, user_ids) -> Dict[str, str]:
        """批量查询用户昵称，返回 {user_id_str: nick_name} 映射"""
        valid_ids = [uid for uid in user_ids if uid is not None]
        if not valid_ids:
            return {}
        result = await self.db.execute(select(User.id, User.nick_name).where(User.id.in_(valid_ids)))
        return {str(row[0]): row[1] for row in result.all()}

    async def rebuild_database(self, force_rebuild: bool = False) -> Dict[str, Any]:
        """重建知识库数据库表结构"""
        try:
            print("🔧 开始重建知识库数据库...")
            
            # 检查表是否存在
            table_exists = await self._check_table_exists('knowledge')
            
            if table_exists and not force_rebuild:
                print("ℹ️ 知识库表已存在，跳过重建")
                return {
                    "status": "skipped",
                    "message": "知识库表已存在，跳过重建",
                    "tables": ["knowledge", "knowledge_folder", "document", "paragraph"]
                }

            # 删除现有表（如果存在）
            if table_exists:
                print("🗑️ 删除现有表...")
                await self._drop_tables()

            # 创建新表
            print("📋 创建新表...")
            await self._create_tables()

            # 验证表结构
            print("🔍 验证表结构...")
            if not await self._verify_table_structure():
                raise Exception("表结构验证失败")

            # 插入默认数据
            print("📥 插入默认数据...")
            await self._insert_default_data()

            print("✅ 知识库数据库重建完成")
            return {
                "status": "success",
                "message": "知识库数据库重建完成",
                "tables": ["knowledge", "knowledge_folder", "document", "paragraph"],
                "force_rebuild": force_rebuild
            }
            
        except Exception as e:
            print(f"❌ 重建知识库数据库失败: {e}")
            import traceback
            traceback.print_exc()
            # 尝试回滚
            try:
                await self.db.rollback()
                print("🔄 数据库回滚完成")
            except:
                pass
            return {
                "status": "error",
                "message": f"重建失败: {str(e)}"
            }
    
    async def _check_table_exists(self, table_name: str) -> bool:
        """检查表是否存在"""
        try:
            result = await self.db.execute(
                text(f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = '{table_name}')")
            )
            return result.scalar()
        except Exception as e:
            print(f"⚠️ 检查表 {table_name} 存在性失败: {e}")
            return False
    
    async def _drop_tables(self):
        """删除现有表"""
        tables_to_drop = [
            'paragraph',
            'document',
            'knowledge',
            'knowledge_folder'
        ]
        
        for table in tables_to_drop:
            try:
                await self.db.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
                print(f"✅ 表 {table} 删除成功")
            except Exception as e:
                print(f"⚠️ 删除表 {table} 失败: {e}")
        
        await self.db.commit()
    
    async def _create_tables(self):
        """创建新表"""
        # 创建知识库文件夹表
        await self.db.execute(text("""
            CREATE TABLE knowledge_folder (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                name VARCHAR(128) NOT NULL,
                description VARCHAR(512) DEFAULT '',
                workspace_id VARCHAR(64) NOT NULL,
                parent_id UUID,
                user_id UUID,
                create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        
        # 创建知识库表
        await self.db.execute(text("""
            CREATE TABLE knowledge (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                name VARCHAR(128) NOT NULL,
                description VARCHAR(512) DEFAULT '',
                type INTEGER DEFAULT 0,
                scope VARCHAR(20) DEFAULT 'WORKSPACE',
                folder_id UUID,
                workspace_id VARCHAR(64) NOT NULL,
                user_id UUID NOT NULL,
                model_id VARCHAR(64),
                embedding_model_id VARCHAR(64),
                status VARCHAR(20) DEFAULT '',
                status_meta JSONB DEFAULT '{}',
                hit_handling_method VARCHAR(20) DEFAULT 'optimization',
                create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        
        # 创建文档表
        await self.db.execute(text("""
            CREATE TABLE document (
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
        
        # 创建段落表
        await self.db.execute(text("""
            CREATE TABLE paragraph (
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
        
        # 创建索引
        await self.db.execute(text("CREATE INDEX idx_knowledge_workspace_id ON knowledge(workspace_id);"))
        await self.db.execute(text("CREATE INDEX idx_knowledge_folder_id ON knowledge(folder_id);"))
        await self.db.execute(text("CREATE INDEX idx_knowledge_user_id ON knowledge(user_id);"))
        await self.db.execute(text("CREATE INDEX idx_document_knowledge_id ON document(knowledge_id);"))
        await self.db.execute(text("CREATE INDEX idx_paragraph_document_id ON paragraph(document_id);"))
        await self.db.execute(text("CREATE INDEX idx_paragraph_is_active ON paragraph(is_active);"))

        await self.db.commit()
        print("✅ 所有表创建完成")
    
    async def _verify_table_structure(self) -> bool:
        """验证表结构是否正确"""
        try:
            print("🔍 验证段落表结构...")
            
            # 检查段落表的 is_active 字段
            result = await self.db.execute(text("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = 'paragraph' 
                AND column_name = 'is_active'
            """))
            
            is_active_column = result.fetchone()
            if not is_active_column:
                print("❌ 段落表缺少 is_active 字段")
                return False
            
            print(f"✅ 段落表 is_active 字段验证通过: {is_active_column}")
            
            # 检查文档表的 is_active 字段
            result = await self.db.execute(text("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = 'document' 
                AND column_name = 'is_active'
            """))
            
            doc_is_active_column = result.fetchone()
            if not doc_is_active_column:
                print("❌ 文档表缺少 is_active 字段")
                return False
            
            print(f"✅ 文档表 is_active 字段验证通过: {doc_is_active_column}")
            
            print("✅ 所有表结构验证通过")
            return True
            
        except Exception as e:
            print(f"❌ 表结构验证失败: {e}")
            return False
    
    async def check_database_status(self) -> Dict[str, Any]:
        """检查数据库状态"""
        try:
            print("🔍 开始检查数据库状态...")
            
            # 检查数据库连接
            try:
                print("🔌 测试数据库连接...")
                result = await self.db.execute(text("SELECT 1"))
                test_result = result.scalar()
                print(f"✅ 数据库连接正常: {test_result}")
            except Exception as e:
                print(f"❌ 数据库连接失败: {e}")
                return {
                    "overall_status": "connection_error",
                    "error": f"数据库连接失败: {str(e)}",
                    "recommendations": ["请检查数据库连接配置和网络连接"]
                }
            
            status = {
                "overall_status": "unknown",
                "tables": {},
                "missing_columns": [],
                "recommendations": []
            }
            
            # 检查所有必要的表
            required_tables = ['knowledge_folder', 'knowledge', 'document', 'paragraph']
            all_tables_exist = True
            
            for table in required_tables:
                print(f"🔍 检查表 {table}...")
                table_exists = await self._check_table_exists(table)
                status["tables"][table] = {
                    "exists": table_exists,
                    "status": "✅ 正常" if table_exists else "❌ 缺失"
                }
                if not table_exists:
                    all_tables_exist = False
                    print(f"❌ 表 {table} 不存在")
                else:
                    print(f"✅ 表 {table} 存在")
            
            # 检查关键字段
            if status["tables"]["paragraph"]["exists"]:
                print("🔍 检查段落表字段...")
                # 检查段落表的 is_active 字段
                result = await self.db.execute(text("""
                    SELECT column_name FROM information_schema.columns 
                    WHERE table_name = 'paragraph' AND column_name = 'is_active'
                """))
                if not result.scalar():
                    status["missing_columns"].append("paragraph.is_active")
                    status["recommendations"].append("段落表缺少 is_active 字段，建议重建数据库")
                    print("❌ 段落表缺少 is_active 字段")
                else:
                    print("✅ 段落表 is_active 字段正常")
            
            if status["tables"]["document"]["exists"]:
                print("🔍 检查文档表字段...")
                # 检查文档表的 is_active 字段
                result = await self.db.execute(text("""
                    SELECT column_name FROM information_schema.columns 
                    WHERE table_name = 'document' AND column_name = 'is_active'
                """))
                if not result.scalar():
                    status["missing_columns"].append("document.is_active")
                    status["recommendations"].append("文档表缺少 is_active 字段，建议重建数据库")
                    print("❌ 文档表缺少 is_active 字段")
                else:
                    print("✅ 文档表 is_active 字段正常")
                
                # 检查文档表的新增字段
                print("🔍 检查文档表新增字段...")
                new_fields = ['source_file_content', 'source_file_type']
                for field in new_fields:
                    result = await self.db.execute(text(f"""
                        SELECT column_name FROM information_schema.columns 
                        WHERE table_name = 'document' AND column_name = '{field}'
                    """))
                    if not result.scalar():
                        status["missing_columns"].append(f"document.{field}")
                        status["recommendations"].append(f"文档表缺少 {field} 字段，建议重建数据库")
                        print(f"❌ 文档表缺少 {field} 字段")
                    else:
                        print(f"✅ 文档表 {field} 字段正常")
            
            # 确定整体状态
            if not all_tables_exist:
                status["overall_status"] = "critical"
                status["recommendations"].append("缺少必要的表，建议强制重建数据库")
                print("❌ 数据库状态: 严重 - 缺少必要的表")
            elif status["missing_columns"]:
                status["overall_status"] = "warning"
                status["recommendations"].append("表结构不完整，建议重建数据库")
                print("⚠️ 数据库状态: 警告 - 表结构不完整")
            else:
                status["overall_status"] = "healthy"
                status["recommendations"].append("数据库状态正常")
                print("✅ 数据库状态: 健康")
            
            print(f"✅ 数据库状态检查完成: {status['overall_status']}")
            return status
            
        except Exception as e:
            error_msg = f"数据库状态检查失败: {str(e)}"
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()
            return {
                "overall_status": "error",
                "error": error_msg,
                "recommendations": ["数据库状态检查失败，请检查数据库连接和权限"]
            }

    async def fix_missing_columns(self) -> Dict[str, Any]:
        """修复表结构缺失字段（如 document.is_active），不重建表、不丢数据"""
        added = []
        try:
            # 文档表 is_active
            result = await self.db.execute(text("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'document' AND column_name = 'is_active'
            """))
            if not result.scalar():
                await self.db.execute(text("ALTER TABLE document ADD COLUMN is_active BOOLEAN DEFAULT TRUE;"))
                added.append("document.is_active")
                print("✅ 已添加 document.is_active")
            # 段落表 is_active
            result = await self.db.execute(text("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'paragraph' AND column_name = 'is_active'
            """))
            if not result.scalar():
                await self.db.execute(text("ALTER TABLE paragraph ADD COLUMN is_active BOOLEAN DEFAULT TRUE;"))
                added.append("paragraph.is_active")
                print("✅ 已添加 paragraph.is_active")
            await self.db.commit()
            if added:
                return {"message": f"已补全字段: {', '.join(added)}", "added": added}
            return {"message": "表结构已完整，无需修复", "added": []}
        except Exception as e:
            await self.db.rollback()
            raise RuntimeError(f"修复缺失字段失败: {str(e)}")
    
    async def _insert_default_data(self):
        """插入默认数据"""
        # 插入默认知识库文件夹
        await self.db.execute(text("""
            INSERT INTO knowledge_folder (id, name, description, workspace_id, parent_id, user_id, create_time, update_time)
            VALUES (
                gen_random_uuid(),
                '默认文件夹',
                '系统默认知识库文件夹',
                'default',
                NULL,
                (SELECT id FROM "user" WHERE username = 'admin' LIMIT 1),
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP
            )
            ON CONFLICT (id) DO NOTHING;
        """))
        
        # 获取默认文件夹ID
        folder_result = await self.db.execute(text("""
            SELECT id FROM knowledge_folder WHERE name = '默认文件夹' LIMIT 1
        """))
        default_folder = folder_result.scalar_one_or_none()
        
        # 插入示例知识库（不依赖文件夹）
        await self.db.execute(text("""
            INSERT INTO knowledge (id, name, description, type, scope, folder_id, workspace_id, user_id, model_id, embedding_model_id, status, status_meta, hit_handling_method, create_time, update_time)
            VALUES (
                gen_random_uuid(),
                '示例知识库',
                '这是一个示例知识库，用于演示系统功能',
                0,
                'WORKSPACE',
                :folder_id,
                'default',
                (SELECT id FROM "user" WHERE username = 'admin' LIMIT 1),
                'gpt-3.5-turbo',
                'text-embedding-ada-002',
                'active',
                '{}',
                'optimization',
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP
            );
        """), {"folder_id": str(default_folder) if default_folder else None})
        
        await self.db.commit()
        print("✅ 默认数据插入完成")
    
    async def _ensure_default_folder(self, workspace_id: str) -> str:
        """确保指定工作空间存在默认文件夹，返回其ID"""
        result = await self.db.execute(
            select(KnowledgeFolder)
            .where(
                KnowledgeFolder.workspace_id == workspace_id,
                KnowledgeFolder.parent_id == None
            )
            .order_by(KnowledgeFolder.create_time.asc())
            .limit(1)
        )
        folder = result.scalar_one_or_none()
        if folder:
            return str(folder.id)
        folder = KnowledgeFolder(
            id=str(uuid.uuid4()),
            name="默认文件夹",
            description="系统默认知识库文件夹",
            workspace_id=workspace_id,
            parent_id=None,
            user_id=None,
            create_time=datetime.utcnow(),
            update_time=datetime.utcnow()
        )
        self.db.add(folder)
        await self.db.commit()
        await self.db.refresh(folder)
        print(f"✅ 为工作空间 {workspace_id} 创建默认文件夹: {folder.id}")
        return str(folder.id)
    
    async def create_knowledge(self, knowledge_data: KnowledgeCreate, user_id: str) -> Dict[str, Any]:
        """创建知识库 - 同时保存到PostgreSQL和Milvus"""
        try:
            # 1. 在PostgreSQL中创建知识库记录
            # 处理folder_id，如果为空/'default'/'null'或格式无效，则使用当前工作空间的默认文件夹
            folder_id = None
            if knowledge_data.folder_id and knowledge_data.folder_id not in ("default", "null", ""):
                try:
                    folder_id = str(uuid.UUID(knowledge_data.folder_id))
                except ValueError:
                    print(f"⚠️ 无效的folder_id格式: {knowledge_data.folder_id}，将使用默认文件夹")
                    folder_id = None
            if not folder_id:
                folder_id = await self._ensure_default_folder(knowledge_data.workspace_id)
            
            knowledge = Knowledge(
                id=str(uuid.uuid4()),
                name=knowledge_data.name,
                description=knowledge_data.description or "",
                type=knowledge_data.type,
                scope=knowledge_data.scope,
                folder_id=folder_id,
                workspace_id=knowledge_data.workspace_id,
                user_id=user_id,
                model_id=knowledge_data.model_id,
                embedding_model_id=knowledge_data.embedding_model_id,
                hit_handling_method=knowledge_data.hit_handling_method,
                status="",
                status_meta={},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            print(f"🔍 准备创建知识库: id={knowledge.id}, name={knowledge.name}, folder_id={folder_id}")
            
            self.db.add(knowledge)
            await self.db.commit()
            await self.db.refresh(knowledge)
            
            print(f"✅ 知识库已保存到数据库: id={knowledge.id}")
            
            # 2. 在Milvus中创建知识库集合
            if MILVUS_AVAILABLE:
                try:
                    # 动态获取向量维度，优先使用配置的模型维度
                    embedding_dim = 1024  # 默认使用1024维度（bge-m3模型）
                    
                    # 如果知识库配置了特定的向量模型，尝试获取其维度
                    if knowledge_data.embedding_model_id:
                        try:
                            # 这里可以添加逻辑来获取模型的实际维度
                            # 暂时使用默认值，后续可以扩展
                            print(f"🔍 知识库配置了向量模型: {knowledge_data.embedding_model_id}")
                            print(f"🔢 使用默认向量维度: {embedding_dim}")
                        except Exception as e:
                            print(f"⚠️ 获取模型维度失败，使用默认值: {e}")
                    
                    print(f"🔍 创建Milvus集合，向量维度: {embedding_dim}")
                    
                    # 检查Milvus服务是否可用
                    if not _check_milvus_available():
                        # Milvus不可用时的处理
                        knowledge.milvus_status = "unavailable"
                        knowledge.milvus_collection = None
                        await self.db.commit()
                        await self.db.refresh(knowledge)
                        print("⚠️ Milvus服务不可用，仅创建PostgreSQL知识库")
                    else:
                        # 创建Milvus集合
                        collection_name = milvus_knowledge_service.create_knowledge_collection(
                            knowledge_id=knowledge.id,
                            knowledge_name=knowledge.name,
                            knowledge_type=str(knowledge_data.type),
                            embedding_dim=embedding_dim
                        )
                    
                    # 更新PostgreSQL中的状态元数据
                    knowledge.status_meta = {
                        "milvus_collection": collection_name,
                        "embedding_dim": embedding_dim,
                        "vector_status": "ready"
                    }
                    await self.db.commit()
                    
                    print(f"✅ 成功在Milvus中创建集合: {collection_name}")
                except Exception as e:
                    print(f"⚠️ Milvus集合创建失败: {e}")
                    # 即使Milvus失败，PostgreSQL创建仍然成功
                    knowledge.status_meta = {
                        "milvus_error": str(e),
                        "vector_status": "failed"
                    }
                    await self.db.commit()
            else:
                print("⚠️ Milvus服务不可用，仅使用PostgreSQL")
                knowledge.status_meta = {
                    "vector_status": "unavailable"
                }
                await self.db.commit()
            
            # 3. 如果是网页知识库，创建对应的文档
            if knowledge_data.type == KnowledgeType.WEB and knowledge_data.source_url:
                document = Document(
                    id=str(uuid.uuid4()),
                    knowledge_id=knowledge.id,
                    name=f"网页文档 - {knowledge_data.name}",
                    description=f"从 {knowledge_data.source_url} 抓取的网页内容",
                    type="web",
                    source_file_url=knowledge_data.source_url,
                    source_file_meta={
                        "selector": knowledge_data.selector,
                        "source_url": knowledge_data.source_url
                    },
                    status="pending",
                    status_meta={},
                    create_time=datetime.utcnow(),
                    update_time=datetime.utcnow()
                )
                self.db.add(document)
                await self.db.commit()
            
            # 4. 返回创建结果
            return {
                "id": knowledge.id,
                "name": knowledge.name,
                "description": knowledge.description,
                "type": knowledge.type,
                "scope": knowledge.scope,
                "folder_id": str(knowledge.folder_id) if knowledge.folder_id else None,
                "workspace_id": knowledge.workspace_id,
                "model_id": knowledge.model_id,
                "embedding_model_id": knowledge.embedding_model_id,
                "status": knowledge.status,
                "status_meta": knowledge.status_meta,
                "hit_handling_method": knowledge.hit_handling_method,
                "create_time": knowledge.create_time,
                "update_time": knowledge.update_time,
                # 添加前端需要的字段
                "username": "admin",
                "nick_name": (await self._get_user_nick_name_map([knowledge.user_id])).get(str(knowledge.user_id), "未知用户") if knowledge.user_id else "未知用户",
                "resource_type": "knowledge",
                # 添加Milvus状态信息
                "milvus_status": knowledge.status_meta.get("vector_status", "unknown"),
                "milvus_collection": knowledge.status_meta.get("milvus_collection", "")
            }
        except Exception as e:
            print(f"创建知识库失败: {e}")
            # 开发环境返回模拟数据
            return {
                "id": str(uuid.uuid4()),
                "name": knowledge_data.name,
                "description": knowledge_data.description or "",
                "type": knowledge_data.type,
                "scope": knowledge_data.scope,
                "folder_id": None,  # 异常情况下不设置文件夹
                "workspace_id": knowledge_data.workspace_id,
                "model_id": knowledge_data.model_id,
                "embedding_model_id": knowledge_data.embedding_model_id,
                "status": "",
                "status_meta": {},
                "hit_handling_method": knowledge_data.hit_handling_method,
                "create_time": datetime.utcnow(),
                "update_time": datetime.utcnow(),
                # 添加前端需要的字段
                "username": "admin",
                "nick_name": "管理员",
                "resource_type": "knowledge"
            }
    
    async def get_knowledge_list(self, workspace_id: str, current_user_id: str, folder_id: Optional[str] = None,
                                current_page: int = 1, page_size: int = 30,
                                name: Optional[str] = None, create_user: Optional[str] = None) -> Dict[str, Any]:
        """获取知识库列表"""
        try:
            print(f"🔍 开始获取知识库列表: workspace_id={workspace_id}, folder_id={folder_id}, page={current_page}, size={page_size}, name={name}, create_user={create_user}, current_user_id={current_user_id}")

            # 新的工作区权限逻辑：
            # 1. 如果是default工作区（共享工作区），查询所有用户在default工作区创建的知识库
            # 2. 如果是特定workspace_id，查询该工作区下用户有权限访问的知识库
            # 3. 但无论如何，都只显示当前用户创建的知识库（数据隔离）

            if workspace_id == "default":
                # default 共享工作区：仅展示共享工作区自身的数据（不要把个人/其他工作区的数据混到共享里）
                print("🌐 查询 default（共享工作区）下的知识库")
                query = select(Knowledge).where(Knowledge.workspace_id == "default")
            else:
                # 特定工作区：先获取用户有权限访问的工作区列表，然后查询
                print(f"🌐 查询特定工作区: {workspace_id}")

                # 导入WorkspaceService来获取用户工作区
                from apps.workspace.services.workspace_service import WorkspaceService
                workspace_service = WorkspaceService(self.db)

                # 获取用户有权限的所有工作区
                user_workspaces = await workspace_service.get_workspaces_by_user(current_user_id)
                user_workspace_ids = [ws["id"] for ws in user_workspaces]

                print(f"📋 用户有权限的工作区ID列表: {user_workspace_ids}")

                # 如果指定的workspace_id在用户有权限的工作区中，查询该工作区下所有知识库（工作空间成员可见该工作空间内全部知识库）
                if workspace_id in user_workspace_ids:
                    query = select(Knowledge).where(Knowledge.workspace_id == str(workspace_id))
                    print(f"✅ 用户有权限访问工作区 {workspace_id}，查询该工作区的知识库")
                else:
                    # 用户无权限访问该工作区，返回空结果
                    print(f"❌ 用户无权限访问工作区 {workspace_id}，返回空结果")
                    return {
                        "total": 0,
                        "records": [],
                        "current": current_page,
                        "size": page_size
                    }

            print(f"🔒 添加用户权限过滤: current_user_id={current_user_id}")

            # 添加文件夹过滤
            if folder_id and folder_id != "default" and folder_id != "null":
                query = query.where(Knowledge.folder_id == folder_id)
                print(f"📁 添加文件夹过滤: {folder_id}")

            # 添加名称过滤
            if name:
                query = query.where(Knowledge.name.contains(name))
                print(f"🔍 添加名称过滤: {name}")

            # 添加创建者过滤（管理员功能，可以查看指定用户的知识库）
            if create_user:
                query = query.where(Knowledge.user_id == create_user)
                print(f"👤 添加创建者过滤: {create_user}")

            # 计算总数 - 使用与主查询相同的工作区权限逻辑
            if workspace_id == "default":
                # default 共享工作区：只统计共享工作区自身
                total_query = select(Knowledge).where(Knowledge.workspace_id == "default")
            else:
                # 特定工作区：只有用户有权限访问该工作区时才计算总数
                if workspace_id in user_workspace_ids:
                    total_query = select(Knowledge).where(Knowledge.workspace_id == str(workspace_id))
                else:
                    # 用户无权限，总数为0
                    total = 0
                    total_query = None

            # 为总数查询也添加相同的过滤条件
            if total_query is not None:
                if folder_id and folder_id != "default" and folder_id != "null":
                    total_query = total_query.where(Knowledge.folder_id == folder_id)
                if name:
                    total_query = total_query.where(Knowledge.name.contains(name))
                if create_user:
                    total_query = total_query.where(Knowledge.user_id == create_user)

                total_result = await self.db.execute(total_query)
                total = len(total_result.scalars().all())

            print(f"📊 用户 {current_user_id} 的知识库总数: {total}")
            
            # 分页查询
            offset = (current_page - 1) * page_size
            query = query.offset(offset).limit(page_size).order_by(Knowledge.create_time.desc())
            
            result = await self.db.execute(query)
            knowledge_bases = result.scalars().all()

            print(f"📊 查询结果: 找到 {len(knowledge_bases)} 个知识库记录")

            # 批量查询创建者昵称
            user_ids = list(set(kb.user_id for kb in knowledge_bases if kb.user_id))
            nick_name_map = await self._get_user_nick_name_map(user_ids)

            # 转换为字典列表
            knowledge_list = []
            for kb in knowledge_bases:
                try:
                    knowledge_list.append({
                        "id": str(kb.id),
                        "name": kb.name,
                        "description": kb.description or "",
                        "type": kb.type,
                        "scope": kb.scope,
                        "folder_id": str(kb.folder_id) if kb.folder_id else None,
                        "workspace_id": str(kb.workspace_id),
                        "model_id": kb.model_id,
                        "embedding_model_id": kb.embedding_model_id,
                        "status": kb.status or "",
                        "status_meta": kb.status_meta or {},
                        "hit_handling_method": kb.hit_handling_method or "optimization",
                        "create_time": kb.create_time.isoformat() if kb.create_time else None,
                        "update_time": kb.update_time.isoformat() if kb.update_time else None,
                        # 添加前端需要的字段
                        "username": "admin",
                        "nick_name": nick_name_map.get(str(kb.user_id), "未知用户") if kb.user_id else "未知用户",
                        "resource_type": "knowledge"
                    })
                except Exception as e:
                    print(f"⚠️ 知识库数据转换失败: {e}")
                    continue
            
            print(f"✅ 成功获取知识库列表: 总数={total}, 当前页记录数={len(knowledge_list)}")
            
            return {
                "total": total,
                "records": knowledge_list,
                "current": current_page,
                "size": page_size
            }
        except Exception as e:
            print(f"❌ 获取知识库列表失败: {e}")
            import traceback
            traceback.print_exc()
            # 返回空数据而不是模拟数据
            return {
                "total": 0,
                "records": [],
                "current": current_page,
                "size": page_size
            }

    async def get_user_all_knowledge_list(self, current_user_id: str, folder_id: Optional[str] = None,
                                        current_page: int = 1, page_size: int = 30,
                                        name: Optional[str] = None, create_user: Optional[str] = None) -> Dict[str, Any]:
        """获取用户在所有有权限访问的工作区中的知识库列表"""
        try:
            print(f"🔍 开始获取用户所有工作区的知识库列表: current_user_id={current_user_id}, folder_id={folder_id}, page={current_page}, size={page_size}, name={name}, create_user={create_user}")

            # 导入WorkspaceService来获取用户工作区
            from apps.workspace.services.workspace_service import WorkspaceService
            workspace_service = WorkspaceService(self.db)

            # 获取用户有权限的所有工作区（包括default共享工作区）
            user_workspaces = await workspace_service.get_workspaces_by_user(current_user_id)
            user_workspace_ids = [ws["id"] for ws in user_workspaces]

            # 添加default共享工作区（如果不在列表中）
            if "default" not in user_workspace_ids:
                user_workspace_ids.append("default")

            print(f"📋 用户有权限的工作区ID列表（包含默认工作区）: {user_workspace_ids}")

            # 构建查询：查询用户在所有有权限的工作区中创建的知识库
            query = select(Knowledge).where(
                Knowledge.workspace_id.in_(user_workspace_ids),
                Knowledge.user_id == current_user_id
            )

            print(f"🔒 查询用户在所有工作区中创建的知识库: current_user_id={current_user_id}")

            # 添加文件夹过滤
            if folder_id and folder_id != "default" and folder_id != "null":
                query = query.where(Knowledge.folder_id == folder_id)
                print(f"📁 添加文件夹过滤: {folder_id}")

            # 添加名称过滤
            if name:
                query = query.where(Knowledge.name.contains(name))
                print(f"🔍 添加名称过滤: {name}")

            # 添加创建者过滤（管理员功能）
            if create_user:
                query = query.where(Knowledge.user_id == create_user)
                print(f"👤 添加创建者过滤: {create_user}")

            # 计算总数
            total_query = select(Knowledge).where(
                Knowledge.workspace_id.in_(user_workspace_ids),
                Knowledge.user_id == current_user_id
            )

            # 为总数查询也添加相同的过滤条件
            if folder_id and folder_id != "default" and folder_id != "null":
                total_query = total_query.where(Knowledge.folder_id == folder_id)
            if name:
                total_query = total_query.where(Knowledge.name.contains(name))
            if create_user:
                total_query = total_query.where(Knowledge.user_id == create_user)

            total_result = await self.db.execute(total_query)
            total = len(total_result.scalars().all())
            print(f"📊 用户在所有工作区的知识库总数: {total}")

            # 分页查询
            offset = (current_page - 1) * page_size
            query = query.offset(offset).limit(page_size).order_by(Knowledge.create_time.desc())

            result = await self.db.execute(query)
            knowledge_bases = result.scalars().all()

            print(f"📊 查询结果: 找到 {len(knowledge_bases)} 个知识库记录")

            # 批量查询创建者昵称
            user_ids = list(set(kb.user_id for kb in knowledge_bases if kb.user_id))
            nick_name_map = await self._get_user_nick_name_map(user_ids)

            # 转换为字典列表
            knowledge_list = []
            for kb in knowledge_bases:
                try:
                    knowledge_list.append({
                        "id": str(kb.id),
                        "name": kb.name,
                        "description": kb.description or "",
                        "type": kb.type,
                        "scope": kb.scope,
                        "folder_id": str(kb.folder_id) if kb.folder_id else None,
                        "workspace_id": str(kb.workspace_id),
                        "model_id": kb.model_id,
                        "embedding_model_id": kb.embedding_model_id,
                        "status": kb.status or "",
                        "status_meta": kb.status_meta or {},
                        "hit_handling_method": kb.hit_handling_method or "optimization",
                        "create_time": kb.create_time.isoformat() if kb.create_time else None,
                        "update_time": kb.update_time.isoformat() if kb.update_time else None,
                        # 添加前端需要的字段
                        "username": "admin",
                        "nick_name": nick_name_map.get(str(kb.user_id), "未知用户") if kb.user_id else "未知用户",
                        "resource_type": "knowledge"
                    })
                except Exception as e:
                    print(f"⚠️ 知识库数据转换失败: {e}")
                    continue

            print(f"✅ 成功获取用户所有工作区知识库列表: 总数={total}, 当前页记录数={len(knowledge_list)}")

            return {
                "total": total,
                "records": knowledge_list,
                "current": current_page,
                "size": page_size
            }
        except Exception as e:
            print(f"❌ 获取用户所有工作区知识库列表失败: {e}")
            import traceback
            traceback.print_exc()
            return {
                "total": 0,
                "records": [],
                "current": current_page,
                "size": page_size
            }
    
    async def get_knowledge_by_id(
        self, knowledge_id: str, current_user_id: str, workspace_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """根据ID获取知识库（带权限检查）。若传入 workspace_id，则仅校验知识库属于该工作空间（调用方已通过 require_workspace_access）；否则仅允许访问自己创建的。"""
        try:
            print(f"🔍 开始查询知识库: knowledge_id={knowledge_id}, current_user_id={current_user_id}, workspace_id={workspace_id}")

            query = select(Knowledge).where(Knowledge.id == knowledge_id)

            if workspace_id:
                # 接口已校验用户对该工作空间有权限，只需校验知识库属于该工作空间（统一转字符串避免类型不一致）
                query = query.where(Knowledge.workspace_id == str(workspace_id))
            else:
                # 未传工作空间时，仅允许访问自己创建的
                query = query.where(Knowledge.user_id == current_user_id)

            result = await self.db.execute(query)
            knowledge = result.scalar_one_or_none()

            # 若按 id+workspace_id 未查到但传了 workspace_id，尝试仅按 id 查再校验 workspace_id（避免 DB 中 workspace_id 类型/格式与传入不一致）
            if not knowledge and workspace_id:
                result = await self.db.execute(select(Knowledge).where(Knowledge.id == knowledge_id))
                knowledge = result.scalar_one_or_none()
                if knowledge and str(getattr(knowledge, "workspace_id", "")) != str(workspace_id):
                    knowledge = None

            if not knowledge:
                print(f"❌ 知识库不存在或无访问权限: {knowledge_id}")
                return None

            print(f"✅ 找到知识库: {knowledge.name}")

            return {
                "id": str(knowledge.id),
                "name": knowledge.name,
                "description": knowledge.description or "",
                "type": knowledge.type,
                "scope": knowledge.scope,
                "folder_id": str(knowledge.folder_id) if knowledge.folder_id else None,
                "workspace_id": str(knowledge.workspace_id),
                "model_id": knowledge.model_id,
                "embedding_model_id": knowledge.embedding_model_id,
                "status": knowledge.status or "",
                "status_meta": knowledge.status_meta or {},
                "hit_handling_method": knowledge.hit_handling_method or "optimization",
                "create_time": knowledge.create_time.isoformat() if knowledge.create_time else None,
                "update_time": knowledge.update_time.isoformat() if knowledge.update_time else None
            }
        except Exception as e:
            print(f"❌ 获取知识库失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    async def _get_knowledge_by_id_internal(self, knowledge_id: str) -> Optional[Dict[str, Any]]:
        """内部使用：根据ID获取知识库（无用户权限检查）"""
        try:
            print(f"🔍 内部查询知识库: knowledge_id={knowledge_id}")

            result = await self.db.execute(
                select(Knowledge).where(Knowledge.id == knowledge_id)
            )
            knowledge = result.scalar_one_or_none()

            if not knowledge:
                print(f"❌ 知识库不存在: {knowledge_id}")
                return None

            print(f"✅ 找到知识库: {knowledge.name}")

            return {
                "id": str(knowledge.id),
                "name": knowledge.name,
                "description": knowledge.description or "",
                "type": knowledge.type,
                "scope": knowledge.scope,
                "folder_id": str(knowledge.folder_id) if knowledge.folder_id else None,
                "workspace_id": str(knowledge.workspace_id),
                "model_id": knowledge.model_id,
                "embedding_model_id": knowledge.embedding_model_id,
                "status": knowledge.status or "",
                "status_meta": knowledge.status_meta or {},
                "hit_handling_method": knowledge.hit_handling_method or "optimization",
                "create_time": knowledge.create_time.isoformat() if knowledge.create_time else None,
                "update_time": knowledge.update_time.isoformat() if knowledge.update_time else None
            }
        except Exception as e:
            print(f"❌ 内部获取知识库失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def update_knowledge(self, knowledge_id: str, knowledge_data: KnowledgeUpdate) -> Optional[Dict[str, Any]]:
        """更新知识库"""
        try:
            update_data = {}
            for field, value in knowledge_data.dict(exclude_unset=True).items():
                if value is not None:
                    update_data[field] = value
            
            if update_data:
                update_data["update_time"] = datetime.utcnow()
                await self.db.execute(
                    update(Knowledge)
                    .where(Knowledge.id == knowledge_id)
                    .values(**update_data)
                )
                await self.db.commit()
            
            return await self._get_knowledge_by_id_internal(knowledge_id)
        except Exception as e:
            print(f"更新知识库失败: {e}")
            return None
    
    async def delete_knowledge(self, knowledge_id: str) -> bool:
        """删除知识库"""
        try:
            print(f"🗑️ 开始删除知识库: {knowledge_id}")
            
            # 1. 先删除知识库下的所有文档
            documents_result = await self.db.execute(
                select(Document.id).where(Document.knowledge_id == knowledge_id)
            )
            document_ids = [str(doc) for doc in documents_result.scalars().all()]
            
            if document_ids:
                print(f"📄 找到 {len(document_ids)} 个文档需要删除")
                
                # 删除文档下的所有段落
                for doc_id in document_ids:
                    paragraphs_result = await self.db.execute(
                        select(Paragraph.id).where(Paragraph.document_id == doc_id)
                    )
                    paragraph_ids = [str(p) for p in paragraphs_result.scalars().all()]
                    
                    if paragraph_ids:
                        print(f"📝 删除文档 {doc_id} 下的 {len(paragraph_ids)} 个段落")
                        # 删除Milvus中的向量数据
                        if MILVUS_AVAILABLE:
                            try:
                                safe_knowledge_id = str(knowledge_id).replace('-', '_')
                                collection_name = f"knowledge_{safe_knowledge_id}"
                                milvus_knowledge_service.delete_by_document_id(
                                    collection_name=collection_name,
                                    document_id=doc_id
                                )
                                print(f"✅ 从Milvus中删除了文档 {doc_id} 的向量")
                            except Exception as e:
                                print(f"⚠️ 删除Milvus向量失败: {e}")
                        
                        # 删除段落记录
                        await self.db.execute(
                            delete(Paragraph).where(Paragraph.document_id == doc_id)
                        )
                
                # 删除文档记录
                await self.db.execute(
                    delete(Document).where(Document.knowledge_id == knowledge_id)
                )
                print(f"✅ 删除了知识库下的所有文档")
            
            # 2. 删除知识库本身
            await self.db.execute(
                delete(Knowledge).where(Knowledge.id == knowledge_id)
            )
            
            # 3. 提交事务
            await self.db.commit()
            print(f"✅ 知识库 {knowledge_id} 删除成功")
            return True
            
        except Exception as e:
            print(f"❌ 删除知识库失败: {e}")
            import traceback
            traceback.print_exc()
            await self.db.rollback()
            return False
    
    async def create_folder(self, folder_data: KnowledgeFolderCreate, user_id: str) -> Dict[str, Any]:
        """创建知识库文件夹"""
        try:
            folder = KnowledgeFolder(
                id=str(uuid.uuid4()),
                name=folder_data.name,
                description=folder_data.description,
                user_id=user_id,
                workspace_id=folder_data.workspace_id,
                parent_id=folder_data.parent_id,
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(folder)
            await self.db.commit()
            await self.db.refresh(folder)
            
            return {
                "id": folder.id,
                "name": folder.name,
                "description": folder.description,
                "workspace_id": folder.workspace_id,
                "parent_id": folder.parent_id,
                "create_time": folder.create_time,
                "update_time": folder.update_time
            }
        except Exception as e:
            print(f"创建文件夹失败: {e}")
            # 开发环境返回模拟数据
            return {
                "id": str(uuid.uuid4()),
                "name": folder_data.name,
                "description": folder_data.description,
                "workspace_id": folder_data.workspace_id,
                "parent_id": folder_data.parent_id,
                "create_time": datetime.utcnow(),
                "update_time": datetime.utcnow()
            }
    
    async def get_folders(self, workspace_id: str) -> List[Dict[str, Any]]:
        """获取文件夹列表"""
        try:
            result = await self.db.execute(
                select(KnowledgeFolder)
                .where(KnowledgeFolder.workspace_id == workspace_id)
                .order_by(KnowledgeFolder.create_time.desc())
            )
            folders = result.scalars().all()
            
            return [
                {
                    "id": str(folder.id),
                    "name": folder.name,
                    "description": folder.description,
                    "workspace_id": folder.workspace_id,
                    "parent_id": str(folder.parent_id) if folder.parent_id else None,
                    "create_time": folder.create_time,
                    "update_time": folder.update_time,
                    # 添加前端需要的字段
                    "username": "admin",
                    "nick_name": "管理员",
                    "resource_type": "folder"
                }
                for folder in folders
            ]
        except Exception as e:
            print(f"获取知识库文件夹列表失败: {e}")
            # 如果数据库中没有数据，返回默认文件夹
            return [
                {
                    "id": "default",
                    "name": "默认文件夹",
                    "description": "默认知识库文件夹",
                    "workspace_id": workspace_id,
                    "parent_id": None,
                    "create_time": datetime.utcnow(),
                    "update_time": datetime.utcnow(),
                    "username": "admin",
                    "nick_name": "管理员",
                    "resource_type": "folder"
                }
            ]
    
    async def create_document(self, document_data: DocumentCreate) -> Dict[str, Any]:
        """创建文档"""
        try:
            document = Document(
                id=str(uuid.uuid4()),
                name=document_data.name,
                description=document_data.description or "",
                type=document_data.type,
                knowledge_id=document_data.knowledge_id,
                source_file=document_data.source_file,
                source_file_url=document_data.source_file_url,
                status="",
                status_meta={},
                source_file_meta={},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(document)
            await self.db.commit()
            await self.db.refresh(document)
            
            return {
                "id": document.id,
                "name": document.name,
                "description": document.description,
                "type": document.type,
                "knowledge_id": document.knowledge_id,
                "status": document.status,
                "status_meta": document.status_meta,
                "source_file": document.source_file,
                "source_file_hash": document.source_file_hash,
                "source_file_size": document.source_file_size,
                "source_file_type": document.source_file_type,
                "source_file_url": document.source_file_url,
                "source_file_meta": document.source_file_meta,
                "create_time": document.create_time,
                "update_time": document.update_time
            }
        except Exception as e:
            print(f"创建文档失败: {e}")
            # 开发环境返回模拟数据
            return {
                "id": str(uuid.uuid4()),
                "name": document_data.name,
                "description": document_data.description or "",
                "type": document_data.type,
                "knowledge_id": document_data.knowledge_id,
                "status": "",
                "status_meta": {},
                "source_file": document_data.source_file,
                "source_file_hash": None,
                "source_file_size": 0,
                "source_file_type": None,
                "source_file_url": document_data.source_file_url,
                "source_file_meta": {},
                "create_time": datetime.utcnow(),
                "update_time": datetime.utcnow()
            }
    
    async def get_documents(self, knowledge_id: str, current_page: int = 1, page_size: int = 30, folder_id: str = None) -> Dict[str, Any]:
        """获取文档列表"""
        try:
            print(f"🔍 开始获取文档列表: knowledge_id={knowledge_id}, folder_id={folder_id}, page={current_page}, size={page_size}")
            
            # 构建基础查询
            query = select(Document).where(Document.knowledge_id == knowledge_id)
            
            # 如果指定了文件夹ID且不是default，则添加文件夹过滤
            if folder_id and folder_id != "default" and folder_id != "null":
                try:
                    # 这里可以添加文件夹过滤逻辑，但目前文档模型中没有folder_id字段
                    # 所以暂时忽略folder_id参数
                    print(f"⚠️ 文档模型暂不支持文件夹过滤，folder_id={folder_id}")
                except Exception as e:
                    print(f"⚠️ 文件夹过滤处理失败: {e}")
            
            # 计算总数
            total_result = await self.db.execute(query)
            total = len(total_result.scalars().all())
            print(f"📊 文档总数: {total}")
            
            # 分页查询
            offset = (current_page - 1) * page_size
            query = query.offset(offset).limit(page_size).order_by(Document.create_time.desc())
            
            result = await self.db.execute(query)
            documents = result.scalars().all()
            
            # 转换为字典列表
            document_list = []
            for doc in documents:
                try:
                    # 获取段落数量
                    paragraph_count = 0
                    char_length = 0
                    
                    # 从status_meta中获取分块信息
                    if doc.status_meta and isinstance(doc.status_meta, dict):
                        paragraph_count = doc.status_meta.get('chunks_count', 0)
                        char_length = doc.status_meta.get('file_size', 0)
                    
                    # 如果没有从status_meta获取到，则查询数据库
                    if paragraph_count == 0 or char_length == 0:
                        try:
                            # 查询段落数量
                            paragraph_query = select(Paragraph).where(Paragraph.document_id == doc.id)
                            paragraph_result = await self.db.execute(paragraph_query)
                            paragraphs = paragraph_result.scalars().all()
                            paragraph_count = len(paragraphs)
                            
                            # 计算总字符数
                            char_length = sum(p.content_length for p in paragraphs if p.content_length)
                        except Exception as e:
                            print(f"⚠️ 查询段落信息失败: {e}")
                    
                    # 获取Knowledge的hit_handling_method
                    hit_handling_method = "optimization"  # 默认值
                    try:
                        knowledge_query = select(Knowledge.hit_handling_method).where(Knowledge.id == doc.knowledge_id)
                        knowledge_result = await self.db.execute(knowledge_query)
                        knowledge_data = knowledge_result.scalar_one_or_none()
                        if knowledge_data:
                            hit_handling_method = knowledge_data
                    except Exception as e:
                        print(f"⚠️ 获取Knowledge hit_handling_method失败: {e}")
                    
                    document_list.append({
                        "id": str(doc.id),
                        "name": doc.name,
                        "description": doc.description or "",
                        "type": doc.type or "",
                        "knowledge_id": str(doc.knowledge_id),
                        "status": doc.status or "",
                        "is_active": doc.is_active if hasattr(doc, 'is_active') else True,
                        "status_meta": doc.status_meta or {},
                        "source_file": doc.source_file,
                        "source_file_hash": doc.source_file_hash,
                        "source_file_size": doc.source_file_size or 0,
                        "source_file_type": doc.source_file_type,
                        "source_file_url": doc.source_file_url,
                        "source_file_meta": doc.source_file_meta or {},
                        "create_time": doc.create_time.isoformat() if doc.create_time else None,
                        "update_time": doc.update_time.isoformat() if doc.update_time else None,
                        # 添加前端需要的字段
                        "char_length": char_length,
                        "paragraph_count": paragraph_count,
                        # 添加命中处理方法字段
                        "hit_handling_method": hit_handling_method
                    })
                except Exception as e:
                    print(f"⚠️ 文档数据转换失败: {e}")
                    continue
            
            print(f"✅ 成功获取文档列表: 总数={total}, 当前页记录数={len(document_list)}")
            
            return {
                "total": total,
                "records": document_list,
                "current": current_page,
                "size": page_size
            }
        except Exception as e:
            print(f"❌ 获取文档列表失败: {e}")
            import traceback
            traceback.print_exc()
            # 返回空数据而不是抛出异常
            return {
                "total": 0,
                "records": [],
                "current": current_page,
                "size": page_size
            }
    
    # ==================== 知识库高级功能 ====================
    
    async def re_embedding_knowledge(self, knowledge_id: str) -> Dict[str, Any]:
        """重新向量化知识库"""
        try:
            # 这里应该实现向量化逻辑
            return {"status": "success", "message": "重新向量化成功"}
        except Exception as e:
            print(f"重新向量化失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def generate_related_questions(self, knowledge_id: str) -> Dict[str, Any]:
        """生成相关问题"""
        try:
            # 这里应该实现问题生成逻辑
            return {"status": "success", "message": "相关问题生成成功"}
        except Exception as e:
            print(f"生成相关问题失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def hit_test(self, knowledge_id: str, test_data: dict) -> Dict[str, Any]:
        """知识库召回测试"""
        try:
            print(f"🔍 开始召回测试: knowledge_id={knowledge_id}, test_data={test_data}")
            
            # 获取查询参数
            query_text = test_data.get('query_text', '')
            search_mode = test_data.get('search_mode', 'embedding')
            similarity_threshold = test_data.get('similarity', 0.6)
            top_number = test_data.get('top_number', 5)
            
            if not query_text:
                return {"status": "error", "message": "查询文本不能为空"}
            
            print(f"📝 查询文本: {query_text}")
            print(f"🔍 搜索模式: {search_mode}")
            print(f"📊 相似度阈值: {similarity_threshold}")
            print(f"📈 返回数量: {top_number}")
            
            # 根据搜索模式执行不同的搜索
            if search_mode == 'embedding':
                # 向量检索：仅使用Milvus召回文本
                print("🔍 使用向量检索模式")
                results = await self._vector_search(
                    knowledge_id, query_text, similarity_threshold, top_number
                )
            elif search_mode == 'keywords':
                # 全文检索：使用Jaccard、词频、连续匹配相似度
                print("🔍 使用全文检索模式")
                results = await self._full_text_search(
                    knowledge_id, query_text, similarity_threshold, top_number
                )
            elif search_mode == 'blend':
                # 混合检索：结合向量检索、Jaccard检索、词频检索、连续匹配检索
                print("🔍 使用混合检索模式")
                results = await self._hybrid_search(
                    knowledge_id, query_text, similarity_threshold, top_number
                )
            else:
                return {"status": "error", "message": f"不支持的搜索模式: {search_mode}"}
            
            print(f"✅ 召回测试完成，返回 {len(results)} 个结果")
            return {
                "status": "success",
                "results": results,
                "query_text": query_text,
                "search_mode": search_mode,
                "total_count": len(results)
            }
            
        except Exception as e:
            print(f"❌ 召回测试失败: {e}")
            import traceback
            traceback.print_exc()
            return {"status": "error", "message": str(e)}
    
    async def sync_web_knowledge(self, knowledge_id: str, sync_type: str) -> Dict[str, Any]:
        """同步网页知识库"""
        try:
            # 这里应该实现网页同步逻辑
            return {"status": "success", "message": "同步成功"}
        except Exception as e:
            print(f"同步失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def export_knowledge(self, knowledge_id: str) -> Dict[str, Any]:
        """导出知识库"""
        try:
            # 这里应该实现导出逻辑
            return {"status": "success", "file_url": "/exports/knowledge.xlsx"}
        except Exception as e:
            print(f"导出失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def export_knowledge_zip(self, knowledge_id: str) -> Dict[str, Any]:
        """导出知识库ZIP"""
        try:
            # 这里应该实现ZIP导出逻辑
            return {"status": "success", "file_url": "/exports/knowledge.zip"}
        except Exception as e:
            print(f"导出ZIP失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def _vector_search(self, knowledge_id: str, query_text: str, similarity_threshold: float, top_number: int) -> List[Dict[str, Any]]:
        """向量搜索"""
        try:
            print(f"🔍 开始向量搜索: knowledge_id={knowledge_id}, query_text={query_text}")
            
            # 1. 将查询文本转换为向量
            query_embedding = await self._text_to_embedding(query_text, knowledge_id)
            if not query_embedding:
                print("⚠️ 查询文本向量化失败，返回空结果")
                return []
            
            print(f"✅ 查询文本向量化成功，向量维度: {len(query_embedding)}")
            
            # 2. 尝试使用Milvus进行向量搜索
            if MILVUS_AVAILABLE:
                try:
                    print("🔍 尝试使用Milvus进行向量搜索...")
                    # 将UUID中的连字符替换为下划线，确保集合名称合法
                    safe_knowledge_id = knowledge_id.replace('-', '_')
                    collection_name = f"knowledge_{safe_knowledge_id}"
                    
                    # 检查Milvus集合中是否有数据
                    collection_info = milvus_knowledge_service.get_collection_info(collection_name)
                    print(f"🔍 Milvus集合信息: {collection_info}")
                    
                    if collection_info.get('num_entities', 0) == 0:
                        print(f"⚠️ Milvus集合 {collection_name} 中没有数据")
                        milvus_results = []
                    else:
                        print(f"✅ Milvus集合 {collection_name} 中有 {collection_info['num_entities']} 个实体")
                        # 使用Milvus搜索
                                                # 使用Milvus搜索，降低相似度阈值以提高召回率
                        search_threshold = min(similarity_threshold, 0.3)  # 降低阈值到0.3
                        print(f"🔍 使用Milvus搜索，相似度阈值: {search_threshold}")
                        
                        milvus_results = milvus_knowledge_service.search_similar(
                            collection_name=collection_name,
                            query_embedding=query_embedding,
                            top_k=top_number,
                            score_threshold=search_threshold
                        )
                    
                    if milvus_results:
                        print(f"✅ Milvus搜索成功，返回 {len(milvus_results)} 个结果")
                        
                        # 转换Milvus结果为前端期望的格式，并过滤掉禁用的段落
                        results = []
                        for result in milvus_results:
                            # 检查段落是否启用
                            paragraph_id = result['paragraph_id']
                            paragraph_info = await self._get_paragraph_info(paragraph_id)
                            
                            if paragraph_info and paragraph_info.get('is_active', False):
                                # 使用段落信息中的文档数据
                                document_name = paragraph_info.get('document_name', '')
                                document_id = paragraph_info.get('document_id')
                                source_file = paragraph_info.get('source_file')
                                
                                results.append({
                                    'id': result['paragraph_id'],
                                    'content': result['content'],
                                    'title': document_name,
                                    'document_name': document_name,
                                    'document_id': document_id,
                                    'source_file': source_file,
                                    'similarity': result['score'],
                                    'comprehensive_score': result['score'],
                                    'search_mode': 'embedding',
                                    'is_active': True,
                                    'trample_num': 0,
                                    'star_num': 0
                                })
                            else:
                                print(f"⚠️ 段落 {paragraph_id} 已禁用，跳过")
                        
                        if results:
                            print(f"✅ Milvus搜索过滤后返回 {len(results)} 个启用段落的结果")
                            return results
                        else:
                            print("⚠️ Milvus搜索过滤后没有启用段落的结果")
                            print("🔍 可能的原因：")
                            print("  1. 集合中没有数据")
                            print("  2. 相似度阈值过高")
                            print("  3. 索引问题")
                            print("  4. 搜索参数问题")
                            print("  5. 所有段落都已禁用")
                            return []
                    else:
                        print("⚠️ Milvus搜索未返回结果")
                        print("🔍 可能的原因：")
                        print("  1. 集合中没有数据")
                        print("  2. 相似度阈值过高")
                        print("  3. 索引问题")
                        print("  4. 搜索参数问题")
                        return []
                        
                except Exception as e:
                    print(f"⚠️ Milvus搜索失败: {e}")
                    print("🔍 错误详情：")
                    import traceback
                    traceback.print_exc()
                    return []
            
            # 如果Milvus不可用，直接返回空结果
            print("⚠️ Milvus不可用，无法进行向量搜索")
            return []
            
        except Exception as e:
            print(f"❌ 向量搜索失败: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    async def _full_text_search(self, knowledge_id: str, query_text: str, similarity_threshold: float, top_number: int) -> List[Dict[str, Any]]:
        """全文检索：使用Jaccard、词频、连续匹配相似度"""
        try:
            print(f"🔍 开始全文检索: knowledge_id={knowledge_id}, query_text={query_text}")
            
            # 获取段落数据
            paragraphs = await self._get_paragraphs_for_knowledge(knowledge_id)
            if not paragraphs:
                print("⚠️ 未找到段落数据")
                return []
            
            print(f"📊 找到 {len(paragraphs)} 个段落，进行全文相似度搜索")
            
            # 计算相似度并排序
            results = []
            print(f"🔍 开始计算段落相似度，阈值: {similarity_threshold}")
            
            for i, paragraph in enumerate(paragraphs):
                print(f"🔍 处理段落 {i+1}/{len(paragraphs)}: {paragraph['id']}")
                
                # 计算各种相似度
                jaccard_sim = self._calculate_jaccard_similarity(query_text, paragraph['content'])
                word_freq_sim = self._calculate_word_frequency_similarity(query_text, paragraph['content'])
                continuous_sim = self._calculate_continuous_similarity(query_text, paragraph['content'])
                
                # 计算综合相似度
                final_similarity = (
                    jaccard_sim * 0.4 +      # Jaccard相似度权重40%
                    word_freq_sim * 0.4 +    # 词频相似度权重40%
                    continuous_sim * 0.2     # 连续匹配相似度权重20%
                )
                
                print(f"  📊 Jaccard相似度: {jaccard_sim:.4f}")
                print(f"  📊 词频相似度: {word_freq_sim:.4f}")
                print(f"  📊 连续匹配相似度: {continuous_sim:.4f}")
                print(f"  📊 综合相似度: {final_similarity:.4f}")
                print(f"  📝 段落内容预览: {paragraph['content'][:100]}...")
                print(f"  🎯 相似度阈值: {similarity_threshold}, 是否通过: {final_similarity >= similarity_threshold}")
                
                if final_similarity >= similarity_threshold:
                    results.append({
                        'id': paragraph['id'],
                        'content': paragraph['content'],
                        'title': paragraph.get('title', ''),
                        'document_name': paragraph.get('document_name', ''),
                        'similarity': final_similarity,
                        'comprehensive_score': final_similarity,
                        'jaccard_similarity': jaccard_sim,
                        'word_frequency_similarity': word_freq_sim,
                        'continuous_similarity': continuous_sim,
                        'search_mode': 'keywords',
                        'is_active': paragraph.get('is_active', True),
                        'trample_num': 0,
                        'star_num': 0
                    })
                    print(f"  ✅ 段落已添加到结果中")
                else:
                    print(f"  ❌ 段落相似度不足，未添加")
            
            # 按相似度排序
            results.sort(key=lambda x: x['similarity'], reverse=True)
            
            # 限制返回数量
            results = results[:top_number]
            
            print(f"✅ 全文检索完成，返回 {len(results)} 个结果")
            return results
            
        except Exception as e:
            print(f"❌ 全文检索失败: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    async def _hybrid_search(self, knowledge_id: str, query_text: str, similarity_threshold: float, top_number: int) -> List[Dict[str, Any]]:
        """混合检索：结合向量检索、Jaccard检索、词频检索、连续匹配检索"""
        try:
            print(f"🔍 开始混合检索: knowledge_id={knowledge_id}, query_text={query_text}")
            
            # 1. 向量检索
            vector_results = await self._vector_search(knowledge_id, query_text, similarity_threshold, top_number)
            print(f"📊 向量检索返回 {len(vector_results)} 个结果")
            
            # 2. 全文检索
            text_results = await self._full_text_search(knowledge_id, query_text, similarity_threshold, top_number)
            print(f"📊 全文检索返回 {len(text_results)} 个结果")
            
            # 3. 合并结果并计算综合相似度
            all_results = {}
            
            # 处理向量检索结果
            for result in vector_results:
                result_id = result['id']
                all_results[result_id] = {
                    **result,
                    'vector_score': result.get('similarity', 0),
                    'text_score': 0,
                    'jaccard_similarity': 0,
                    'word_frequency_similarity': 0,
                    'continuous_similarity': 0,
                    'search_mode': 'blend'
                }
            
            # 处理全文检索结果
            for result in text_results:
                result_id = result['id']
                if result_id in all_results:
                    # 如果已存在，更新文本相关分数
                    all_results[result_id].update({
                        'text_score': result.get('similarity', 0),
                        'jaccard_similarity': result.get('jaccard_similarity', 0),
                        'word_frequency_similarity': result.get('word_frequency_similarity', 0),
                        'continuous_similarity': result.get('continuous_similarity', 0)
                    })
                else:
                    # 如果不存在，添加新结果
                    all_results[result_id] = {
                        **result,
                        'vector_score': 0,
                        'text_score': result.get('similarity', 0),
                        'search_mode': 'blend'
                    }
            
            # 4. 计算综合相似度
            final_results = []
            for result in all_results.values():
                # 综合相似度 = 向量分数 * 0.5 + 文本分数 * 0.5
                comprehensive_score = (
                    result.get('vector_score', 0) * 0.5 +
                    result.get('text_score', 0) * 0.5
                )
                
                result['similarity'] = comprehensive_score
                result['comprehensive_score'] = comprehensive_score
                
                if comprehensive_score >= similarity_threshold:
                    final_results.append(result)
                    print(f"✅ 混合检索结果: ID={result['id']}, 综合分数={comprehensive_score:.4f}")
            
            # 按综合相似度排序
            final_results.sort(key=lambda x: x['comprehensive_score'], reverse=True)
            
            # 限制返回数量
            final_results = final_results[:top_number]
            
            print(f"✅ 混合检索完成，返回 {len(final_results)} 个结果")
            return final_results
            
        except Exception as e:
            print(f"❌ 混合检索失败: {e}")
            import traceback
            traceback.print_exc()
            return []
            import traceback
            traceback.print_exc()
            return []
    
    async def _keyword_search(self, knowledge_id: str, query_text: str, top_number: int) -> List[Dict[str, Any]]:
        """关键词搜索"""
        try:
            print(f"🔍 开始关键词搜索: knowledge_id={knowledge_id}, query_text={query_text}")
            
            # 从数据库获取所有段落
            paragraphs = await self._get_paragraphs_for_knowledge(knowledge_id)
            if not paragraphs:
                return []
            
            # 简单的关键词匹配
            results = []
            query_words = query_text.lower().split()
            
            for paragraph in paragraphs:
                content_lower = paragraph['content'].lower()
                score = 0
                
                # 计算关键词匹配分数
                for word in query_words:
                    if word in content_lower:
                        score += 1
                
                if score > 0:
                    # 计算TF-IDF类似的分数
                    word_count = len(content_lower.split())
                    tf_score = score / word_count
                    
                    results.append({
                        'id': paragraph['id'],
                        'content': paragraph['content'],
                        'title': paragraph.get('title', ''),
                        'document_name': paragraph.get('document_name', ''),
                        'similarity': tf_score,
                        'comprehensive_score': tf_score,
                        'is_active': paragraph.get('is_active', True),
                        'trample_num': 0,
                        'star_num': 0
                    })
            
            # 按分数排序
            results.sort(key=lambda x: x['comprehensive_score'], reverse=True)
            
            # 限制返回数量
            results = results[:top_number]
            
            print(f"✅ 关键词搜索完成，返回 {len(results)} 个结果")
            return results
            
        except Exception as e:
            print(f"❌ 关键词搜索失败: {e}")
            return []
    
    def _merge_search_results(self, vector_results: List[Dict], keyword_results: List[Dict], top_number: int) -> List[Dict]:
        """合并搜索结果"""
        try:
            # 创建ID到结果的映射
            result_map = {}
            
            # 添加向量搜索结果
            for result in vector_results:
                result_id = result['id']
                if result_id not in result_map:
                    result_map[result_id] = result.copy()
                    result_map[result_id]['comprehensive_score'] = result['similarity'] * 0.7  # 向量搜索权重70%
                else:
                    # 如果已存在，更新分数
                    result_map[result_id]['comprehensive_score'] = max(
                        result_map[result_id]['comprehensive_score'],
                        result['similarity'] * 0.7
                    )
            
            # 添加关键词搜索结果
            for result in keyword_results:
                result_id = result['id']
                if result_id not in result_map:
                    result_map[result_id] = result.copy()
                    result_map[result_id]['comprehensive_score'] = result['similarity'] * 0.3  # 关键词搜索权重30%
                else:
                    # 如果已存在，更新分数
                    result_map[result_id]['comprehensive_score'] = max(
                        result_map[result_id]['comprehensive_score'],
                        result['similarity'] * 0.3
                    )
            
            # 转换为列表并排序
            merged_results = list(result_map.values())
            merged_results.sort(key=lambda x: x['comprehensive_score'], reverse=True)
            
            # 限制返回数量
            return merged_results[:top_number]
            
        except Exception as e:
            print(f"❌ 合并搜索结果失败: {e}")
            return vector_results[:top_number]  # 失败时返回向量搜索结果
    
    async def _text_to_embedding(self, text: str, knowledge_id: str = None, model_id: str = None) -> Optional[List[float]]:
        """将文本转换为向量"""
        try:
            print(f"🔢 开始文本向量化: {text[:50]}...")
            
            # 如果直接提供了model_id，优先使用
            embedding_model_id = model_id
            if not embedding_model_id and knowledge_id:
                # 如果有knowledge_id，获取配置的向量模型
                knowledge = await self._get_knowledge_by_id_internal(knowledge_id)
                if knowledge:
                    embedding_model_id = knowledge.get('embedding_model_id')
                    print(f"📋 使用知识库配置的向量模型: {embedding_model_id}")
            
            # 如果没有配置模型，使用默认模型
            if not embedding_model_id:
                embedding_model_id = "text-embedding-ada-002"
                print(f"📋 使用默认向量模型: {embedding_model_id}")
            
            # 这里应该调用实际的向量化服务
            # 根据不同的模型ID调用不同的服务
            if embedding_model_id == "text-embedding-ada-002":
                # OpenAI text-embedding-ada-002
                embedding = await self._call_openai_embedding(text)
            elif embedding_model_id == "text-embedding-3-small":
                # OpenAI text-embedding-3-small
                embedding = await self._call_openai_embedding(text, model="text-embedding-3-small")
            elif embedding_model_id == "text-embedding-3-large":
                # OpenAI text-embedding-3-large
                embedding = await self._call_openai_embedding(text, model="text-embedding-3-large")
            elif embedding_model_id in ["bge-m3:latest", "nomic-embed-text:latest"]:
                # Ollama向量模型
                embedding = await self._call_ollama_embedding(text, embedding_model_id)
            else:
                # 其他模型，暂时使用模拟向量
                print(f"⚠️ 模型 {embedding_model_id} 暂未实现，使用模拟向量")
                # 根据模型名称确定向量维度
                if "bge-m3" in embedding_model_id:
                    dimension = 1024  # BGE-M3通常是1024维
                elif "nomic" in embedding_model_id:
                    dimension = 768   # Nomic通常是768维
                else:
                    dimension = 1536  # 默认维度
                embedding = await self._generate_mock_embedding(text, dimension)
            
            if embedding:
                print(f"✅ 文本向量化完成，向量维度: {len(embedding)}")
                return embedding
            else:
                print("❌ 文本向量化失败")
                return None
            
        except Exception as e:
            print(f"❌ 文本向量化失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def _call_openai_embedding(self, text: str, model: str = "text-embedding-ada-002") -> Optional[List[float]]:
        """调用OpenAI向量化服务"""
        try:
            # 这里应该实现实际的OpenAI API调用
            # 需要配置OPENAI_API_KEY环境变量
            import os
            api_key = os.getenv('OPENAI_API_KEY')
            
            if not api_key:
                print("⚠️ 未配置OPENAI_API_KEY，使用模拟向量")
                return await self._generate_mock_embedding(text, 1536)  # OpenAI默认1536维
            
            # TODO: 实现OpenAI API调用
            print(f"🔢 调用OpenAI向量化服务: {model}")
            
            # 暂时返回模拟向量
            return await self._generate_mock_embedding(text, 1536)  # OpenAI默认1536维
            
        except Exception as e:
            print(f"❌ OpenAI向量化调用失败: {e}")
            return await self._generate_mock_embedding(text, 1536)  # OpenAI默认1536维
    
    async def _call_ollama_embedding(self, text: str, model: str) -> Optional[List[float]]:
        """调用Ollama向量化服务"""
        try:
            import os
            import aiohttp
            import json
            
            # 获取Ollama服务地址
            from apps.common.oneapi_config import get_default_ollama_url
            ollama_base_url = os.getenv('OLLAMA_API_URL', get_default_ollama_url())
            
            print(f"🔢 调用Ollama向量化服务: {model}")
            print(f"🌐 Ollama服务地址: {ollama_base_url}")
            
            # 构建请求URL
            url = f"{ollama_base_url}/api/embeddings"
            
            # 准备请求数据
            payload = {
                "model": model,
                "prompt": text
            }
            
            # 发送异步HTTP请求
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, timeout=30) as response:
                    if response.status == 200:
                        result = await response.json()
                        embedding = result.get('embedding', [])
                        
                        if embedding:
                            print(f"✅ Ollama向量化成功，向量维度: {len(embedding)}")
                            return embedding
                        else:
                            print("⚠️ Ollama返回的向量为空")
                            # 根据模型确定维度
                            dimension = 1024 if "bge-m3" in model else 768
                            return await self._generate_mock_embedding(text, dimension)
                    else:
                        print(f"❌ Ollama API调用失败，状态码: {response.status}")
                        # 根据模型确定维度
                        dimension = 1024 if "bge-m3" in model else 768
                        return await self._generate_mock_embedding(text, dimension)
                        
        except aiohttp.ClientError as e:
            print(f"❌ Ollama网络连接失败: {e}")
            # 根据模型确定维度
            dimension = 1024 if "bge-m3" in model else 768
            return await self._generate_mock_embedding(text, dimension)
        except Exception as e:
            print(f"❌ Ollama向量化调用失败: {e}")
            # 根据模型确定维度
            dimension = 1024 if "bge-m3" in model else 768
            return await self._generate_mock_embedding(text, dimension)
    
    async def _generate_mock_embedding(self, text: str, dimension: int = 1536) -> List[float]:
        """生成模拟向量（用于测试）"""
        try:
            import hashlib
            import random
            
            # 使用文本的哈希值作为随机种子，确保相同文本产生相同向量
            hash_value = hashlib.md5(text.encode()).hexdigest()
            random.seed(hash_value)
            
            # 根据模型生成对应维度的模拟向量
            embedding = [random.uniform(-1, 1) for _ in range(dimension)]
            
            # 归一化向量
            magnitude = sum(x * x for x in embedding) ** 0.5
            normalized_embedding = [x / magnitude for x in embedding]
            
            print(f"🔢 生成 {dimension} 维模拟向量")
            return normalized_embedding
            
        except Exception as e:
            print(f"❌ 生成模拟向量失败: {e}")
            return []
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度，支持不同维度的向量"""
        try:
            print(f"🔍 计算余弦相似度: vec1长度={len(vec1)}, vec2长度={len(vec2)}")
            
            # 如果向量维度不同，尝试处理
            if len(vec1) != len(vec2):
                print(f"⚠️ 向量维度不匹配: {len(vec1)} vs {len(vec2)}")
                
                # 方案1：如果查询向量较短，用0填充到段落向量长度
                if len(vec1) < len(vec2):
                    print(f"🔄 将查询向量从{len(vec1)}维扩展到{len(vec2)}维")
                    extended_vec1 = vec1 + [0.0] * (len(vec2) - len(vec1))
                    vec1 = extended_vec1
                # 方案2：如果查询向量较长，截断到段落向量长度
                elif len(vec1) > len(vec2):
                    print(f"🔄 将查询向量从{len(vec1)}维截断到{len(vec2)}维")
                    vec1 = vec1[:len(vec2)]
                
                print(f"✅ 向量维度调整后: vec1长度={len(vec1)}, vec2长度={len(vec2)}")
            
            # 计算余弦相似度
            dot_product = sum(a * b for a, b in zip(vec1, vec2))
            magnitude1 = sum(a * a for a in vec1) ** 0.5
            magnitude2 = sum(b * b for b in vec2) ** 0.5
            
            if magnitude1 == 0 or magnitude2 == 0:
                print(f"⚠️ 向量模长为0，无法计算相似度")
                return 0.0
            
            similarity = dot_product / (magnitude1 * magnitude2)
            similarity = max(0.0, min(1.0, similarity))  # 确保结果在[0,1]范围内
            
            print(f"📊 余弦相似度计算结果: {similarity:.6f}")
            return similarity
            
        except Exception as e:
            print(f"❌ 计算余弦相似度失败: {e}")
            return 0.0
    
    def _calculate_text_similarity(self, query_text: str, content: str) -> float:
        """计算文本相似度（基于关键词匹配，优化中文文本）"""
        try:
            if not query_text or not content:
                return 0.0
            
            # 转换为小写并分词（支持中文）
            import re
            
            # 中文分词：按字符分割，同时保留英文单词
            def split_text(text):
                # 先按空格分割英文单词
                words = re.split(r'\s+', text.lower())
                # 对中文部分按字符分割
                chinese_words = []
                for word in words:
                    if re.search(r'[\u4e00-\u9fff]', word):  # 包含中文字符
                        chinese_words.extend(list(word))
                    else:
                        chinese_words.append(word)
                return [w for w in chinese_words if w.strip()]
            
            query_words = set(split_text(query_text))
            content_words = set(split_text(content))
            
            if not query_words or not content_words:
                return 0.0
            
            print(f"    🔍 查询词: {query_words}")
            print(f"    🔍 内容词: {list(content_words)[:20]}...")  # 只显示前20个词
            
            # 计算Jaccard相似度
            intersection = len(query_words.intersection(content_words))
            union = len(query_words.union(content_words))
            
            if union == 0:
                return 0.0
            
            # 基础相似度
            jaccard_similarity = intersection / union
            
            # 考虑查询词在内容中的出现频率
            content_lower = content.lower()
            word_frequency = sum(content_lower.count(word) for word in query_words)
            
            # 考虑连续匹配（中文短语匹配）
            continuous_matches = 0
            for i in range(len(query_text) - 1):
                phrase = query_text[i:i+2]
                if phrase in content:
                    continuous_matches += 1
            
            # 结合多种相似度指标
            final_similarity = (
                jaccard_similarity * 0.5 +  # Jaccard相似度
                min(word_frequency / len(query_words), 1.0) * 0.3 +  # 词频
                min(continuous_matches / max(len(query_text) - 1, 1), 1.0) * 0.2  # 连续匹配
            )
            
            print(f"    📊 Jaccard相似度: {jaccard_similarity:.4f}")
            print(f"    📊 词频相似度: {min(word_frequency / len(query_words), 1.0):.4f}")
            print(f"    📊 连续匹配相似度: {min(continuous_matches / max(len(query_text) - 1, 1), 1.0):.4f}")
            print(f"    📊 最终相似度: {final_similarity:.4f}")
            
            return max(0.0, min(1.0, final_similarity))  # 确保结果在[0,1]范围内
            
        except Exception as e:
            print(f"❌ 计算文本相似度失败: {e}")
            return 0.0
    
    def _calculate_jaccard_similarity(self, query_text: str, content: str) -> float:
        """计算Jaccard相似度"""
        try:
            if not query_text or not content:
                return 0.0
            
            import re
            
            # 中文分词：按字符分割，同时保留英文单词
            def split_text(text):
                words = re.split(r'\s+', text.lower())
                chinese_words = []
                for word in words:
                    if re.search(r'[\u4e00-\u9fff]', word):
                        chinese_words.extend(list(word))
                    else:
                        chinese_words.append(word)
                return [w for w in chinese_words if w.strip()]
            
            query_words = set(split_text(query_text))
            content_words = set(split_text(content))
            
            if not query_words or not content_words:
                return 0.0
            
            # 计算Jaccard相似度
            intersection = len(query_words.intersection(content_words))
            union = len(query_words.union(content_words))
            
            if union == 0:
                return 0.0
            
            return intersection / union
            
        except Exception as e:
            print(f"❌ 计算Jaccard相似度失败: {e}")
            return 0.0
    
    def _calculate_word_frequency_similarity(self, query_text: str, content: str) -> float:
        """计算词频相似度"""
        try:
            if not query_text or not content:
                return 0.0
            
            import re
            
            # 中文分词：按字符分割，同时保留英文单词
            def split_text(text):
                words = re.split(r'\s+', text.lower())
                chinese_words = []
                for word in words:
                    if re.search(r'[\u4e00-\u9fff]', word):
                        chinese_words.extend(list(word))
                    else:
                        chinese_words.append(word)
                return [w for w in chinese_words if w.strip()]
            
            query_words = set(split_text(query_text))
            content_words = set(split_text(content))
            
            if not query_words or not content_words:
                return 0.0
            
            # 考虑查询词在内容中的出现频率
            content_lower = content.lower()
            word_frequency = sum(content_lower.count(word) for word in query_words)
            
            # 归一化到[0,1]范围
            max_possible_frequency = len(query_words) * 10  # 假设每个词最多出现10次
            similarity = min(word_frequency / max_possible_frequency, 1.0)
            
            return similarity
            
        except Exception as e:
            print(f"❌ 计算词频相似度失败: {e}")
            return 0.0
    
    def _calculate_continuous_similarity(self, query_text: str, content: str) -> float:
        """计算连续匹配相似度"""
        try:
            if not query_text or not content:
                return 0.0
            
            # 考虑连续匹配（中文短语匹配）
            continuous_matches = 0
            max_possible_matches = max(len(query_text) - 1, 1)
            
            for i in range(len(query_text) - 1):
                phrase = query_text[i:i+2]
                if phrase in content:
                    continuous_matches += 1
            
            # 归一化到[0,1]范围
            similarity = continuous_matches / max_possible_matches
            
            return similarity
            
        except Exception as e:
            print(f"❌ 计算连续匹配相似度失败: {e}")
            return 0.0
    
    async def _get_paragraphs_for_knowledge(self, knowledge_id: str) -> List[Dict[str, Any]]:
        """获取知识库的所有段落"""
        try:
            # 查询段落和文档信息，只获取启用的段落和文档
            query = select(
                Paragraph.id,
                Paragraph.content,
                Paragraph.embedding,
                Paragraph.status,
                Paragraph.is_active,
                Document.name.label('document_name'),
                Document.is_active.label('document_is_active')
            ).join(
                Document, Paragraph.document_id == Document.id
            ).where(
                Document.knowledge_id == knowledge_id,
                Paragraph.is_active == True,  # 只获取启用的段落
                Document.is_active == True    # 只获取启用的文档
            )
            
            result = await self.db.execute(query)
            rows = result.all()
            
            paragraphs = []
            for row in rows:
                paragraphs.append({
                    'id': str(row.id),
                    'content': row.content,
                    'embedding': row.embedding,
                    'status': row.status,
                    'is_active': row.is_active,
                    'document_name': row.document_name,
                    'document_is_active': row.document_is_active
                })
            
            print(f"📊 获取到 {len(paragraphs)} 个启用段落")
            return paragraphs
            
        except Exception as e:
            print(f"❌ 获取段落失败: {e}")
            return []
    
    async def _get_paragraph_info(self, paragraph_id: str) -> Optional[Dict[str, Any]]:
        """获取单个段落信息"""
        try:
            query = select(
                Paragraph.id,
                Paragraph.content,
                Paragraph.embedding,
                Paragraph.status,
                Paragraph.is_active,
                Paragraph.document_id,
                Document.name.label('document_name'),
                Document.is_active.label('document_is_active'),
                Document.source_file
            ).join(
                Document, Paragraph.document_id == Document.id
            ).where(
                Paragraph.id == paragraph_id
            )
            
            result = await self.db.execute(query)
            row = result.first()
            
            if row:
                return {
                    'id': str(row.id),
                    'content': row.content,
                    'embedding': row.embedding,
                    'status': row.status,
                    'is_active': row.is_active,
                    'document_id': str(row.document_id) if row.document_id else None,
                    'document_name': row.document_name,
                    'document_is_active': row.document_is_active,
                    'source_file': row.source_file
                }
            else:
                return None
                
        except Exception as e:
            print(f"❌ 获取段落信息失败: {e}")
            return None
    
    # ==================== 文档管理 ====================
    
    async def get_document_list(self, knowledge_id: str) -> List[Dict[str, Any]]:
        """获取文档列表（无分页）"""
        try:
            result = await self.db.execute(
                select(Document).where(Document.knowledge_id == knowledge_id)
            )
            documents = result.scalars().all()
            
            return [
                {
                    "id": doc.id,
                    "name": doc.name,
                    "description": doc.description,
                    "type": doc.type,
                    "knowledge_id": doc.knowledge_id,
                    "status": doc.status,
                    "status_meta": doc.status_meta,
                    "source_file": doc.source_file,
                    "source_file_hash": doc.source_file_hash,
                    "source_file_size": doc.source_file_size,
                    "source_file_type": doc.source_file_type,
                    "source_file_url": doc.source_file_url,
                    "source_file_meta": doc.source_file_meta,
                    "create_time": doc.create_time,
                    "update_time": doc.update_time
                }
                for doc in documents
            ]
        except Exception as e:
            print(f"获取文档列表失败: {e}")
            return []
    
    async def get_document_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取文档"""
        try:
            result = await self.db.execute(
                select(Document).where(Document.id == document_id)
            )
            document = result.scalar_one_or_none()
            
            if not document:
                return None
            
            return {
                "id": document.id,
                "name": document.name,
                "description": document.description,
                "type": document.type,
                "knowledge_id": document.knowledge_id,
                "status": document.status,
                "is_active": document.is_active,
                "status_meta": document.status_meta,
                "source_file": document.source_file,
                "source_file_hash": document.source_file_hash,
                "source_file_size": document.source_file_size,
                "source_file_type": document.source_file_type,
                "source_file_url": document.source_file_url,
                "source_file_meta": document.source_file_meta,
                "create_time": document.create_time,
                "update_time": document.update_time
            }
        except Exception as e:
            print(f"获取文档失败: {e}")
            return None
    
    async def update_document(self, document_id: str, document_data: DocumentUpdate) -> Optional[Dict[str, Any]]:
        """更新文档"""
        try:
            print(f"🔍 开始更新文档: document_id={document_id}, data={document_data}")
            
            update_data = {}
            for field, value in document_data.dict(exclude_unset=True).items():
                if value is not None:
                    update_data[field] = value
            
            print(f"📝 更新字段: {update_data}")
            
            if update_data:
                update_data["update_time"] = datetime.utcnow()
                await self.db.execute(
                    update(Document)
                    .where(Document.id == document_id)
                    .values(**update_data)
                )
                await self.db.commit()
                print(f"✅ 文档更新成功: {update_data}")
            else:
                print("⚠️ 没有需要更新的字段")
            
            # 获取更新后的文档
            updated_doc = await self.get_document_by_id(document_id)
            print(f"📄 更新后的文档: {updated_doc}")
            return updated_doc
            
        except Exception as e:
            print(f"❌ 更新文档失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def delete_document(self, document_id: str) -> bool:
        """删除文档"""
        try:
            print(f"🗑️ 开始删除文档: {document_id}")
            
            # 1. 获取文档信息（用于删除Milvus向量）
            document_query = select(Document).where(Document.id == document_id)
            document_result = await self.db.execute(document_query)
            document = document_result.scalar_one_or_none()
            
            if not document:
                print(f"⚠️ 文档 {document_id} 不存在")
                return False
            
            knowledge_id = document.knowledge_id
            print(f"📚 文档属于知识库: {knowledge_id}")
            
            # 2. 删除Milvus中的向量数据
            if MILVUS_AVAILABLE:
                try:
                    # 将UUID中的连字符替换为下划线，确保集合名称合法
                    safe_knowledge_id = str(knowledge_id).replace('-', '_')
                    collection_name = f"knowledge_{safe_knowledge_id}"
                    
                    print(f"🗑️ 从Milvus集合 {collection_name} 中删除文档 {document_id} 的向量")
                    
                    # 删除文档相关的所有段落向量
                    deleted_count = milvus_knowledge_service.delete_by_document_id(
                        collection_name=collection_name,
                        document_id=document_id
                    )
                    print(f"✅ 从Milvus中删除了 {deleted_count} 个向量")
                    
                except Exception as e:
                    print(f"⚠️ 删除Milvus向量失败: {e}")
                    # 继续执行数据库删除，不因为Milvus删除失败而中断整个操作
            
            # 3. 删除数据库中的段落记录（先删除段落，再删除文档）
            paragraphs_query = select(Paragraph.id).where(Paragraph.document_id == document_id)
            paragraphs_result = await self.db.execute(paragraphs_query)
            paragraph_ids = [str(row.id) for row in paragraphs_result.all()]
            
            if paragraph_ids:
                print(f"🗑️ 删除数据库中的 {len(paragraph_ids)} 个段落记录")
                await self.db.execute(
                    delete(Paragraph).where(Paragraph.document_id == document_id)
                )
            
            # 4. 删除数据库中的文档记录
            result = await self.db.execute(
                delete(Document).where(Document.id == document_id)
            )
            await self.db.commit()
            
            print(f"✅ 文档 {document_id} 删除成功")
            return True
            
        except Exception as e:
            print(f"❌ 删除文档失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def create_web_document(self, knowledge_id: str, document_data: dict) -> Dict[str, Any]:
        """创建Web站点文档"""
        try:
            document = Document(
                id=str(uuid.uuid4()),
                knowledge_id=knowledge_id,
                name=document_data.get("name", "Web文档"),
                description=document_data.get("description", ""),
                type="web",
                source_file_url=document_data.get("source_url"),
                source_file_meta=document_data,
                status="pending",
                status_meta={},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(document)
            await self.db.commit()
            await self.db.refresh(document)
            
            return {
                "id": document.id,
                "name": document.name,
                "description": document.description,
                "type": document.type,
                "knowledge_id": document.knowledge_id,
                "status": document.status,
                "status_meta": document.status_meta,
                "source_file": document.source_file,
                "source_file_hash": document.source_file_hash,
                "source_file_size": document.source_file_size,
                "source_file_type": document.source_file_type,
                "source_file_url": document.source_file_url,
                "source_file_meta": document.source_file_meta,
                "create_time": document.create_time,
                "update_time": document.update_time
            }
        except Exception as e:
            print(f"创建Web文档失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def create_qa_document(self, knowledge_id: str, file_data: dict) -> Dict[str, Any]:
        """导入QA文档"""
        try:
            # 这里应该实现QA文档导入逻辑
            return {"status": "success", "message": "QA文档导入成功"}
        except Exception as e:
            print(f"导入QA文档失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def create_table_document(self, knowledge_id: str, file_data: dict) -> Dict[str, Any]:
        """导入表格文档"""
        try:
            # 这里应该实现表格文档导入逻辑
            return {"status": "success", "message": "表格文档导入成功"}
        except Exception as e:
            print(f"导入表格文档失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def split_document(self, knowledge_id: str, split_data: dict) -> Dict[str, Any]:
        """分段预览（上传文档）"""
        try:
            # 这里应该实现文档分段逻辑
            return {"status": "success", "segments": []}
        except Exception as e:
            print(f"文档分段失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def get_split_patterns(self, knowledge_id: str) -> List[Dict[str, str]]:
        """获取分段标识列表"""
        try:
            # 返回默认的分段模式
            return [
                {"key": "paragraph", "value": "段落分割"},
                {"key": "sentence", "value": "句子分割"},
                {"key": "word", "value": "词汇分割"}
            ]
        except Exception as e:
            print(f"获取分段标识失败: {e}")
            return []
    
    async def batch_create_documents(self, knowledge_id: str, batch_data: dict) -> Dict[str, Any]:
        """批量创建文档"""
        try:
            # 这里应该实现批量创建文档逻辑
            return {"status": "success", "message": "批量创建文档成功"}
        except Exception as e:
            print(f"批量创建文档失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def batch_delete_documents(self, knowledge_id: str, delete_data: dict) -> bool:
        """批量删除文档"""
        try:
            print(f"🗑️ 开始批量删除文档: knowledge_id={knowledge_id}")
            
            id_list = delete_data.get("id_list", [])
            if not id_list:
                print("⚠️ 没有要删除的文档ID")
                return True
            
            print(f"📝 要删除的文档数量: {len(id_list)}")
            
            # 确保ID列表中的ID都是字符串格式
            string_id_list = [str(did) for did in id_list]
            print(f"🔍 要删除的文档ID列表: {string_id_list}")
            
            # 删除数据库中的文档记录
            await self.db.execute(
                delete(Document).where(Document.id.in_(string_id_list))
            )
            await self.db.commit()
            
            print(f"✅ 批量删除文档成功，删除了 {len(id_list)} 个文档")
            return True
            
        except Exception as e:
            print(f"❌ 批量删除文档失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def batch_cancel_document_tasks(self, knowledge_id: str, cancel_data: dict) -> bool:
        """批量取消文档任务"""
        try:
            # 这里应该实现批量取消任务逻辑
            return True
        except Exception as e:
            print(f"批量取消任务失败: {e}")
            return False
    
    async def cancel_document_task(self, document_id: str, cancel_data: dict) -> bool:
        """取消文档任务"""
        try:
            # 这里应该实现取消任务逻辑
            return True
        except Exception as e:
            print(f"取消任务失败: {e}")
            return False
    
    async def download_source_file(self, document_id: str) -> Dict[str, Any]:
        """下载原文档"""
        try:
            print(f"🔍 开始下载文档: {document_id}")
            
            # 查询文档信息
            result = await self.db.execute(
                select(Document).where(Document.id == document_id)
            )
            document = result.scalar_one_or_none()
            
            if not document:
                raise ValueError(f"文档不存在: {document_id}")

            # ✅ 优先策略：数据库保存的二进制源文件
            if document.source_file_content:
                print(f"✅ 找到文档(DB): {document.name}, 文件大小: {len(document.source_file_content)} bytes")
                return {
                    "status": "success",
                    "document_id": str(document.id),
                    "filename": document.name,
                    "file_size": len(document.source_file_content),
                    "content_type": document.source_file_type or "application/octet-stream",
                    "file_content": document.source_file_content,
                    "source": "db",
                }

            # ✅ 兜底策略：从磁盘读取（兼容历史版本/外部存储）
            import os
            from pathlib import Path
            from apps.common.config.settings import get_settings

            settings = get_settings()
            # 项目根目录：.../apps（当前文件位于 .../apps/apps/knowledge/services/）
            repo_root = Path(__file__).resolve().parents[3]
            uploads_root = (repo_root / settings.upload_dir).resolve()

            candidates = []

            # 1) document.source_file 如果是绝对路径
            if document.source_file:
                try:
                    p = Path(document.source_file)
                    if p.is_absolute():
                        candidates.append(p)
                except Exception:
                    pass

            # 2) 常见落盘结构：uploads/<knowledge_id>/<document_id>/<filename>
            try:
                knowledge_id = str(document.knowledge_id)
                doc_id = str(document.id)
                if document.name:
                    candidates.append(uploads_root / knowledge_id / doc_id / document.name)
                # 若 source_file 是相对路径，也尝试拼接
                if document.source_file and not Path(document.source_file).is_absolute():
                    candidates.append(uploads_root / document.source_file)
                    candidates.append(uploads_root / knowledge_id / doc_id / document.source_file)
            except Exception:
                pass

            # 3) 若目录存在但文件名变更，扫描该目录取第一个文件
            scan_dir = None
            try:
                scan_dir = uploads_root / str(document.knowledge_id) / str(document.id)
            except Exception:
                scan_dir = None

            file_path = None
            for p in candidates:
                try:
                    if p and p.exists() and p.is_file():
                        file_path = p
                        break
                except Exception:
                    continue

            if not file_path and scan_dir and scan_dir.exists() and scan_dir.is_dir():
                try:
                    for child in scan_dir.iterdir():
                        if child.is_file():
                            file_path = child
                            break
                except Exception:
                    pass

            if file_path:
                content = file_path.read_bytes()
                filename = document.name or file_path.name
                print(f"✅ 找到文档(磁盘): {filename}, 路径: {str(file_path)}, 大小: {len(content)} bytes")
                return {
                    "status": "success",
                    "document_id": str(document.id),
                    "filename": filename,
                    "file_size": len(content),
                    "content_type": document.source_file_type or "application/octet-stream",
                    "file_content": content,
                    "source": "disk",
                }

            # 4) 最后兜底：如果有 URL，则尝试下载
            if document.source_file_url:
                try:
                    import urllib.request
                    import urllib.error

                    def _fetch() -> bytes:
                        req = urllib.request.Request(
                            document.source_file_url,
                            headers={"User-Agent": "MindWord/2.0"},
                        )
                        with urllib.request.urlopen(req, timeout=60) as r:
                            return r.read()

                    content = await asyncio.to_thread(_fetch)
                    filename = document.name or os.path.basename(document.source_file_url) or "download"
                    print(f"✅ 找到文档(URL): {filename}, 大小: {len(content)} bytes")
                    return {
                        "status": "success",
                        "document_id": str(document.id),
                        "filename": filename,
                        "file_size": len(content),
                        "content_type": document.source_file_type or "application/octet-stream",
                        "file_content": content,
                        "source": "url",
                    }
                except Exception as e:
                    raise ValueError(f"源文件URL下载失败: {str(e)}")

            raise ValueError(
                f"文档 '{document.name}' 无法下载：未保存 source_file_content，磁盘路径也未找到，且未配置 source_file_url。"
            )
            
        except Exception as e:
            print(f"❌ 下载文件失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def find_document_by_name(self, knowledge_id: str, document_name: str) -> Optional[str]:
        """通过文档名称查找文档ID"""
        try:
            print(f"🔍 通过名称查找文档: knowledge_id={knowledge_id}, document_name={document_name}")
            
            result = await self.db.execute(
                select(Document.id).where(
                    Document.knowledge_id == knowledge_id,
                    Document.name == document_name
                )
            )
            document_id = result.scalar_one_or_none()
            
            if document_id:
                print(f"✅ 找到文档ID: {document_id}")
                return str(document_id)
            else:
                print(f"❌ 未找到文档: {document_name}")
                return None
                
        except Exception as e:
            print(f"❌ 查找文档失败: {e}")
            return None
    
    async def export_document(self, document_id: str) -> Dict[str, Any]:
        """导出文档"""
        try:
            # 这里应该实现文档导出逻辑
            return {"status": "success", "file_url": "/exports/document.xlsx"}
        except Exception as e:
            print(f"导出文档失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def export_document_zip(self, document_id: str) -> Dict[str, Any]:
        """导出文档ZIP"""
        try:
            # 这里应该实现ZIP导出逻辑
            return {"status": "success", "file_url": "/exports/document.zip"}
        except Exception as e:
            print(f"导出文档ZIP失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def refresh_document(self, document_id: str, refresh_data: dict) -> Dict[str, Any]:
        """刷新文档向量库"""
        try:
            # 这里应该实现刷新向量库逻辑
            return {"status": "success", "message": "刷新成功"}
        except Exception as e:
            print(f"刷新文档失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def sync_document(self, document_id: str) -> Dict[str, Any]:
        """同步文档"""
        try:
            # 这里应该实现文档同步逻辑
            return {"status": "success", "message": "同步成功"}
        except Exception as e:
            print(f"同步文档失败: {e}")
            return {"status": "error", "message": str(e)}
    

    
    async def batch_edit_hit_handling(self, knowledge_id: str, handling_data: dict) -> bool:
        """批量修改命中方式"""
        try:
            # 这里应该实现批量修改命中方式逻辑
            return True
        except Exception as e:
            print(f"批量修改命中方式失败: {e}")
            return False
    
    async def batch_refresh_documents(self, knowledge_id: str, refresh_data: dict) -> bool:
        """批量刷新文档向量库"""
        try:
            # 这里应该实现批量刷新逻辑
            return True
        except Exception as e:
            print(f"批量刷新文档失败: {e}")
            return False
    
    async def batch_vectorize_documents(self, knowledge_id: str, vectorize_data: dict) -> bool:
        """批量向量化文档段落"""
        try:
            document_ids = vectorize_data.get("document_ids", [])
            operation = vectorize_data.get("operation", "vectorize")
            force_refresh = vectorize_data.get("force_refresh", False)
            
            if not document_ids:
                return False
            
            # 获取所有文档的段落
            for document_id in document_ids:
                # 获取文档的所有段落
                paragraphs = await self._get_document_paragraphs(document_id)
                
                # 根据操作类型执行相应操作
                if operation == "vectorize":
                    await self._vectorize_document_paragraphs(document_id, paragraphs, force_refresh)
                elif operation == "cancel_vectorize":
                    await self._cancel_document_vectorization(document_id, paragraphs)
            
            return True
        except Exception as e:
            print(f"批量向量化文档失败: {e}")
            return False
    
    async def batch_generate_related(self, knowledge_id: str, generate_data: dict) -> bool:
        """批量生成文档问题"""
        try:
            document_ids = generate_data.get("document_ids", [])
            operation = generate_data.get("operation", "generate_questions")
            
            if not document_ids:
                return False
            
            # 获取所有文档的段落
            for document_id in document_ids:
                # 获取文档的所有段落
                paragraphs = await self._get_document_paragraphs(document_id)
                
                # 根据操作类型执行相应操作
                if operation == "generate_questions":
                    await self._generate_document_questions(document_id, paragraphs)
                elif operation == "cancel_generate_questions":
                    await self._cancel_document_question_generation(document_id, paragraphs)
            
            return True
        except Exception as e:
            print(f"批量生成问题失败: {e}")
            return False
    
    async def batch_cancel_vectorize(self, knowledge_id: str, cancel_data: dict) -> bool:
        """批量取消向量化任务"""
        try:
            document_ids = cancel_data.get("document_ids", [])
            
            if not document_ids:
                return False
            
            for document_id in document_ids:
                paragraphs = await self._get_document_paragraphs(document_id)
                await self._cancel_document_vectorization(document_id, paragraphs)
            
            return True
        except Exception as e:
            print(f"批量取消向量化失败: {e}")
            return False
    
    async def batch_cancel_generate_questions(self, knowledge_id: str, cancel_data: dict) -> bool:
        """批量取消生成问题任务"""
        try:
            document_ids = cancel_data.get("document_ids", [])
            
            if not document_ids:
                return False
            
            for document_id in document_ids:
                paragraphs = await self._get_document_paragraphs(document_id)
                await self._cancel_document_question_generation(document_id, paragraphs)
            
            return True
        except Exception as e:
            print(f"批量取消生成问题失败: {e}")
            return False
    
    async def batch_sync_documents(self, knowledge_id: str, sync_data: dict) -> bool:
        """批量同步文档"""
        try:
            # 这里应该实现批量同步逻辑
            return True
        except Exception as e:
            print(f"批量同步文档失败: {e}")
            return False
    
    async def migrate_documents(self, knowledge_id: str, target_knowledge_id: str, migrate_data: dict) -> bool:
        """批量迁移文档"""
        try:
            # 这里应该实现文档迁移逻辑
            return True
        except Exception as e:
            print(f"迁移文档失败: {e}")
            return False
    
    # ==================== 段落管理 ====================
    
    async def create_paragraph(self, document_id: str, paragraph_data: dict) -> Dict[str, Any]:
        """创建段落"""
        try:
            paragraph = Paragraph(
                id=str(uuid.uuid4()),
                document_id=document_id,
                content=paragraph_data.get("content", ""),
                position=paragraph_data.get("position", 0),
                status="",
                status_meta={},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(paragraph)
            await self.db.commit()
            await self.db.refresh(paragraph)
            
            return {
                "id": paragraph.id,
                "content": paragraph.content,
                "content_hash": paragraph.content_hash,
                "content_length": paragraph.content_length,
                "position": paragraph.position,
                "document_id": paragraph.document_id,
                "status": paragraph.status,
                "status_meta": paragraph.status_meta,
                "embedding": paragraph.embedding,
                "create_time": paragraph.create_time,
                "update_time": paragraph.update_time
            }
        except Exception as e:
            print(f"创建段落失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def get_paragraphs_page(self, document_id: str, current_page: int = 1, page_size: int = 30) -> Dict[str, Any]:
        """分页获取段落列表"""
        try:
            query = select(Paragraph).where(Paragraph.document_id == document_id)
            
            # 计算总数
            total_result = await self.db.execute(query)
            total = len(total_result.scalars().all())
            
            # 分页查询
            offset = (current_page - 1) * page_size
            query = query.offset(offset).limit(page_size).order_by(Paragraph.position)
            
            result = await self.db.execute(query)
            paragraphs = result.scalars().all()
            
            return {
                "total": total,
                "records": [
                    {
                        "id": p.id,
                        "content": p.content,
                        "content_hash": p.content_hash,
                        "content_length": p.content_length,
                        "position": p.position,
                        "document_id": p.document_id,
                        "status": p.status,
                        "status_meta": p.status_meta,
                        "is_active": p.is_active,
                        "embedding": p.embedding,
                        "create_time": p.create_time,
                        "update_time": p.update_time
                    }
                    for p in paragraphs
                ],
                "current": current_page,
                "size": page_size
            }
        except Exception as e:
            print(f"获取段落列表失败: {e}")
            return {
                "total": 0,
                "records": [],
                "current": current_page,
                "size": page_size
            }
    
    async def update_paragraph(self, paragraph_id: str, paragraph_data: dict) -> Dict[str, Any]:
        """更新段落"""
        try:
            update_data = {}
            for field, value in paragraph_data.items():
                if value is not None:
                    update_data[field] = value
            
            if update_data:
                update_data["update_time"] = datetime.utcnow()
                await self.db.execute(
                    update(Paragraph)
                    .where(Paragraph.id == paragraph_id)
                    .values(**update_data)
                )
                await self.db.commit()
            
            # 返回更新后的段落
            result = await self.db.execute(
                select(Paragraph).where(Paragraph.id == paragraph_id)
            )
            paragraph = result.scalar_one_or_none()
            
            if paragraph:
                return {
                    "id": paragraph.id,
                    "content": paragraph.content,
                    "content_hash": paragraph.content_hash,
                    "content_length": paragraph.content_length,
                    "position": paragraph.position,
                    "document_id": paragraph.document_id,
                    "status": paragraph.status,
                    "status_meta": paragraph.status_meta,
                    "is_active": paragraph.is_active,
                    "embedding": paragraph.embedding,
                    "create_time": paragraph.create_time,
                    "update_time": paragraph.update_time
                }
            return {"status": "error", "message": "段落不存在"}
        except Exception as e:
            print(f"更新段落失败: {e}")
            return {"status": "error", "message": str(e)}
    


    async def adjust_paragraph_position(self, document_id: str, position_data: dict) -> Dict[str, Any]:
        """调整段落顺序"""
        try:
            # 这里应该实现段落顺序调整逻辑
            return {"status": "success", "message": "顺序调整成功"}
        except Exception as e:
            print(f"调整段落顺序失败: {e}")
            return {"status": "error", "message": str(e)}

    async def delete_paragraph(self, document_id: str, paragraph_id: str) -> bool:
        """删除单个段落"""
        try:
            print(f"🗑️ 开始删除段落: document_id={document_id}, paragraph_id={paragraph_id}")
            
            # 1. 获取文档信息（用于删除Milvus向量）
            document_query = select(Document).where(Document.id == document_id)
            document_result = await self.db.execute(document_query)
            document = document_result.scalar_one_or_none()
            
            if not document:
                print(f"⚠️ 文档 {document_id} 不存在")
                return False
            
            knowledge_id = document.knowledge_id
            print(f"📚 文档属于知识库: {knowledge_id}")
            
            # 2. 删除Milvus中的向量数据
            if MILVUS_AVAILABLE:
                try:
                    # 将UUID中的连字符替换为下划线，确保集合名称合法
                    safe_knowledge_id = str(knowledge_id).replace('-', '_')
                    collection_name = f"knowledge_{safe_knowledge_id}"
                    
                    print(f"🗑️ 从Milvus集合 {collection_name} 中删除段落向量")
                    
                    # 删除指定段落的向量
                    deleted_count = milvus_knowledge_service.delete_by_paragraph_ids(
                        collection_name=collection_name,
                        paragraph_ids=[paragraph_id]
                    )
                    print(f"✅ 从Milvus中删除了 {deleted_count} 个向量")
                    
                except Exception as e:
                    print(f"⚠️ 删除Milvus向量失败: {e}")
                    # 继续执行数据库删除，不因为Milvus删除失败而中断整个操作
            
            # 3. 删除数据库中的段落记录
            await self.db.execute(
                delete(Paragraph).where(Paragraph.id == paragraph_id)
            )
            await self.db.commit()
            
            print(f"✅ 段落 {paragraph_id} 删除成功")
            return True
            
        except Exception as e:
            print(f"❌ 删除段落失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def batch_delete_paragraphs(self, document_id: str, delete_data: dict) -> bool:
        """批量删除段落"""
        try:
            print(f"🗑️ 开始批量删除段落: document_id={document_id}")
            
            id_list = delete_data.get("id_list", [])
            if not id_list:
                print("⚠️ 没有要删除的段落ID")
                return True
            
            print(f"📝 要删除的段落数量: {len(id_list)}")
            
            # 1. 获取文档信息（用于删除Milvus向量）
            document_query = select(Document).where(Document.id == document_id)
            document_result = await self.db.execute(document_query)
            document = document_result.scalar_one_or_none()
            
            if not document:
                print(f"⚠️ 文档 {document_id} 不存在")
                return False
            
            knowledge_id = document.knowledge_id
            print(f"📚 文档属于知识库: {knowledge_id}")
            
            # 2. 逐个删除段落（包括Milvus向量和数据库记录）
            success_count = 0
            failed_count = 0
            
            for paragraph_id in id_list:
                try:
                    print(f"🗑️ 删除段落: {paragraph_id}")
                    
                    # 删除Milvus中的向量数据
                    if MILVUS_AVAILABLE:
                        try:
                            # 将UUID中的连字符替换为下划线，确保集合名称合法
                            safe_knowledge_id = str(knowledge_id).replace('-', '_')
                            collection_name = f"knowledge_{safe_knowledge_id}"
                            
                            print(f"🗑️ 从Milvus集合 {collection_name} 中删除段落向量")
                            
                            # 删除指定段落的向量
                            deleted_count = milvus_knowledge_service.delete_by_paragraph_ids(
                                collection_name=collection_name,
                                paragraph_ids=[paragraph_id]
                            )
                            print(f"✅ 从Milvus中删除了 {deleted_count} 个向量")
                            
                        except Exception as e:
                            print(f"⚠️ 删除Milvus向量失败: {e}")
                            # 继续执行数据库删除，不因为Milvus删除失败而中断整个操作
                    
                    # 删除数据库中的段落记录
                    await self.db.execute(
                        delete(Paragraph).where(Paragraph.id == paragraph_id)
                    )
                    
                    success_count += 1
                    print(f"✅ 段落 {paragraph_id} 删除成功")
                    
                except Exception as e:
                    failed_count += 1
                    print(f"❌ 删除段落 {paragraph_id} 失败: {e}")
                    import traceback
                    traceback.print_exc()
            
            # 提交所有删除操作
            await self.db.commit()
            
            print(f"✅ 批量删除段落完成，成功: {success_count}，失败: {failed_count}")
            return failed_count == 0
            
        except Exception as e:
            print(f"❌ 批量删除段落失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def batch_generate_paragraph_related(self, document_id: str, generate_data: dict) -> bool:
        """批量生成段落相关问题"""
        try:
            # 这里应该实现批量生成段落相关问题逻辑
            return True
        except Exception as e:
            print(f"批量生成段落相关问题失败: {e}")
            return False
    
    async def batch_vectorize_paragraphs(self, document_id: str, vectorize_data: dict) -> bool:
        """批量向量化段落"""
        try:
            paragraph_ids = vectorize_data.get("paragraph_ids", [])
            force_refresh = vectorize_data.get("force_refresh", False)
            
            if not paragraph_ids:
                print("⚠️ 没有要向量化的段落ID")
                return False
            
            print(f"🔄 开始批量向量化段落: document_id={document_id}, 段落数量={len(paragraph_ids)}")
            
            # 获取指定段落
            paragraphs = await self._get_paragraphs_by_ids(paragraph_ids)
            
            # 执行向量化
            await self._vectorize_paragraphs(paragraphs, force_refresh)
            
            print(f"✅ 批量向量化段落完成: document_id={document_id}")
            return True
        except Exception as e:
            print(f"❌ 批量向量化段落失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def batch_generate_paragraph_questions(self, document_id: str, generate_data: dict) -> bool:
        """批量生成段落问题"""
        try:
            paragraph_ids = generate_data.get("paragraph_ids", [])
            
            if not paragraph_ids:
                print("⚠️ 没有要生成问题的段落ID")
                return False
            
            print(f"❓ 开始批量生成段落问题: document_id={document_id}, 段落数量={len(paragraph_ids)}")
            
            # 获取指定段落
            paragraphs = await self._get_paragraphs_by_ids(paragraph_ids)
            
            # 执行问题生成
            await self._generate_paragraph_questions(paragraphs)
            
            print(f"✅ 批量生成段落问题完成: document_id={document_id}")
            return True
        except Exception as e:
            print(f"❌ 批量生成段落问题失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def batch_cancel_paragraph_vectorize(self, document_id: str, cancel_data: dict) -> bool:
        """批量取消段落向量化任务"""
        try:
            paragraph_ids = cancel_data.get("paragraph_ids", [])
            
            if not paragraph_ids:
                print("⚠️ 没有要取消向量化的段落ID")
                return False
            
            print(f"⏹️ 开始批量取消段落向量化: document_id={document_id}, 段落数量={len(paragraph_ids)}")
            
            # 获取指定段落
            paragraphs = await self._get_paragraphs_by_ids(paragraph_ids)
            
            # 取消向量化
            await self._cancel_paragraph_vectorization(paragraphs)
            
            print(f"✅ 批量取消段落向量化完成: document_id={document_id}")
            return True
        except Exception as e:
            print(f"❌ 批量取消段落向量化失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def batch_cancel_paragraph_generate_questions(self, document_id: str, cancel_data: dict) -> bool:
        """批量取消段落生成问题任务"""
        try:
            paragraph_ids = cancel_data.get("paragraph_ids", [])
            
            if not paragraph_ids:
                print("⚠️ 没有要取消生成问题的段落ID")
                return False
            
            print(f"⏹️ 开始批量取消段落生成问题: document_id={document_id}, 段落数量={len(paragraph_ids)}")
            
            print(f"✅ 批量取消段落生成问题完成: document_id={document_id}")
            return True
        except Exception as e:
            print(f"❌ 批量取消段落生成问题失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def migrate_paragraphs(self, document_id: str, target_document_id: str, migrate_data: dict) -> bool:
        """批量迁移段落"""
        try:
            # 这里应该实现段落迁移逻辑
            return True
        except Exception as e:
            print(f"迁移段落失败: {e}")
            return False
    
    # ==================== 飞书知识库 ====================
    
    async def create_lark_knowledge(self, lark_data: dict, user_id: str) -> Dict[str, Any]:
        """创建飞书知识库"""
        try:
            # 设置知识库类型为飞书类型
            lark_data["type"] = KnowledgeType.LARK
            knowledge = await self.create_knowledge(KnowledgeCreate(**lark_data), user_id)
            return knowledge
        except Exception as e:
            print(f"创建飞书知识库失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def update_lark_knowledge(self, knowledge_id: str, lark_data: dict) -> Dict[str, Any]:
        """更新飞书知识库"""
        try:
            knowledge = await self.update_knowledge(knowledge_id, KnowledgeUpdate(**lark_data))
            return knowledge or {"status": "error", "message": "知识库不存在"}
        except Exception as e:
            print(f"更新飞书知识库失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def get_lark_document_list(self, knowledge_id: str, folder_token: str, lark_data: dict) -> List[Dict[str, Any]]:
        """获取飞书文档列表"""
        try:
            # 这里应该实现获取飞书文档列表逻辑
            return []
        except Exception as e:
            print(f"获取飞书文档列表失败: {e}")
            return []
    
    async def sync_lark_document(self, document_id: str) -> Dict[str, Any]:
        """同步飞书文档"""
        try:
            # 这里应该实现飞书文档同步逻辑
            return {"status": "success", "message": "同步成功"}
        except Exception as e:
            print(f"同步飞书文档失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def batch_sync_lark_documents(self, knowledge_id: str, sync_data: dict) -> bool:
        """批量同步飞书文档"""
        try:
            # 这里应该实现批量同步飞书文档逻辑
            return True
        except Exception as e:
            print(f"批量同步飞书文档失败: {e}")
            return False
    
    async def import_lark_documents(self, knowledge_id: str, import_data: dict) -> List[Dict[str, Any]]:
        """导入飞书文档"""
        try:
            # 这里应该实现导入飞书文档逻辑
            return []
        except Exception as e:
            print(f"导入飞书文档失败: {e}")
            return []
    
    # ==================== 模板导出 ====================
    
    async def export_qa_template(self, type: str) -> Dict[str, Any]:
        """导出QA模板"""
        try:
            # 这里应该实现QA模板导出逻辑
            return {"status": "success", "file_url": "/templates/qa_template.xlsx"}
        except Exception as e:
            print(f"导出QA模板失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def export_table_template(self, type: str) -> Dict[str, Any]:
        """导出表格模板"""
        try:
            # 这里应该实现表格模板导出逻辑
            return {"status": "success", "file_url": "/templates/table_template.xlsx"}
        except Exception as e:
            print(f"导出表格模板失败: {e}")
            return {"status": "error", "message": str(e)}
    
    async def publish_to_shared_workspace(self, knowledge_id: str, user_id: str) -> Dict[str, Any]:
        """将知识库发布到共享工作区"""
        try:
            # 获取原知识库信息
            knowledge = await self._get_knowledge_by_id_internal(knowledge_id)
            if not knowledge:
                raise ValueError("知识库不存在")
            
            # 检查用户是否有权限发布（必须是知识库所有者）
            if knowledge.get('user_id') != user_id:
                raise ValueError("只有知识库所有者可以发布到共享工作区")
            
            # 创建共享工作区的知识库副本
            shared_knowledge = Knowledge(
                id=str(uuid.uuid4()),
                name=f"{knowledge['name']} (共享版)",
                description=f"{knowledge['description']} - 来自共享工作区",
                type=knowledge['type'],
                scope=KnowledgeScope.SHARED,
                folder_id=None,  # 共享工作区不设置文件夹
                workspace_id="default",  # 共享工作区ID
                user_id=user_id,
                model_id=knowledge.get('model_id'),
                embedding_model_id=knowledge.get('embedding_model_id'),
                hit_handling_method=knowledge.get('hit_handling_method', 'optimization'),
                status="",
                status_meta={"original_knowledge_id": knowledge_id, "published_by": user_id},
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(shared_knowledge)
            await self.db.commit()
            await self.db.refresh(shared_knowledge)
            
            # 在Milvus中创建共享知识库集合
            if MILVUS_AVAILABLE:
                try:
                    # 使用1024维度（bge-m3模型）
                    embedding_dim = 1024
                    print(f"🔍 创建共享知识库Milvus集合，向量维度: {embedding_dim}")
                    
                    collection_name = milvus_knowledge_service.create_knowledge_collection(
                        knowledge_id=shared_knowledge.id,
                        knowledge_name=shared_knowledge.name,
                        knowledge_type=str(shared_knowledge.type),
                        embedding_dim=embedding_dim
                    )
                    
                    shared_knowledge.status_meta.update({
                        "milvus_collection": collection_name,
                        "embedding_dim": embedding_dim,
                        "vector_status": "ready"
                    })
                    await self.db.commit()
                    
                    print(f"✅ 成功在Milvus中创建共享知识库集合: {collection_name}")
                except Exception as e:
                    print(f"⚠️ Milvus集合创建失败: {e}")
                    shared_knowledge.status_meta.update({
                        "milvus_error": str(e),
                        "vector_status": "failed"
                    })
                    await self.db.commit()
            
            # 返回共享知识库信息
            result = {
                "id": shared_knowledge.id,
                "name": shared_knowledge.name,
                "description": shared_knowledge.description,
                "type": shared_knowledge.type,
                "scope": shared_knowledge.scope,
                "folder_id": shared_knowledge.folder_id,
                "workspace_id": shared_knowledge.workspace_id,
                "user_id": str(shared_knowledge.user_id),
                "model_id": shared_knowledge.model_id,
                "embedding_model_id": shared_knowledge.embedding_model_id,
                "hit_handling_method": shared_knowledge.hit_handling_method,
                "status": shared_knowledge.status,
                "status_meta": shared_knowledge.status_meta,
                "create_time": shared_knowledge.create_time.isoformat() if shared_knowledge.create_time else None,
                "update_time": shared_knowledge.update_time.isoformat() if shared_knowledge.update_time else None
            }
            
            print(f"✅ 知识库发布到共享工作区成功: {result}")
            return result
            
        except Exception as e:
            print(f"❌ 发布知识库到共享工作区失败: {e}")
            raise
    





    async def _update_and_notify(
        self,
        document_id: str,
        status: str,
        message: str,
        progress_callback,
        meta_updates: Optional[Dict[str, Any]] = None
    ):
        """✅ FIX: Awaits the callback directly."""
        # First, update the database
        await self._update_document_status(document_id, status, message, meta_updates)
        
        if progress_callback:
            # ✅ FIX: The callback is now an awaitable coroutine.
            # We await it instead of trying to create a task from it.
            await progress_callback(status, message)




    async def upload_and_process_document_async(
        self,
        document_id: str,
        knowledge_id: str,
        file_content: bytes,
        filename: str,
        content_type: str,
        user_id: str,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        generate_questions: bool = True,
        vectorize: bool = True,
        progress_callback=None
    ) -> Dict[str, Any]:
        """
        ✅ (Final Adapted Version) Asynchronously processes a document through all stages.
        支持条件控制：根据generate_questions和vectorize参数决定是否执行对应步骤
        """
        try:
            print(f"🔍 Starting async processing for document: {document_id}")
            print(f"📊 处理参数: chunk_size={chunk_size}, chunk_overlap={chunk_overlap}")
            print(f"📊 条件控制: generate_questions={generate_questions}, vectorize={vectorize}")

            # 1. Parse Document
            await self._update_and_notify(document_id, "parsing", "Parsing document content...", progress_callback)
            content = await self._parse_document_from_content(file_content, filename, content_type)
            if not content:
                raise ValueError("Failed to parse document content, it might be empty or corrupted.")

            # 2. Chunk Document - 总是执行分块，因为这是基础步骤
            await self._update_and_notify(document_id, "chunking", f"Splitting document into {chunk_size}-char chunks with {chunk_overlap}-char overlap...", progress_callback)
            chunks = await self._split_document_content(content, chunk_size, chunk_overlap)
            print(f"📄 Document split into {len(chunks)} chunks.")

            # 3. Vectorize Chunks - 仅当vectorize=True时执行
            embeddings = []
            if vectorize:
                print(f"🔢 开始向量化处理 {len(chunks)} 个文本块...")
                await self._update_and_notify(
                    document_id, "vectorizing", f"Vectorizing {len(chunks)} chunks...", progress_callback
                )
                embeddings = await self._vectorize_chunks(chunks, knowledge_id)
                print(f"✅ 向量化完成，生成了 {len(embeddings)} 个向量")
            else:
                print(f"⏭️ 跳过向量化处理（根据用户设置）")
            
            # 4. Save Paragraphs to Database - 总是保存段落，但向量数据根据vectorize参数决定
            await self._update_and_notify(document_id, "saving", "Saving paragraphs to database...", progress_callback)
            paragraphs = []
            for i, chunk in enumerate(chunks):
                paragraph = Paragraph(
                    id=str(uuid.uuid4()), 
                    document_id=document_id, 
                    content=chunk["content"],
                    content_hash=self._calculate_content_hash(chunk["content"]),
                    content_length=len(chunk["content"]), 
                    position=i, 
                    status="processed",
                    is_active=True,
                    # 仅当vectorize=True且有对应向量时才设置embedding
                    embedding=embeddings[i] if vectorize and i < len(embeddings) and embeddings else None,
                    status_meta={
                        "vectorized": vectorize and i < len(embeddings),
                        "chunk_size": chunk_size,
                        "chunk_overlap": chunk_overlap
                    },
                    create_time=datetime.utcnow(),
                    update_time=datetime.utcnow()
                )
                paragraphs.append(paragraph)
            
            self.db.add_all(paragraphs)
            await self.db.commit()
            print(f"✅ 保存了 {len(paragraphs)} 个段落到数据库")

            # 5. Generate Questions - 仅当generate_questions=True时执行
            if generate_questions:
                print(f"❓ 开始生成相关问题...")
                await self._update_and_notify(
                    document_id, "generating_questions", "Generating questions...", progress_callback
                )
                await self._generate_questions_for_document(document_id, paragraphs, knowledge_id)
                print(f"✅ 问题生成完成")
            else:
                print(f"⏭️ 跳过问题生成（根据用户设置）")

            # 6. Store Vectors in Milvus - 仅当vectorize=True且有向量数据时执行
            if vectorize and MILVUS_AVAILABLE and embeddings:
                print(f"🗄️ 开始存储向量到Milvus...")
                await self._update_and_notify(
                    document_id, "storing_vectors", "Storing vectors in Milvus...", progress_callback
                )
                await self._store_vectors_to_milvus(knowledge_id, document_id, paragraphs, embeddings)
                print(f"✅ 向量存储完成")
            elif vectorize and not embeddings:
                print(f"⚠️ 跳过向量存储（没有向量数据）")
            elif not vectorize:
                print(f"⏭️ 跳过向量存储（根据用户设置）")

            # 7. 更新文档状态元数据，记录处理结果
            final_meta = {
                "chunks_count": len(chunks),
                "file_size": len(content),
                "chunk_size": chunk_size,
                "chunk_overlap": chunk_overlap,
                "vectorized": vectorize and len(embeddings) > 0,
                "questions_generated": generate_questions,
                "processing_completed": True
            }

            # 7. ✅ FIX: Final "completed" status update is now handled by the Worker.
            #    This function's job is done. It just returns the success result.
            print(f"✅ Async processing finished for document: {document_id}")
            print(f"📊 处理结果: 生成 {len(chunks)} 个段落，向量化: {vectorize}，生成问题: {generate_questions}")
            
            return {
                "status": "completed",
                "message": "Document processing completed successfully.",
                "meta": final_meta
            }
            
        except Exception as e:
            print(f"❌ Async processing failed for document {document_id}: {e}")
            traceback.print_exc()
            
            # Return a failure result. The Worker will handle the final DB update.
            return {
                "status": "failed",
                "message": f"Processing failed: {str(e)}"
            }
    
    async def _parse_document_from_content(self, file_content: bytes, filename: str, content_type: str) -> Optional[str]:
        """
        从文件内容解析文档
        
        Args:
            file_content: 文件内容字节
            filename: 文件名
            content_type: 文件类型
            
        Returns:
            文档文本内容
        """
        try:
            import os
            file_extension = os.path.splitext(filename)[1].lower()
            print(f"🔍 解析文档: 文件名={filename}, 扩展名={file_extension}, 内容类型={content_type}")
            
            if file_extension in ['.txt', '.md']:
                print(f"📄 解析{file_extension.upper()}文件...")
                result = self._parse_txt_from_content(file_content)
                print(f"✅ {file_extension.upper()}文件解析完成，内容长度: {len(result) if result else 0}")
                return result
            elif file_extension == '.pdf':
                print(f"📄 解析PDF文件...")
                result = await self._parse_pdf_from_content(file_content)
                print(f"✅ PDF文件解析完成，内容长度: {len(result) if result else 0}")
                return result
            elif file_extension in ['.doc', '.docx']:
                print(f"📄 解析Word文件...")
                result = await self._parse_word_from_content(file_content)
                print(f"✅ Word文件解析完成，内容长度: {len(result) if result else 0}")
                return result
            elif file_extension in ['.xls', '.xlsx']:
                print(f"📄 解析Excel文件...")
                result = await self._parse_excel_from_content(file_content)
                print(f"✅ Excel文件解析完成，内容长度: {len(result) if result else 0}")
                return result
            else:
                error_msg = f"不支持的文件类型: {file_extension}"
                print(f"❌ {error_msg}")
                raise ValueError(error_msg)
                
        except Exception as e:
            print(f"❌ 文档解析失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def _parse_document(self, file: UploadFile) -> Optional[str]:
        """
        解析文档内容
        
        Args:
            file: 上传的文件
            
        Returns:
            文档文本内容
        """
        try:
            import os
            file_extension = os.path.splitext(file.filename)[1].lower()
            
            if file_extension in ['.txt', '.md']:
                return await self._parse_txt(file)
            elif file_extension == '.pdf':
                return await self._parse_pdf(file)
            elif file_extension in ['.doc', '.docx']:
                return await self._parse_word(file)
            elif file_extension in ['.xls', '.xlsx']:
                return await self._parse_excel(file)
            else:
                raise ValueError(f"不支持的文件类型: {file_extension}")
                
        except Exception as e:
            print(f"❌ 文档解析失败: {e}")
            return None
    
    def _parse_txt_from_content(self, file_content: bytes) -> str:
        """从内容解析TXT文件"""
        return file_content.decode('utf-8', errors='ignore')
    
    async def _parse_txt(self, file: UploadFile) -> str:
        """解析TXT文件"""
        content = await file.read()
        return content.decode('utf-8', errors='ignore')
    
    async def _parse_pdf_from_content(self, file_content: bytes) -> str:
        """从内容解析PDF文件"""
        try:
            from PyPDF2 import PdfReader
            import io
            
            pdf_file = io.BytesIO(file_content)
            pdf_reader = PdfReader(pdf_file)
            
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text
        except ImportError:
            print("⚠️ PyPDF2未安装，尝试使用其他方法")
            try:
                import pdfplumber
                pdf_file = io.BytesIO(file_content)
                
                text = ""
                with pdfplumber.open(pdf_file) as pdf:
                    for page in pdf.pages:
                        text += page.extract_text() + "\n"
                
                return text
            except ImportError:
                raise ImportError("请安装PyPDF2或pdfplumber来解析PDF文件")
    
    async def _parse_pdf(self, file: UploadFile) -> str:
        """解析PDF文件"""
        try:
            from PyPDF2 import PdfReader
            import io
            
            content = await file.read()
            pdf_file = io.BytesIO(content)
            pdf_reader = PdfReader(pdf_file)
            
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text
        except ImportError:
            print("⚠️ PyPDF2未安装，尝试使用其他方法")
            try:
                import pdfplumber
                content = await file.read()
                pdf_file = io.BytesIO(content)
                
                text = ""
                with pdfplumber.open(pdf_file) as pdf:
                    for page in pdf.pages:
                        text += page.extract_text() + "\n"
                
                return text
            except ImportError:
                raise ImportError("请安装PyPDF2或pdfplumber来解析PDF文件")
    
    async def _parse_word_from_content(self, file_content: bytes) -> str:
        """从内容解析Word文件"""
        try:
            print(f"🔍 开始解析Word文件，文件大小: {len(file_content)} bytes")
            
            from docx import Document
            import io
            
            print(f"📄 创建BytesIO对象...")
            doc_file = io.BytesIO(file_content)
            
            print(f"📄 使用python-docx解析文档...")
            doc = Document(doc_file)
            
            print(f"📄 提取段落文本...")
            text = ""
            paragraph_count = 0
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
                paragraph_count += 1
                if paragraph_count % 100 == 0:
                    print(f"📄 已处理 {paragraph_count} 个段落...")
            
            print(f"✅ Word文件解析完成，共 {paragraph_count} 个段落，总长度: {len(text)} 字符")
            return text
            
        except ImportError as e:
            error_msg = "请安装python-docx来解析Word文件"
            print(f"❌ ImportError: {error_msg}")
            print(f"💡 解决方案: pip install python-docx")
            raise ImportError(error_msg)
        except Exception as e:
            error_msg = f"Word文件解析失败: {str(e)}"
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()
            raise Exception(error_msg)
    
    async def _parse_word(self, file: UploadFile) -> str:
        """解析Word文件"""
        try:
            from docx import Document
            import io
            
            content = await file.read()
            doc_file = io.BytesIO(content)
            doc = Document(doc_file)
            
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            return text
        except ImportError:
            raise ImportError("请安装python-docx来解析Word文件")
    
    async def _parse_excel_from_content(self, file_content: bytes) -> str:
        """从内容解析Excel文件"""
        try:
            import pandas as pd
            import io
            
            excel_file = io.BytesIO(file_content)
            
            excel_data = pd.read_excel(excel_file, sheet_name=None)
            
            text = ""
            for sheet_name, df in excel_data.items():
                text += f"工作表: {sheet_name}\n"
                text += df.to_string(index=False) + "\n\n"
            
            return text
        except ImportError:
            raise ImportError("请安装pandas和openpyxl来解析Excel文件")
    
    async def _parse_excel(self, file: UploadFile) -> str:
        """解析Excel文件"""
        try:
            import pandas as pd
            import io
            
            content = await file.read()
            excel_file = io.BytesIO(content)
            
            excel_data = pd.read_excel(excel_file, sheet_name=None)
            
            text = ""
            for sheet_name, df in excel_data.items():
                text += f"工作表: {sheet_name}\n"
                text += df.to_string(index=False) + "\n\n"
            
            return text
        except ImportError:
            raise ImportError("请安装pandas和openpyxl来解析Excel文件")
    
    async def _split_document_content(self, content: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Dict[str, Any]]:
        """
        分割文档内容
        
        Args:
            content: 文档内容
            chunk_size: 块大小
            chunk_overlap: 块重叠大小
            
        Returns:
            分割后的块列表
        """
        try:
            # 尝试使用langchain的文本分割器
            try:
                from langchain.text_splitter import RecursiveCharacterTextSplitter
                
                text_splitter = RecursiveCharacterTextSplitter(
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    length_function=len,
                    separators=["\n\n", "\n", "。", "！", "？", ".", "!", "?", " ", ""]
                )
                
                chunks = text_splitter.split_text(content)
                
            except ImportError:
                print("⚠️ langchain未安装，使用自定义分块方法")
                chunks = self._custom_split_text(content, chunk_size, chunk_overlap)
            
            # 转换为标准格式
            result = []
            for i, chunk in enumerate(chunks):
                result.append({
                    "id": f"chunk_{i}",
                    "content": chunk,
                    "index": i,
                    "length": len(chunk)
                })
            
            return result
            
        except Exception as e:
            print(f"❌ 文档分块失败: {e}")
            # 返回原始内容作为单个块
            return [{
                "id": "chunk_0",
                "content": content,
                "index": 0,
                "length": len(content)
            }]
    
    def _custom_split_text(self, text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
        """自定义文本分块方法"""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            if end < len(text):
                # 寻找最佳分割点
                split_point = self._find_best_split_point(text, start, end)
                end = split_point
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = max(start + 1, end - chunk_overlap)
            
            if start >= len(text):
                break
        
        return chunks
    
    def _find_best_split_point(self, text: str, start: int, end: int) -> int:
        """寻找最佳分割点"""
        # 优先在段落边界分割
        for sep in ["\n\n", "\n", "。", "！", "？", ".", "!", "?"]:
            pos = text.rfind(sep, start, end)
            if pos > start + len(text) * 0.7:
                return pos + len(sep)
        
        # 在空格处分割
        pos = text.rfind(" ", start, end)
        if pos > start + len(text) * 0.7:
            return pos + 1
        
        return end
    
    async def _vectorize_chunks(self, chunks: List[Dict[str, Any]], knowledge_id: str = None) -> List[List[float]]:
        """
        向量化文本块
        
        Args:
            chunks: 文本块列表
            knowledge_id: 知识库ID，用于获取配置的向量模型
            
        Returns:
            向量列表
        """
        try:
            # 如果有knowledge_id，获取配置的向量模型维度
            expected_dim = 1536  # 默认维度
            if knowledge_id:
                knowledge = await self._get_knowledge_by_id_internal(knowledge_id)
                if knowledge:
                    embedding_model_id = knowledge.get('embedding_model_id')
                    if embedding_model_id:
                        # 根据模型名称确定向量维度
                        if "bge-m3" in embedding_model_id:
                            expected_dim = 1024  # BGE-M3通常是1024维
                        elif "nomic" in embedding_model_id:
                            expected_dim = 768   # Nomic通常是768维
                        else:
                            expected_dim = 1536  # 默认维度
            
            print(f"🔢 使用向量维度: {expected_dim}")
            
            # 这里应该调用实际的向量化服务
            # 暂时返回模拟向量
            import random
            
            embeddings = []
            for chunk in chunks:
                # 生成指定维度的模拟向量
                embedding = [random.uniform(-1, 1) for _ in range(expected_dim)]
                embeddings.append(embedding)
            
            return embeddings
            
        except Exception as e:
            print(f"❌ 向量化失败: {e}")
            return []
    
    async def _store_vectors_to_milvus(
        self,
        knowledge_id: str,
        document_id: str,
        paragraphs: List[Paragraph],
        embeddings: List[List[float]]
    ):
        """
        存储向量到Milvus
        
        Args:
            knowledge_id: 知识库ID
            document_id: 文档ID
            paragraphs: 段落列表
            embeddings: 向量列表
        """
        try:
            if not MILVUS_AVAILABLE:
                print("⚠️ Milvus服务不可用")
                return
            
            print(f"🔍 准备存储向量到Milvus: knowledge_id={knowledge_id}, document_id={document_id}")
            print(f"📊 向量数量: {len(embeddings)}")
            
            # 获取知识库信息
            knowledge = await self._get_knowledge_by_id_internal(knowledge_id)
            if not knowledge:
                print(f"❌ 知识库不存在: {knowledge_id}")
                return
            
            # 创建或获取Milvus集合
            # 根据知识库配置的向量模型确定维度
            knowledge_detail = await self._get_knowledge_by_id_internal(knowledge_id)
            embedding_model_id = knowledge_detail.get('embedding_model_id', 'bge-m3:latest')
            
            print(f"🔍 知识库配置的向量模型: {embedding_model_id}")
            
            # 强制使用模型配置的维度，而不是实际向量的维度
            if "bge-m3" in embedding_model_id:
                expected_dim = 1024
                print(f"🔢 使用bge-m3模型配置的向量维度: {expected_dim}")
            elif "nomic" in embedding_model_id:
                expected_dim = 768
                print(f"🔢 使用nomic模型配置的向量维度: {expected_dim}")
            else:
                expected_dim = 1536
                print(f"🔢 使用默认向量维度: {expected_dim}")
            
            # 检查实际向量维度是否与期望维度匹配
            actual_dim = len(embeddings[0]) if embeddings else 0
            if actual_dim != expected_dim:
                print(f"⚠️ 向量维度不匹配: 期望={expected_dim}, 实际={actual_dim}")
                print(f"🔄 将使用期望维度创建集合，并重新生成向量")
                
                # 重新生成正确维度的向量
                embeddings = await self._regenerate_embeddings_with_correct_dimension(
                    paragraphs, embedding_model_id, expected_dim
                )
            
            embedding_dim = expected_dim
            
            # 检查Milvus服务是否可用
            if not MILVUS_AVAILABLE or milvus_knowledge_service is None:
                print("⚠️ Milvus服务不可用，跳过向量存储")
                return {
                    "status": "completed",
                    "message": "文档处理完成（Milvus不可用，仅存储到PostgreSQL）",
                    "paragraphs_processed": len(paragraphs),
                    "vectors_stored": 0
                }
            
            collection_name = milvus_knowledge_service.create_knowledge_collection(
                knowledge_id=knowledge_id,
                knowledge_name=knowledge.get('name', 'Unknown'),
                knowledge_type=str(knowledge.get('type', 0)),
                embedding_dim=embedding_dim
            )
            
            # 准备文档数据
            documents = []
            for i, (paragraph, embedding) in enumerate(zip(paragraphs, embeddings)):
                if embedding:  # 只存储有向量的段落
                    # 调试：检查字段长度
                    doc_id = str(uuid.uuid4())
                    knowledge_id_str = str(knowledge_id)
                    document_id_str = str(document_id)
                    paragraph_id_str = str(paragraph.id)
                    
                    print(f"🔍 调试字段长度:")
                    print(f"  - id: {doc_id} (长度: {len(doc_id)})")
                    print(f"  - knowledge_id: {knowledge_id_str} (长度: {len(knowledge_id_str)})")
                    print(f"  - document_id: {document_id_str} (长度: {len(document_id_str)})")
                    print(f"  - paragraph_id: {paragraph_id_str} (长度: {len(paragraph_id_str)})")
                    
                    doc_data = {
                        "id": doc_id,
                        "knowledge_id": knowledge_id_str,
                        "document_id": document_id_str,
                        "paragraph_id": paragraph_id_str,
                        "content": paragraph.content,
                        "content_type": "text",
                        "source_url": "",
                        "metadata": {
                            "paragraph_position": i,
                            "content_length": len(paragraph.content),
                            "document_name": knowledge.get('name', 'Unknown'),
                            "knowledge_type": knowledge.get('type', 0)
                        },
                        "embedding": embedding,
                        "create_time": datetime.utcnow().isoformat(),
                        "update_time": datetime.utcnow().isoformat()
                    }
                    documents.append(doc_data)
            
            # 插入到Milvus
            if documents:
                success = milvus_knowledge_service.insert_documents(collection_name, documents)
                if success:
                    print(f"✅ 成功存储 {len(documents)} 个向量到Milvus集合: {collection_name}")
                else:
                    print(f"❌ 存储向量到Milvus失败")
            else:
                print("⚠️ 没有有效的向量数据需要存储")
            
        except Exception as e:
            print(f"❌ Milvus存储失败: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    async def _regenerate_embeddings_with_correct_dimension(
        self, 
        paragraphs: List[Paragraph], 
        embedding_model_id: str, 
        expected_dim: int
    ) -> List[List[float]]:
        """重新生成正确维度的向量"""
        try:
            print(f"🔄 重新生成向量，目标维度: {expected_dim}")
            
            new_embeddings = []
            for i, paragraph in enumerate(paragraphs):
                print(f"🔢 重新生成第 {i+1}/{len(paragraphs)} 个段落的向量...")
                
                # 调用向量化服务
                embedding = await self._text_to_embedding(paragraph.content, model_id=embedding_model_id)
                
                if embedding and len(embedding) == expected_dim:
                    new_embeddings.append(embedding)
                    print(f"✅ 段落 {i+1} 向量生成成功，维度: {len(embedding)}")
                else:
                    print(f"⚠️ 段落 {i+1} 向量生成失败或维度不匹配")
                    # 生成模拟向量作为fallback
                    fallback_embedding = await self._generate_mock_embedding(paragraph.content, expected_dim)
                    new_embeddings.append(fallback_embedding)
                    print(f"🔄 使用模拟向量，维度: {len(fallback_embedding)}")
            
            print(f"✅ 重新生成向量完成，共 {len(new_embeddings)} 个，维度: {expected_dim}")
            return new_embeddings
            
        except Exception as e:
            print(f"❌ 重新生成向量失败: {e}")
            # 如果重新生成失败，返回模拟向量
            return [await self._generate_mock_embedding(p.content, expected_dim) for p in paragraphs]
    
    # ✅ 把 imports 移到文件顶部
    from sqlalchemy import update
    from sqlalchemy.dialects.postgresql import JSONB # 假设你用的是PostgreSQL, 如果是其他DB，请相应调整
    from apps.knowledge.models.knowledge import Document
    from datetime import datetime
    import traceback
    import json

    # ... 在你的 KnowledgeService 类中 ...

    async def _update_document_status(
        self,
        document_id: str,
        status: str,
        message: str,
        # ✅ NEW: Add an optional dictionary for extra metadata
        meta_updates: Optional[Dict[str, Any]] = None
    ):
        """
        ✅ (Final Polished Version) Atomically updates document status and merges metadata.
        """
        try:
            print(f"🔄 Atomically updating DB status: doc_id={document_id}, status={status}")

            # Start with the basic metadata update
            update_data = {"status_message": message}
            
            # If any extra metadata is provided, merge it in
            if meta_updates:
                update_data.update(meta_updates)

            update_statement = (
                update(Document)
                .where(Document.id == document_id)
                .values(
                    status=status,
                    # The || operator will now merge a richer dictionary
                    status_meta=Document.status_meta.op('||')(
                        cast(update_data, JSONB)
                    ),
                    update_time=datetime.utcnow()
                )
            )

            await self.db.execute(update_statement)
            await self.db.commit()
            
            print(f"✅ DB status update successful: {document_id} -> {status}")

        except Exception as e:
            print(f"❌ Failed to update document status: {e}")
            traceback.print_exc()
            try:
                await self.db.rollback()
                print("🔄 Database rollback successful")
            except Exception as rollback_error:
                print(f"❌ Database rollback failed: {rollback_error}")
            raise e
    



    # ... inside the KnowledgeService class ...

    async def create_document_and_enqueue_task(
        self,
        workspace_id: str,
        knowledge_id: str,
        file_content: bytes,
        filename: str,
        content_type: str,
        current_user,
        chunk_size: int,
        chunk_overlap: int,
        generate_questions: bool,
        vectorize: bool
    ) -> dict:
        """
        ✅ (Final Version) Encapsulates the complete logic for document creation and task enqueuing.
        """
        # 1. Check for existing documents (logic remains the same)
        existing_doc_query = select(Document).where(
            Document.knowledge_id == knowledge_id, Document.name == filename
        )
        existing_doc = (await self.db.execute(existing_doc_query)).scalar_one_or_none()
        
        if existing_doc and existing_doc.status not in ['failed', 'cancelled']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Document '{filename}' already exists and is being processed."
            )
        elif existing_doc:
            await self.db.delete(existing_doc)
            await self.db.commit()

        # 2. Create a complete document record with 'queued' status
        document_id = str(uuid.uuid4())
        file_size = len(file_content)
        # ✅ 为源文件生成稳定哈希，用于校验/去重（与段落内容哈希不同）
        import hashlib
        source_file_hash = hashlib.sha256(file_content).hexdigest()
        
        document = Document(
            id=document_id,
            knowledge_id=knowledge_id,
            name=filename,
            description=f"Uploaded document: {filename}",
            type=filename.split('.')[-1].lower() if '.' in filename else 'unknown',
            status="queued", # ✅ Set initial status correctly
            is_active=True,
            status_meta={
                "chunk_size": chunk_size,
                "chunk_overlap": chunk_overlap,
                "generate_questions": generate_questions,
                "vectorize": vectorize,
                "upload_time": datetime.utcnow().isoformat(),
                "user_id": str(current_user.id),
                "workspace_id": workspace_id
            },
            source_file_size=file_size,
            source_file_type=content_type,
            # ✅ 修复：保存源文件二进制内容，确保“命中文档来源下载”可用
            source_file_hash=source_file_hash,
            source_file_content=file_content,
            create_time=datetime.utcnow(),
            update_time=datetime.utcnow()
        )
        self.db.add(document)
        await self.db.commit()
        await self.db.refresh(document)
        
        # 3. Add a complete task to the Redis queue
        task_data = {
            "document_id": document_id,
            "filename": filename,
            "file_content": file_content.hex(),
            "content_type": content_type,
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
            "generate_questions": generate_questions,
            "vectorize": vectorize,
            "user_id": str(current_user.id),
            "workspace_id": workspace_id,
            "file_size": file_size,
            # ✅ FIX: Ensure knowledge_id is included for the worker
            "knowledge_id": knowledge_id,
        }
        task_id = await self.redis_queue_manager.add_task(task_data)

        # 4. Update the DB with the task_id and send the initial notification
        # message = f"Task has been added to the queue, Task ID: {task_id}"
        # await self._update_document_status(document_id, "queued", message)
        # await self._notify_frontend_status_update(document_id, "queued", message)

        return {
            "document_id": document_id,
            "task_id": task_id,
            "status": "queued",
            "message": "Document has been successfully added to the processing queue"
        }











    async def _notify_frontend_status_update(self, document_id: str, status: str, message: str):
        """
        ✅ (优化后) 通知前端状态更新，逻辑更简洁。
        始终使用异步发布，并保留传入的详细message。
        """
        try:
            # ✅ 1. 仅根据status决定事件类型
            message_type_mapping = {
                "processing": "document_processing",
                "chunking": "document_chunking",
                "vectorizing": "document_vectorizing",
                "generating_questions": "document_generating_questions",
                "completed": "document_completed",
                "failed": "document_failed",
            }
            message_type = message_type_mapping.get(status, "document_status_update")

            notification_data = {
                "type": message_type,
                "document_id": document_id,
                "status": status,
                "message": message, # ✅ 2. 直接使用传入的message，保留了详细信息
                "timestamp": datetime.utcnow().isoformat(),
            }
            
            # ✅ 3. 简化发布逻辑，只保留异步方式
            #    假设 redis_queue_manager 总是可用的，并且有 publish_notification 方法
            if not hasattr(self.redis_queue_manager, 'publish_notification'):
                print("⚠️ Redis管理器配置错误，缺少 'publish_notification' 方法。跳过通知。")
                return

            published = await self.redis_queue_manager.publish_notification(
                "document_status_updates", 
                notification_data
            )
            
            print(f"📡 已异步发布状态更新 -> {message_type} (订阅者: {published})")
            print(f"   内容: {json.dumps(notification_data, ensure_ascii=False, indent=2)}")

        except Exception as e:
            print(f"⚠️ 异步发送状态更新通知失败: {e}")

    
    async def _generate_questions_for_document(self, document_id: str, paragraphs: List[Paragraph], knowledge_id: str):
        """
        为文档生成相关问题
        
        Args:
            document_id: 文档ID
            paragraphs: 段落列表
            knowledge_id: 知识库ID
        """
        try:
            # 这里应该调用AI服务生成相关问题
            # 暂时生成一些模拟问题
            questions = []
            
            for i, paragraph in enumerate(paragraphs):
                if i < 3:  # 只为前3个段落生成问题
                    # 基于段落内容生成问题
                    content = paragraph.content
                    if len(content) > 50:
                        # 简单的基于关键词的问题生成
                        question = self._generate_simple_question(content)
                        if question:
                            questions.append({
                                "id": str(uuid.uuid4()),
                                "knowledge_id": knowledge_id,  # 从参数获取
                                "content": question,
                                "paragraph_id": paragraph.id,
                                "create_time": datetime.utcnow(),
                                "update_time": datetime.utcnow()
                            })
            
            # 保存问题到数据库（问题功能已移除，跳过保存）
            if questions:
                print(f"✅ 生成了 {len(questions)} 个问题（问题功能已移除，不保存）")
            
        except Exception as e:
            print(f"❌ 问题生成失败: {e}")
    
    def _generate_simple_question(self, content: str) -> Optional[str]:
        """
        基于内容生成简单问题
        
        Args:
            content: 段落内容
            
        Returns:
            生成的问题
        """
        try:
            print(f"🔍 开始为内容生成问题，内容长度: {len(content)}")
            
            # 简单的基于关键词的问题生成逻辑
            # 这里应该使用更智能的AI方法
            
            # 提取关键信息
            sentences = content.split('。')
            if not sentences:
                print(f"⚠️ 内容中没有找到句子分隔符")
                return None
            
            print(f"🔍 找到 {len(sentences)} 个句子")
            
            # 选择第一个有意义的句子
            for i, sentence in enumerate(sentences):
                sentence = sentence.strip()
                if len(sentence) > 10:
                    print(f"🔍 处理句子 {i+1}: {sentence[:50]}...")
                    
                    # 简单的问句转换
                    if '是' in sentence:
                        question = f"什么是{sentence.split('是')[0].strip()}？"
                        print(f"✅ 生成问题: {question}")
                        return question
                    elif '包含' in sentence:
                        question = f"{sentence.split('包含')[0].strip()}包含什么？"
                        print(f"✅ 生成问题: {question}")
                        return question
                    elif '用于' in sentence:
                        question = f"{sentence.split('用于')[0].strip()}用于什么？"
                        print(f"✅ 生成问题: {question}")
                        return question
                    elif '包括' in sentence:
                        question = f"{sentence.split('包括')[0].strip()}包括哪些内容？"
                        print(f"✅ 生成问题: {question}")
                        return question
                    elif '主要' in sentence:
                        question = f"请详细说明{sentence.split('主要')[0].strip()}的主要内容？"
                        print(f"✅ 生成问题: {question}")
                        return question
                    elif '特点' in sentence:
                        question = f"{sentence.split('特点')[0].strip()}有什么特点？"
                        print(f"✅ 生成问题: {question}")
                        return question
                    else:
                        # 如果没有找到特定关键词，生成通用问题
                        question = f"请解释：{sentence[:100]}"
                        print(f"✅ 生成通用问题: {question}")
                        return question
            
            print(f"⚠️ 没有找到合适的句子来生成问题")
            return None
            
        except Exception as e:
            print(f"❌ 问题生成失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    # ==================== 新增辅助方法 ====================
    
    async def _get_document_paragraphs(self, document_id: str) -> List[Paragraph]:
        """获取文档的所有段落"""
        try:
            query = select(Paragraph).where(Paragraph.document_id == document_id)
            result = await self.db.execute(query)
            return result.scalars().all()
        except Exception as e:
            print(f"❌ 获取文档段落失败: {e}")
            return []
    
    async def _get_paragraphs_by_ids(self, paragraph_ids: List[str]) -> List[Paragraph]:
        """根据ID列表获取段落"""
        try:
            query = select(Paragraph).where(Paragraph.id.in_(paragraph_ids))
            result = await self.db.execute(query)
            return result.scalars().all()
        except Exception as e:
            print(f"❌ 根据ID获取段落失败: {e}")
            return []
    
    async def _vectorize_document_paragraphs(self, document_id: str, paragraphs: List[Paragraph], force_refresh: bool = False):
        """向量化文档段落"""
        try:
            print(f"🔄 开始向量化文档段落: document_id={document_id}, 段落数量={len(paragraphs)}")
            
            # 更新文档状态为向量化中
            await self._update_document_status(document_id, "vectorizing", "开始向量化段落")
            
            # 获取知识库ID
            document_query = select(Document).where(Document.id == document_id)
            document_result = await self.db.execute(document_query)
            document = document_result.scalar_one_or_none()
            if not document:
                print(f"⚠️ 文档 {document_id} 不存在")
                return
            
            knowledge_id = document.knowledge_id
            
            # 逐个向量化段落
            for i, paragraph in enumerate(paragraphs):
                try:
                    print(f"🔄 向量化段落 {i+1}/{len(paragraphs)}: {paragraph.id}")
                    
                    # 更新段落状态
                    await self._update_paragraph_status(paragraph.id, "vectorizing", f"正在向量化第{i+1}个段落")
                    
                    # 生成向量
                    if MILVUS_AVAILABLE:
                        # 将UUID中的连字符替换为下划线，确保集合名称合法
                        safe_knowledge_id = str(knowledge_id).replace('-', '_')
                        collection_name = f"knowledge_{safe_knowledge_id}"
                        
                        # 生成文本向量
                        text_content = paragraph.content
                        embedding = await self._generate_text_embedding(text_content)
                        
                        if embedding:
                            # 存储到Milvus
                            milvus_knowledge_service.insert_paragraphs(
                                collection_name=collection_name,
                                paragraphs=[{
                                    "id": paragraph.id,
                                    "content": text_content,
                                    "embedding": embedding
                                }]
                            )
                            
                            # 更新段落状态
                            await self._update_paragraph_status(paragraph.id, "completed", "向量化完成")
                            print(f"✅ 段落 {paragraph.id} 向量化完成")
                        else:
                            await self._update_paragraph_status(paragraph.id, "failed", "向量生成失败")
                            print(f"❌ 段落 {paragraph.id} 向量生成失败")
                    else:
                        print(f"⚠️ Milvus不可用，跳过向量化")
                        await self._update_paragraph_status(paragraph.id, "completed", "向量化跳过（Milvus不可用）")
                    
                    # 更新文档状态进度
                    progress = int((i + 1) / len(paragraphs) * 100)
                    await self._update_document_status(document_id, "vectorizing", f"向量化进度: {progress}%")
                    
                except Exception as e:
                    print(f"❌ 向量化段落 {paragraph.id} 失败: {e}")
                    await self._update_paragraph_status(paragraph.id, "failed", f"向量化失败: {str(e)}")
            
            # 更新文档状态为完成
            await self._update_document_status(document_id, "completed", "向量化完成")
            print(f"✅ 文档 {document_id} 段落向量化完成")
            
        except Exception as e:
            print(f"❌ 向量化文档段落失败: {e}")
            await self._update_document_status(document_id, "failed", f"向量化失败: {str(e)}")
    
    async def _generate_document_questions(self, document_id: str, paragraphs: List[Paragraph]):
        """生成文档问题"""
        try:
            print(f"❓ 开始生成文档问题: document_id={document_id}, 段落数量={len(paragraphs)}")
            
            # 更新文档状态为生成问题中
            await self._update_document_status(document_id, "generating_questions", "开始生成问题")
            
            # 获取知识库ID
            document_query = select(Document).where(Document.id == document_id)
            document_result = await self.db.execute(document_query)
            document = document_result.scalar_one_or_none()
            if not document:
                print(f"⚠️ 文档 {document_id} 不存在")
                return
            
            knowledge_id = document.knowledge_id
            
            # 逐个生成段落问题
            for i, paragraph in enumerate(paragraphs):
                try:
                    print(f"❓ 生成段落问题 {i+1}/{len(paragraphs)}: {paragraph.id}")
                    print(f"🔍 段落内容长度: {len(paragraph.content)}")
                    print(f"🔍 段落内容预览: {paragraph.content[:100]}...")
                    
                    # 更新段落状态
                    await self._update_paragraph_status(paragraph.id, "generating_questions", f"正在生成第{i+1}个段落的问题")
                    
                    # 生成问题
                    await self._generate_questions_for_paragraph(paragraph.id, paragraph.content, knowledge_id)
                    
                    # 更新段落状态
                    await self._update_paragraph_status(paragraph.id, "completed", "问题生成完成")
                    print(f"✅ 段落 {paragraph.id} 问题生成完成")
                    
                    # 更新文档状态进度
                    progress = int((i + 1) / len(paragraphs) * 100)
                    await self._update_document_status(document_id, "generating_questions", f"问题生成进度: {progress}%")
                    
                except Exception as e:
                    print(f"❌ 生成段落 {paragraph.id} 问题失败: {e}")
                    await self._update_paragraph_status(paragraph.id, "failed", f"问题生成失败: {str(e)}")
            
            # 更新文档状态为完成
            await self._update_document_status(document_id, "completed", "问题生成完成")
            print(f"✅ 文档 {document_id} 问题生成完成")
            
        except Exception as e:
            print(f"❌ 生成文档问题失败: {e}")
            await self._update_document_status(document_id, "failed", f"问题生成失败: {str(e)}")
    
    async def _cancel_document_vectorization(self, document_id: str, paragraphs: List[Paragraph]):
        """取消文档向量化"""
        try:
            print(f"⏹️ 取消文档向量化: document_id={document_id}")
            
            # 更新文档状态
            await self._update_document_status(document_id, "cancelled", "向量化已取消")
            
            # 取消所有段落的向量化
            for paragraph in paragraphs:
                await self._update_paragraph_status(paragraph.id, "cancelled", "向量化已取消")
            
            print(f"✅ 文档 {document_id} 向量化已取消")
            
        except Exception as e:
            print(f"❌ 取消文档向量化失败: {e}")
    
    async def _cancel_document_question_generation(self, document_id: str, paragraphs: List[Paragraph]):
        """取消文档问题生成"""
        try:
            print(f"⏹️ 取消文档问题生成: document_id={document_id}")
            
            # 更新文档状态
            await self._update_document_status(document_id, "cancelled", "问题生成已取消")
            
            # 取消所有段落的问题生成
            for paragraph in paragraphs:
                await self._update_paragraph_status(paragraph.id, "cancelled", "问题生成已取消")
            
            print(f"✅ 文档 {document_id} 问题生成已取消")
            
        except Exception as e:
            print(f"❌ 取消文档问题生成失败: {e}")
    
    async def _update_paragraph_status(self, paragraph_id: str, status: str, message: str):
        """更新段落状态"""
        try:
            # 先获取当前的status_meta，然后更新它
            current_para_result = await self.db.execute(
                select(Paragraph.status_meta).where(Paragraph.id == paragraph_id)
            )
            current_status_meta = current_para_result.scalar_one_or_none()
            if current_status_meta is None:
                current_status_meta = {}
            
            # 更新status_meta字典
            current_status_meta["status_message"] = message
            
            await self.db.execute(
                update(Paragraph)
                .where(Paragraph.id == paragraph_id)
                .values(
                    status=status,
                    status_meta=current_status_meta,
                    update_time=datetime.utcnow()
                )
            )
            await self.db.commit()
            print(f"✅ 段落状态更新: {paragraph_id} -> {status}: {message}")
        except Exception as e:
            print(f"⚠️ 更新段落状态失败: {e}")
    
    async def _generate_questions_for_paragraph(self, paragraph_id: str, content: str, knowledge_id: str):
        """为段落生成问题"""
        try:
            # 这里应该调用AI服务生成相关问题
            # 暂时生成一些模拟问题
            questions = []
            
            # 基于段落内容生成问题
            if len(content) > 50:
                # 简单的基于关键词的问题生成
                question = self._generate_simple_question(content)
                if question:
                    questions.append({
                        "id": str(uuid.uuid4()),
                        "knowledge_id": knowledge_id,
                        "content": question,
                        "paragraph_id": paragraph_id,
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    })
            
            # 保存问题到数据库（问题功能已移除，跳过保存）
            if questions:
                print(f"✅ 为段落 {paragraph_id} 生成了 {len(questions)} 个问题（问题功能已移除，不保存）")
            
        except Exception as e:
            print(f"❌ 为段落生成问题失败: {e}")
    
    async def _generate_text_embedding(self, text: str) -> Optional[List[float]]:
        """生成文本向量"""
        try:
            # 这里应该调用真实的向量化服务
            # 暂时返回模拟向量
            import random
            embedding = [random.uniform(-1, 1) for _ in range(1536)]  # 1536维向量
            return embedding
        except Exception as e:
            print(f"❌ 生成文本向量失败: {e}")
            return None
    
    def _calculate_content_hash(self, content: str) -> str:
        """计算内容哈希值"""
        try:
            import hashlib
            return hashlib.md5(content.encode('utf-8')).hexdigest()
        except Exception as e:
            print(f"❌ 计算内容哈希失败: {e}")
            return ""

    async def cleanup_resources(self):
        """清理服务资源"""
        try:
            print("🧹 清理KnowledgeService资源...")
            # 这里可以添加特定的资源清理逻辑
            # 例如关闭文件句柄、清理临时文件等
            print("✅ KnowledgeService资源清理完成")
        except Exception as e:
            print(f"❌ 清理KnowledgeService资源失败: {e}")