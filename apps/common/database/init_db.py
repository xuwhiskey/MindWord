"""
数据库初始化模块
在应用启动时自动检查和修复数据库结构
支持同步和异步两种连接方式
"""
import logging
from typing import Optional, Union
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.engine import Engine, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

from .schema_validator import DatabaseSchemaValidator
from .database import get_database_url

logger = logging.getLogger(__name__)

class DatabaseInitializer:
    """数据库初始化器"""
    
    def __init__(self):
        self.engine: Optional[Union[AsyncEngine, Engine]] = None
        self.validator: Optional[DatabaseSchemaValidator] = None
        self.is_async: bool = False
    
    async def initialize_database(self) -> bool:
        """初始化数据库"""
        try:
            logger.info("🚀 开始初始化数据库...")
            
            # 1. 获取数据库URL并检测连接类型
            database_url = get_database_url()
            logger.info(f"🔗 连接数据库: {database_url}")
            
            # 检测是否为异步连接
            if database_url.startswith("postgresql+asyncpg://"):
                self.is_async = True
                logger.info("🔧 使用异步数据库连接")
                self.engine = create_async_engine(
                    database_url,
                    echo=False,
                    pool_size=5,
                    max_overflow=10,
                    pool_timeout=30,
                    pool_recycle=3600
                )
            else:
                self.is_async = False
                logger.info("🔧 使用同步数据库连接")
                # 转换为同步连接
                sync_url = database_url.replace("postgresql://", "postgresql://")
                self.engine = create_engine(
                    sync_url,
                    echo=False,
                    pool_size=5,
                    max_overflow=10,
                    pool_timeout=30,
                    pool_recycle=3600
                )
            
            # 2. 测试数据库连接
            if not await self._test_connection():
                logger.error("❌ 数据库连接失败")
                return False
            
            # 3. 创建结构验证器
            self.validator = DatabaseSchemaValidator(self.engine)
            
            # 4. 验证并修复数据库结构
            if not await self.validator.validate_and_fix_schema():
                logger.error("❌ 数据库结构验证失败")
                return False
            
            # 5. 初始化默认数据
            if not await self._initialize_default_data():
                logger.error("❌ 默认数据初始化失败")
                return False
            
            logger.info("✅ 数据库初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"❌ 数据库初始化失败: {e}")
            return False
    
    async def _test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            if self.is_async:
                async with self.engine.begin() as conn:
                    result = await conn.execute(text("SELECT 1"))
                    logger.info("✅ 异步数据库连接测试成功")
                    return True
            else:
                with self.engine.begin() as conn:
                    result = conn.execute(text("SELECT 1"))
                    logger.info("✅ 同步数据库连接测试成功")
                    return True
        except Exception as e:
            logger.error(f"❌ 数据库连接测试失败: {e}")
            return False
    
    async def _initialize_default_data(self) -> bool:
        """初始化默认数据"""
        try:
            # 检查并创建默认工具文件夹
            if not await self._ensure_default_folders():
                return False
            
            logger.info("✅ 默认数据初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"❌ 默认数据初始化失败: {e}")
            return False
    
    async def _ensure_default_folders(self) -> bool:
        """确保默认工具文件夹存在"""
        try:
            if self.is_async:
                async with self.engine.begin() as conn:
                    return await self._ensure_default_folders_common(conn)
            else:
                with self.engine.begin() as conn:
                    return self._ensure_default_folders_common_sync(conn)
                    
        except Exception as e:
            logger.error(f"❌ 创建默认文件夹失败: {e}")
            return False
    
    async def _ensure_default_folders_common(self, conn) -> bool:
        """通用默认文件夹创建逻辑（异步）"""
        # 检查是否有用户存在
        result = await conn.execute(text("SELECT COUNT(*) FROM \"user\""))
        user_count = result.scalar()
        
        if user_count == 0:
            logger.warning("⚠️ 没有找到用户，跳过默认文件夹创建")
            return True
        
        # 为每个用户创建默认文件夹
        result = await conn.execute(text("SELECT id FROM \"user\""))
        users = result.fetchall()
        
        for user_row in users:
            user_id = user_row[0]
            
            # 检查是否已有默认文件夹
            result = await conn.execute(text("""
                SELECT COUNT(*) FROM tool_folder 
                WHERE user_id = :user_id AND name = '默认文件夹'
            """), {"user_id": str(user_id)})
            
            if result.scalar() == 0:
                # 创建默认文件夹
                await conn.execute(text("""
                    INSERT INTO tool_folder (id, name, "desc", user_id, workspace_id, parent_id, create_time, update_time)
                    VALUES (gen_random_uuid(), '默认文件夹', '用户的默认工具文件夹', :user_id, 'default', NULL, NOW(), NOW())
                """), {"user_id": str(user_id)})
                
                logger.info(f"✅ 为用户 {user_id} 创建默认文件夹")
        
        return True
    
    def _ensure_default_folders_common_sync(self, conn) -> bool:
        """通用默认文件夹创建逻辑（同步）"""
        # 检查是否有用户存在
        result = conn.execute(text("SELECT COUNT(*) FROM \"user\""))
        user_count = result.scalar()
        
        if user_count == 0:
            logger.warning("⚠️ 没有找到用户，跳过默认文件夹创建")
            return True
        
        # 为每个用户创建默认文件夹
        result = conn.execute(text("SELECT id FROM \"user\""))
        users = result.fetchall()
        
        for user_row in users:
            user_id = user_row[0]
            
            # 检查是否已有默认文件夹
            result = conn.execute(text("""
                SELECT COUNT(*) FROM tool_folder 
                WHERE user_id = :user_id AND name = '默认文件夹'
            """), {"user_id": str(user_id)})
            
            if result.scalar() == 0:
                # 创建默认文件夹
                conn.execute(text("""
                    INSERT INTO tool_folder (id, name, "desc", user_id, workspace_id, parent_id, create_time, update_time)
                    VALUES (gen_random_uuid(), '默认文件夹', '用户的默认工具文件夹', :user_id, 'default', NULL, NOW(), NOW())
                """), {"user_id": str(user_id)})
                
                logger.info(f"✅ 为用户 {user_id} 创建默认文件夹")
        
        return True
    
    async def close(self):
        """关闭数据库连接"""
        if self.engine:
            if self.is_async:
                await self.engine.dispose()
            else:
                self.engine.dispose()
            logger.info("🔌 数据库连接已关闭")

# 全局数据库初始化器实例
db_initializer = DatabaseInitializer()

async def initialize_database() -> bool:
    """初始化数据库（全局函数）"""
    return await db_initializer.initialize_database()

async def close_database():
    """关闭数据库连接（全局函数）"""
    await db_initializer.close() 