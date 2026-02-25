# apps/knowledge/services/global_redis.py
"""
Redis连接管理器（全局共享）
- 所有组件（API、Worker、SSE）共享同一个Redis实例
"""
import os
import redis
from .mixed_redis_manager import MixedRedisManager, mixed_redis_manager

# 获取Redis连接配置
def get_redis_config():
    """获取标准化的Redis连接配置"""
    return {
        'url': os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        'decode_responses': False,  # 确保二进制数据一致性
        'max_connections': 20,      # 设置固定的连接池大小
        'retry_on_timeout': True,
        'socket_keepalive': True,
        'socket_keepalive_options': {},
    }

# 使用全局共享的混合Redis管理器
def get_worker_mixed_redis_manager() -> MixedRedisManager:
    """获取共享的混合Redis管理器（所有组件共用）"""
    print(f"🔗 使用全局共享Redis管理器，实例ID: {id(mixed_redis_manager)}")
    return mixed_redis_manager

# SSE专用：同步Redis连接
def create_sse_redis_listener():
    """为SSE创建同步Redis监听连接（使用共享管理器）"""
    return mixed_redis_manager.get_sync_redis()

async def ensure_worker_redis_connection():
    """确保Worker异步Redis连接（使用共享管理器）"""
    await mixed_redis_manager.connect_async()
    print(f"✅ Worker使用共享Redis连接，实例ID: {id(mixed_redis_manager)}")
    return mixed_redis_manager

# 向后兼容的SSE Redis管理器
class LegacyRedisQueueManager:
    """向后兼容的Redis管理器，委托给全局共享管理器"""
    def __init__(self):
        self.redis = create_sse_redis_listener()
        print(f"🔗 LegacyRedisQueueManager使用共享Redis，实例ID: {id(mixed_redis_manager)}")
    
    def get_mixed_manager(self):
        """获取共享的混合Redis管理器"""
        return mixed_redis_manager
    
    async def add_task(self, task_data):
        """添加任务到队列（使用共享管理器）"""
        await mixed_redis_manager.connect_async()
        return await mixed_redis_manager.add_task(task_data)
    
    async def update_task_status(self, task_id, status, message=""):
        """更新任务状态（使用共享管理器）"""
        await mixed_redis_manager.connect_async()
        return await mixed_redis_manager.update_task_status(task_id, status, message)
    
    async def get_queue_status(self):
        """获取队列状态（使用共享管理器）"""
        await mixed_redis_manager.connect_async()
        return await mixed_redis_manager.get_queue_status()

# 全局实例
redis_queue_manager = LegacyRedisQueueManager()

async def ensure_redis_connection():
    """确保Redis连接（SSE使用共享管理器）"""
    if not hasattr(redis_queue_manager, 'redis') or not redis_queue_manager.redis:
        redis_queue_manager.redis = create_sse_redis_listener()
        print(f"✅ SSE使用共享Redis连接，实例ID: {id(mixed_redis_manager)}")
    return redis_queue_manager.redis