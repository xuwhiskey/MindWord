# apps/knowledge/services/resource_manager.py
"""
资源管理器：负责定期清理和资源释放
- 清理过期任务
- 监控资源使用情况
- 释放未正确关闭的连接
"""
import asyncio
import time
import os
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import logging

from .mixed_redis_manager import mixed_redis_manager
from apps.common.database.database import async_engine

# 尝试导入psutil，如果不可用则使用模拟实现
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    print("⚠️ psutil不可用，将使用基础资源监控")

# 配置日志
logger = logging.getLogger(__name__)

class ResourceManager:
    """资源管理器"""
    
    def __init__(self):
        self.running = False
        self.cleanup_interval = 300  # 5分钟清理一次
        self.task_ttl = 3600  # 任务保留1小时
        self.monitoring_interval = 300  # 5分钟监控一次（降低频率，减少日志噪声）
        
    async def start(self):
        """启动资源管理器"""
        self.running = True
        logger.info("🚀 资源管理器启动")
        
        # 启动清理任务
        asyncio.create_task(self._cleanup_loop())
        
        # 启动监控任务
        asyncio.create_task(self._monitoring_loop())
        
    def stop(self):
        """停止资源管理器"""
        self.running = False
        logger.info("🛑 资源管理器停止")
        
    async def _cleanup_loop(self):
        """定期清理循环"""
        while self.running:
            try:
                await self._perform_cleanup()
                await asyncio.sleep(self.cleanup_interval)
            except Exception as e:
                logger.error(f"❌ 清理任务出错: {e}")
                await asyncio.sleep(60)  # 出错后等待1分钟再继续
                
    async def _monitoring_loop(self):
        """监控循环"""
        while self.running:
            try:
                await self._perform_monitoring()
                await asyncio.sleep(self.monitoring_interval)
            except Exception as e:
                logger.error(f"❌ 监控任务出错: {e}")
                await asyncio.sleep(60)  # 出错后等待1分钟再继续
                
    async def _perform_cleanup(self):
        """执行清理任务"""
        logger.info("🧹 开始执行清理任务")
        start_time = time.time()
        
        try:
            # 清理过期的Redis任务
            cleaned_tasks = await self._cleanup_expired_redis_tasks()
            logger.info(f"✅ 清理了 {cleaned_tasks} 个过期Redis任务")
            
            # 清理临时文件（如果有的话）
            cleaned_files = await self._cleanup_temp_files()
            logger.info(f"✅ 清理了 {cleaned_files} 个临时文件")
            
            # 清理过期的数据库记录
            cleaned_records = await self._cleanup_expired_db_records()
            logger.info(f"✅ 清理了 {cleaned_records} 条过期数据库记录")
            
        except Exception as e:
            logger.error(f"❌ 清理任务执行失败: {e}")
            
        end_time = time.time()
        logger.info(f"⏱️ 清理任务完成，耗时: {end_time - start_time:.2f}秒")
        
    async def _perform_monitoring(self):
        """执行监控任务"""
        try:
            # 获取系统资源使用情况
            if PSUTIL_AVAILABLE:
                import psutil
                process = psutil.Process(os.getpid())
                memory_info = process.memory_info()
                cpu_percent = process.cpu_percent()
                
                logger.debug(f"📊 系统监控 - 内存: {memory_info.rss / 1024 / 1024:.2f}MB, "
                           f"CPU: {cpu_percent}%")
            else:
                # 基础监控
                logger.debug("📊 系统监控 - psutil不可用，使用基础监控")

            # 获取数据库连接池状态
            db_pool_status = await self._get_db_pool_status()

            # 获取Redis状态
            redis_status = await self._get_redis_status()

            logger.debug(f"📊 连接状态 - 数据库: {db_pool_status}, Redis: {redis_status}")
                       
        except Exception as e:
            logger.error(f"❌ 监控任务执行失败: {e}")
            
    async def _cleanup_expired_redis_tasks(self) -> int:
        """清理过期的Redis任务"""
        try:
            await mixed_redis_manager.connect_async()
            redis = mixed_redis_manager.async_redis
            
            if not redis:
                return 0
                
            # 获取所有处理中的任务
            tasks = await redis.hgetall(mixed_redis_manager.processing_key)
            cleaned_count = 0
            
            current_time = datetime.utcnow()
            for task_id, task_data in tasks.items():
                try:
                    task = eval(task_data) if isinstance(task_data, str) else task_data
                    created_at = task.get('created_at')
                    
                    if created_at:
                        created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        if (current_time - created_time).total_seconds() > self.task_ttl:
                            # 清理过期任务
                            await redis.hdel(mixed_redis_manager.processing_key, task_id)
                            cleaned_count += 1
                except Exception as e:
                    logger.warning(f"⚠️ 解析任务数据失败 {task_id}: {e}")
                    # 如果解析失败，也删除该任务
                    await redis.hdel(mixed_redis_manager.processing_key, task_id)
                    cleaned_count += 1
                    
            return cleaned_count
        except Exception as e:
            logger.error(f"❌ 清理Redis任务失败: {e}")
            return 0
            
    async def _cleanup_temp_files(self) -> int:
        """清理临时文件"""
        # 这里可以根据需要实现临时文件清理逻辑
        # 目前返回0，因为代码中没有明显的临时文件创建
        return 0
        
    async def _cleanup_expired_db_records(self) -> int:
        """清理过期的数据库记录"""
        # 这里可以实现数据库中过期记录的清理逻辑
        # 例如清理失败超过一定时间的文档记录等
        return 0
        
    async def _get_db_pool_status(self) -> Dict[str, Any]:
        """获取数据库连接池状态"""
        try:
            if async_engine:
                # 注意：SQLAlchemy的连接池状态获取可能需要特定的方法
                # 这里提供一个基本的实现
                return {
                    "pool_status": "active",
                    "dialect": str(async_engine.dialect)
                }
            else:
                return {"pool_status": "inactive"}
        except Exception as e:
            logger.warning(f"⚠️ 获取数据库池状态失败: {e}")
            return {"pool_status": "unknown", "error": str(e)}
            
    async def _get_redis_status(self) -> Dict[str, Any]:
        """获取Redis状态"""
        try:
            # 使用新的连接统计方法
            stats = await mixed_redis_manager.get_connection_stats()
            return stats
        except Exception as e:
            logger.warning(f"⚠️ Redis状态检查失败: {e}")
            return {"status": "error", "error": str(e)}
            
    async def force_cleanup_resources(self):
        """强制清理所有资源"""
        logger.info("🧨 强制清理所有资源")
        
        try:
            # 清理Redis连接
            if mixed_redis_manager.async_redis:
                await mixed_redis_manager.async_redis.close()
                mixed_redis_manager.async_redis = None
                logger.info("✅ Redis异步连接已关闭")
                
            if mixed_redis_manager.sync_redis:
                mixed_redis_manager.sync_redis.close()
                mixed_redis_manager.sync_redis = None
                logger.info("✅ Redis同步连接已关闭")
                
        except Exception as e:
            logger.error(f"❌ 强制清理Redis连接失败: {e}")
            
        try:
            # 清理数据库连接池
            if async_engine:
                await async_engine.dispose()
                logger.info("✅ 数据库引擎已关闭")
        except Exception as e:
            logger.error(f"❌ 强制清理数据库连接失败: {e}")

# 创建全局资源管理器实例
resource_manager = ResourceManager()

# 在应用启动时启动资源管理器
async def initialize_resource_manager():
    """初始化资源管理器"""
    await resource_manager.start()
    
# 在应用关闭时停止资源管理器
def shutdown_resource_manager():
    """关闭资源管理器"""
    resource_manager.stop()