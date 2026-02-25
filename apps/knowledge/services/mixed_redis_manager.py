# apps/knowledge/services/mixed_redis_manager.py
"""
混合Redis管理器：支持异步发布和同步订阅
用于解决FastAPI SSE需要同步生成器但Redis操作需要异步的问题
"""
import redis.asyncio as async_redis
import redis as sync_redis
import json
import asyncio
import threading
import queue
from typing import Dict, Any, Optional
from datetime import datetime


class MixedRedisManager:
    """混合Redis管理器：异步发布 + 同步订阅"""
    
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        
        # 异步Redis（用于发布）
        self.async_redis: Optional[async_redis.Redis] = None
        
        # 同步Redis（用于SSE订阅）
        self.sync_redis: Optional[sync_redis.Redis] = None
        
        # 队列管理
        self.queue_name = "document_processing_queue"
        self.processing_key = "document_processing"
    def get_sync_redis(self):
        """获取同步Redis实例（用于SSE）"""
        self.connect_sync()
        return self.sync_redis
    
    # ✅ 新增下面这个方法
    async def get_async_redis(self) -> async_redis.Redis:
        """获取异步Redis实例并确保其已连接"""
        await self.connect_async()
        return self.async_redis     
    async def connect_async(self):
        """连接异步Redis（用于发布）"""
        if not self.async_redis:
            self.async_redis = async_redis.from_url(
                self.redis_url,
                decode_responses=False,
                max_connections=20,
                retry_on_timeout=True,
                socket_keepalive=True,
                socket_keepalive_options={},
                health_check_interval=30,  # 添加健康检查
                socket_connect_timeout=5,   # 连接超时
                socket_timeout=5,            # 响应超时
            )
            await self.async_redis.ping()
            print(f"✅ 异步Redis连接成功: {self.redis_url}")
    
    def connect_sync(self):
        """连接同步Redis（用于订阅）"""
        if not self.sync_redis:
            self.sync_redis = sync_redis.from_url(
                self.redis_url,
                decode_responses=False,
                max_connections=20,
                retry_on_timeout=True,
                socket_keepalive=True,
                socket_keepalive_options={},
                health_check_interval=30,  # 添加健康检查
                socket_connect_timeout=5,   # 连接超时
                socket_timeout=5,            # 响应超时
            )
            self.sync_redis.ping()
            print(f"✅ 同步Redis连接成功: {self.redis_url}")
    
    async def get_connection_stats(self):
        """获取连接统计信息"""
        try:
            stats = {
                "async_redis_connected": self.async_redis is not None,
                "sync_redis_connected": self.sync_redis is not None,
            }
            
            # 如果连接存在，尝试获取更多统计信息
            if self.async_redis:
                try:
                    # 获取连接池信息（如果可用）
                    if hasattr(self.async_redis, 'connection_pool'):
                        stats["async_pool_size"] = getattr(self.async_redis.connection_pool, 'max_connections', 'unknown')
                except:
                    pass
                    
            if self.sync_redis:
                try:
                    # 获取连接池信息（如果可用）
                    if hasattr(self.sync_redis, 'connection_pool'):
                        stats["sync_pool_size"] = getattr(self.sync_redis.connection_pool, 'max_connections', 'unknown')
                except:
                    pass
            
            return stats
        except Exception as e:
            print(f"⚠️ 获取连接统计信息失败: {e}")
            return {"error": str(e)}
    
    async def close_connections(self):
        """关闭所有Redis连接"""
        try:
            if self.async_redis:
                await self.async_redis.close()
                self.async_redis = None
                print("✅ 异步Redis连接已关闭")
                
            if self.sync_redis:
                self.sync_redis.close()
                self.sync_redis = None
                print("✅ 同步Redis连接已关闭")
        except Exception as e:
            print(f"❌ 关闭Redis连接失败: {e}")
    
    # async def publish_notification(self, channel: str, data: Dict[str, Any]):
    #     """异步发布通知消息"""
    #     await self.connect_async()
        
    #     published = await self.async_redis.publish(
    #         channel, 
    #         json.dumps(data, ensure_ascii=False)
    #     )
        
    #     print(f"📡 异步发布通知: {channel} -> {data.get('type', 'unknown')} (订阅者: {published})")
    #     return published
    async def publish_notification(self, channel: str, data: Dict[str, Any], target_user_id: Optional[str] = None):
        """
        异步发布通知消息（支持用户专属频道）
        
        Args:
            channel: 基础频道名称，如 "document_status"
            data: 消息数据
            target_user_id: 目标用户ID，如果提供则发布到用户专属频道
        """
        await self.connect_async()
        
        # 确定最终的频道名称
        final_channel = self._get_final_channel(channel, target_user_id)
        
        # 确保消息包含目标用户信息（如果指定了用户）
        if target_user_id:
            data['target_user_id'] = target_user_id
            data['is_personal'] = True
        
        # 添加时间戳
        data['published_at'] = asyncio.get_event_loop().time()
        
        published = await self.async_redis.publish(
            final_channel, 
            json.dumps(data, ensure_ascii=False)
        )
        
        print(f"📡 发布通知: {final_channel} -> {data.get('type', 'unknown')} (订阅者: {published})")
        return published

    def _get_final_channel(self, base_channel: str, target_user_id: Optional[str] = None) -> str:
        """
        根据基础频道和目标用户生成最终的频道名称
        
        Args:
            base_channel: 基础频道名称，如 "document_status"
            target_user_id: 目标用户ID
        
        Returns:
            最终的Redis频道名称
        """
        if target_user_id:
            # 用户专属频道: document_status:user:{user_id}
            return f"{base_channel}:user:{target_user_id}"
        else:
            # 广播频道: document_status
            return base_channel
    

    def get_sync_redis(self):
        """获取同步Redis实例（用于SSE）"""
        self.connect_sync()
        return self.sync_redis
    
    # 队列操作方法（异步）
    async def add_task(self, task_data: Dict[str, Any]) -> str:
        """添加任务到队列（异步）"""
        await self.connect_async()
        
        task_id = f"task_{datetime.utcnow().timestamp()}_{id(task_data)}"
        task_data['task_id'] = task_id
        task_data['created_at'] = datetime.utcnow().isoformat()
        task_data['status'] = 'queued'
        
        await self.async_redis.lpush(self.queue_name, json.dumps(task_data))
        await self.async_redis.hset(
            self.processing_key, 
            task_id, 
            json.dumps(task_data)
        )
        
        print(f"✅ 任务已添加到队列（异步）: {task_id}")
        return task_id
    
    async def get_next_task(self) -> Optional[Dict[str, Any]]:
        """获取下一个任务（异步）"""
        await self.connect_async()
        
        task_data = await self.async_redis.brpop(self.queue_name, timeout=1)
        if task_data:
            task_json = task_data[1]
            task = json.loads(task_json)
            print(f"📄 获取到任务（异步）: {task.get('task_id')}")
            return task
        return None
    
    async def update_task_status(self, task_id: str, status: str, message: str = ""):
        """更新任务状态（异步）"""
        await self.connect_async()
        
        task_data = await self.async_redis.hget(self.processing_key, task_id)
        if task_data:
            task = json.loads(task_data)
            task['status'] = status
            task['status_message'] = message
            task['updated_at'] = datetime.utcnow().isoformat()
            
            await self.async_redis.hset(
                self.processing_key, 
                task_id, 
                json.dumps(task)
            )
            
            print(f"📊 任务状态更新（异步）: {task_id} -> {status}")
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """获取队列状态（异步）"""
        await self.connect_async()
        
        queue_length = await self.async_redis.llen(self.queue_name)
        processing_tasks = await self.async_redis.hlen(self.processing_key)
        
        return {
            "queue_length": queue_length,
            "processing_tasks": processing_tasks,
            "total_tasks": queue_length + processing_tasks
        }


# 创建全局实例（使用环境变量配置）
import os
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
mixed_redis_manager = MixedRedisManager(redis_url)
print(f"🌐 初始化全局混合Redis管理器: {redis_url}, 实例ID: {id(mixed_redis_manager)}")