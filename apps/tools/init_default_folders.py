"""
初始化默认工具文件夹
"""
import asyncio
import uuid
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from apps.tools.models.tool import ToolFolder
from apps.common.database.database import get_database_url


async def init_default_folders():
    """为所有用户初始化默认工具文件夹"""
    # 创建数据库连接
    engine = create_async_engine(get_database_url())
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        try:
            # 获取所有用户（这里需要根据实际的用户表结构调整）
            # 假设用户表名为 "user"
            result = await session.execute("SELECT id FROM \"user\"")
            users = result.fetchall()
            
            print(f"找到 {len(users)} 个用户")
            
            for user_row in users:
                user_id = user_row[0]
                
                # 检查是否已有默认文件夹
                existing_folder = await session.execute(
                    "SELECT id FROM tool_folder WHERE user_id = :user_id AND name = '默认文件夹'",
                    {"user_id": user_id}
                )
                
                if not existing_folder.fetchone():
                    # 创建默认文件夹
                    default_folder = ToolFolder(
                        id=uuid.uuid4(),
                        name="默认文件夹",
                        desc="用户的默认工具文件夹",
                        user_id=user_id,
                        workspace_id="default",
                        parent_id=None,
                        create_time=datetime.utcnow(),
                        update_time=datetime.utcnow()
                    )
                    
                    session.add(default_folder)
                    print(f"为用户 {user_id} 创建默认文件夹")
                else:
                    print(f"用户 {user_id} 已有默认文件夹")
            
            # 提交更改
            await session.commit()
            print("默认文件夹初始化完成")
            
        except Exception as e:
            print(f"初始化默认文件夹失败: {e}")
            await session.rollback()
        finally:
            await session.close()
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_default_folders()) 