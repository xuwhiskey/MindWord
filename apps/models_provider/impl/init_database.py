"""
数据库初始化脚本
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

def init_database():
    """初始化数据库"""
    print("=== 数据库初始化 ===\n")
    
    try:
        from apps.common.database.database import init_db
        from apps.models_provider.models.model import Base
        from apps.common.database.database import async_engine
        import asyncio
        
        async def run_init():
            print("1. 检查数据库引擎:")
            if async_engine:
                print("   ✅ 数据库引擎存在")
                
                print("\n2. 初始化数据库表:")
                try:
                    await init_db()
                    print("   ✅ 数据库初始化完成")
                except Exception as e:
                    print(f"   ❌ 数据库初始化失败: {e}")
                    import traceback
                    traceback.print_exc()
            else:
                print("   ❌ 数据库引擎不存在，使用模拟模式")
                print("   请检查数据库连接配置")
                
                # 尝试手动创建表
                print("\n3. 尝试手动创建表:")
                try:
                    from sqlalchemy import create_engine
                    from apps.common.config.settings import get_settings
                    
                    settings = get_settings()
                    database_url = settings.database_url or "postgresql://postgres:postgrespwd@127.0.0.1:5433/db-default"
                    
                    print(f"   数据库URL: {database_url}")
                    
                    # 创建同步引擎
                    engine = create_engine(database_url)
                    
                    # 创建表
                    Base.metadata.create_all(engine)
                    print("   ✅ 表创建成功")
                    
                    # 验证表是否存在
                    with engine.connect() as conn:
                        result = conn.execute("SELECT name FROM information_schema.tables WHERE table_name = 'model'")
                        tables = result.fetchall()
                        if tables:
                            print("   ✅ 模型表验证成功")
                        else:
                            print("   ❌ 模型表验证失败")
                            
                except Exception as e:
                    print(f"   ❌ 手动创建表失败: {e}")
                    import traceback
                    traceback.print_exc()
        
        # 运行异步初始化
        asyncio.run(run_init())
        
    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        import traceback
        traceback.print_exc()

def check_database_status():
    """检查数据库状态"""
    print("\n=== 数据库状态检查 ===\n")
    
    try:
        from apps.common.database.database import async_engine, get_async_db
        from apps.models_provider.models.model import Model
        import asyncio
        
        async def run_check():
            print("1. 检查数据库连接:")
            if async_engine:
                print("   ✅ 数据库引擎存在")
                
                print("\n2. 检查模型表:")
                try:
                    async for db in get_async_db():
                        from sqlalchemy import text
                        
                        # 检查表是否存在
                        result = await db.execute(text("SELECT name FROM information_schema.tables WHERE table_name = 'model'"))
                        tables = result.fetchall()
                        
                        if tables:
                            print("   ✅ 模型表存在")
                            
                            # 检查表结构
                            result = await db.execute(text("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'model'"))
                            columns = result.fetchall()
                            print("   表结构:")
                            for col in columns:
                                print(f"     - {col[0]} ({col[1]})")
                            
                            # 检查记录数
                            result = await db.execute(text("SELECT COUNT(*) FROM model"))
                            count = result.scalar()
                            print(f"   记录数: {count}")
                            
                        else:
                            print("   ❌ 模型表不存在")
                        break
                        
                except Exception as e:
                    print(f"   ❌ 检查失败: {e}")
            else:
                print("   ❌ 数据库引擎不存在")
        
        # 运行异步检查
        asyncio.run(run_check())
        
    except Exception as e:
        print(f"❌ 状态检查失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print(f"项目根目录: {project_root}")
    print(f"当前工作目录: {os.getcwd()}")
    print()
    
    init_database()
    check_database_status() 