"""
数据库配置和连接管理
"""
import os
import asyncio
from typing import AsyncGenerator
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from apps.common.config.settings import get_settings

settings = get_settings()

def get_database_url():
    """获取数据库URL，支持多种配置方式"""
    # 1. 首先尝试从环境变量获取
    database_url = os.getenv("DATABASE_URL")
    if database_url and database_url != "postgresql://user:password@localhost/mindword":
        print(f"🔍 从环境变量获取数据库URL: {database_url}")
        return database_url
    
    # 2. 从settings获取
    if settings.database_url and settings.database_url != "postgresql://user:password@localhost/mindword":
        print(f"🔍 从settings获取数据库URL: {settings.database_url}")
        return settings.database_url
    
    # 3. 使用默认配置
    default_url = "postgresql://postgres:postgrespwd@127.0.0.1:5433/db-default"
    print(f"🔍 使用默认数据库URL: {default_url}")
    return default_url

def test_database_connection(url: str, is_async: bool = False):
    """测试数据库连接"""
    try:
        if is_async:
            # 测试异步连接
            engine = create_async_engine(
                url.replace("postgresql://", "postgresql+asyncpg://"),
                echo=False,
                pool_pre_ping=True,
                pool_recycle=300
            )
        else:
            # 测试同步连接
            engine = create_engine(
                url,
                echo=False,
                poolclass=StaticPool
            )
        
        # 简单连接测试
        if is_async:
            async def test():
                async with engine.begin() as conn:
                    await conn.execute(text("SELECT 1"))
            
            # 检查是否已经在事件循环中
            try:
                asyncio.run(test())
            except RuntimeError:
                # 如果已经在事件循环中，创建新的事件循环
                try:
                    loop = asyncio.get_running_loop()
                    # 如果已经有运行的事件循环，使用同步测试
                    return test_database_connection(url, is_async=False)
                except RuntimeError:
                    # 没有运行的事件循环，创建新的
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        loop.run_until_complete(test())
                    finally:
                        loop.close()
        else:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        
        return True
    except Exception as e:
        print(f"❌ 数据库连接测试失败: {e}")
        return False

# 获取数据库URL
database_url = get_database_url()

# 创建异步引擎
async_engine = None
try:
    print(f"🔍 尝试连接数据库: {database_url}")
    
    # 检查是否强制使用模拟数据库
    try:
        from config.settings import settings
        use_mock_db = settings.USE_MOCK_DATABASE
    except ImportError:
        use_mock_db = os.getenv("USE_MOCK_DATABASE", "false").lower() == "true"
    if use_mock_db:
        print("🔧 环境变量设置强制使用模拟数据库")
        async_engine = None
    else:
        # 首先测试连接
        if test_database_connection(database_url, is_async=True):
            async_engine = create_async_engine(
                database_url.replace("postgresql://", "postgresql+asyncpg://"),
                echo=settings.DEBUG,
                pool_pre_ping=True,
                pool_recycle=300,
                pool_size=10,
                max_overflow=20
            )
            print("✅ 异步数据库引擎创建成功")
        else:
            print("❌ 数据库连接测试失败")
            print("🔍 请检查数据库连接配置或启动PostgreSQL服务")
            print(f"🔍 数据库URL: {database_url}")
            raise Exception("数据库连接失败")
        
except Exception as e:
    print(f"❌ 数据库引擎创建失败: {e}")
    print(f"🔍 数据库URL: {database_url}")
    print("🔧 请确保PostgreSQL服务正在运行且配置正确")
    raise e

# 创建同步引擎（用于迁移等）
sync_engine = None
try:
    print(f"🔍 尝试创建同步数据库引擎")
    
    # 检查是否强制使用模拟数据库
    use_mock_db = os.getenv("USE_MOCK_DATABASE", "false").lower() == "true"
    if use_mock_db:
        print("🔧 环境变量设置强制使用模拟数据库")
        sync_engine = None
    else:
        if test_database_connection(database_url, is_async=False):
            sync_engine = create_engine(
                database_url,
                echo=settings.DEBUG,
                poolclass=StaticPool
            )
            print("✅ 同步数据库引擎创建成功")
        else:
            print("❌ 同步数据库连接测试失败")
            print("🔍 请检查数据库连接配置或启动PostgreSQL服务")
            raise Exception("同步数据库连接失败")
        
except Exception as e:
    print(f"❌ 同步数据库引擎创建失败: {e}")
    print("🔧 请确保PostgreSQL服务正在运行且配置正确")
    raise e

# 创建异步会话工厂
if async_engine:
    AsyncSessionLocal = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
else:
    # 创建模拟会话工厂
    AsyncSessionLocal = None

# 创建同步会话工厂
if sync_engine:
    SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=sync_engine,
    )
else:
    # 创建模拟会话工厂
    SessionLocal = None

# 声明基类
Base = declarative_base()

# 元数据
metadata = MetaData()


async def init_db():
    """初始化数据库"""
    if async_engine:
        try:
            # 导入所有模型以确保表被创建
            import apps.users.models.user
            import apps.chat.models.chat
            import apps.knowledge.models.knowledge
            import apps.application.models.application
            import apps.tools.models.tool
            import apps.models_provider.models.model
            import apps.models_provider.models.provider
            import apps.application.models.long_term_memory

            async with async_engine.begin() as conn:
                # 创建所有表
                await conn.run_sync(Base.metadata.create_all)
                print("✅ 数据库表创建成功")

            # 建表事务提交后再创建默认管理员用户
            await create_default_admin_user()
                
        except Exception as e:
            print(f"❌ 数据库初始化失败: {e}")
            raise e
    else:
        print("🔧 模拟数据库模式：跳过表创建")


async def rebuild_full_database():
    """
    全部重建数据库：删除 public 下所有表后重新执行 init_db、工作空间迁移、RBAC 迁移。
    应用、知识库、工具、模型、用户等数据将全部清空，仅保留默认管理员（admin/admin）。
    """
    if not async_engine:
        raise RuntimeError("数据库连接不可用，无法执行全部重建")
    async with async_engine.begin() as conn:
        # 获取 public 下所有表名
        result = await conn.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
        )
        rows = result.fetchall()
        tables = [r[0] for r in rows]
        if not tables:
            print("ℹ️ public 下无表，跳过删除")
        else:
            for name in tables:
                # 保留引号，避免 reserved word（如 user）报错
                await conn.execute(text(f'DROP TABLE IF EXISTS "{name}" CASCADE'))
                print(f"🗑️ 已删除表: {name}")
    # 重新初始化：建表 + 默认管理员
    await init_db()
    # 工作空间、RBAC 表由迁移脚本创建（非 Base.metadata）
    from apps.workspace.migrations.create_workspace_tables import create_workspace_tables
    from apps.system_manage.migrations.create_rbac_and_resource_share_tables import create_rbac_and_resource_share_tables
    await create_workspace_tables()
    await create_rbac_and_resource_share_tables()
    print("✅ 数据库全部重建完成")


async def create_default_admin_user():
    """创建默认管理员用户"""
    try:
        from apps.users.services.user_service import UserService
        from apps.users.models.user import UserCreate
        
        async for db in get_async_db():
            user_service = UserService(db)
            
            # 检查是否已存在管理员用户
            admin_user = await user_service.get_user_by_username("admin")
            if admin_user:
                print("✅ 默认管理员用户已存在")
                return
            
            # 创建默认管理员用户
            admin_data = UserCreate(
                email="admin@mindword.com",
                username="admin",
                password="admin",
                nick_name="系统管理员",
                phone="",
                role=["ADMIN", "USER"],
                language="zh"
            )
            
            await user_service.create_user(admin_data)
            print("✅ 默认管理员用户创建成功")
            print("👤 用户名: admin")
            print("🔑 密码: admin")
            
    except Exception as e:
        print(f"❌ 创建默认管理员用户失败: {e}")
        # 不抛出异常，因为这不是致命错误


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """获取异步数据库会话"""
    if AsyncSessionLocal is None:
        raise Exception("数据库连接不可用，请检查PostgreSQL服务是否正在运行")
    else:
        async with AsyncSessionLocal() as session:
            try:
                yield session
            except Exception as e:
                await session.rollback()
                raise e
            finally:
                await session.close()


def get_sync_db():
    """获取同步数据库会话"""
    if SessionLocal is None:
        raise Exception("数据库连接不可用，请检查PostgreSQL服务是否正在运行")
    else:
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close() 