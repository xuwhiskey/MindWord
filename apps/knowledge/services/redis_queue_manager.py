# apps/knowledge/services/redis_queue_manager.py
import redis.asyncio as redis
import json
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime

class RedisQueueManager:
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.redis: Optional[redis.Redis] = None
        self.queue_name = "document_processing_queue"
        self.processing_key = "document_processing"
        
    async def connect(self):
        """连接Redis（异步）"""
        if not self.redis:
            # 使用异步Redis客户端，确保全链路异步
            self.redis = redis.from_url(
                self.redis_url,
                decode_responses=False,  # 确保二进制数据一致性
                max_connections=20,     # 设置固定的连接池大小
                retry_on_timeout=True,
                socket_keepalive=True,
                socket_keepalive_options={},
            )
            print(f"✅ Redis异步连接成功: {self.redis_url}")
            print(f"🔗 Redis异步实例ID: {id(self.redis)}")
            
            # 测试异步连接
            try:
                await self.redis.ping()
                print(f"✅ Redis异步连接测试成功")
            except Exception as e:
                print(f"❌ Redis异步连接测试失败: {e}")
                raise
    
    async def add_task(self, task_data: Dict[str, Any]) -> str:
        """添加任务到队列（异步）"""
        await self.connect()
        
        task_id = f"task_{datetime.utcnow().timestamp()}_{id(task_data)}"
        task_data['task_id'] = task_id
        task_data['created_at'] = datetime.utcnow().isoformat()
        task_data['status'] = 'queued'
        
        # 异步添加到队列
        await self.redis.lpush(self.queue_name, json.dumps(task_data))
        
        # 异步记录任务状态
        await self.redis.hset(
            self.processing_key, 
            task_id, 
            json.dumps(task_data)
        )
        
        print(f"✅ 任务已添加到队列（异步）: {task_id}")
        return task_id
    
    async def get_next_task(self) -> Optional[Dict[str, Any]]:
        """获取下一个任务（异步）"""
        await self.connect()
        
        # 从队列右侧获取任务（FIFO）异步
        task_data = await self.redis.brpop(self.queue_name, timeout=1)
        if task_data:
            task_json = task_data[1]
            task = json.loads(task_json)
            print(f"📄 获取到任务（异步）: {task.get('task_id')}")
            return task
        return None
    
    async def update_task_status(self, task_id: str, status: str, message: str = ""):
        """更新任务状态（异步）"""
        await self.connect()
        
        task_data = await self.redis.hget(self.processing_key, task_id)
        if task_data:
            task = json.loads(task_data)
            task['status'] = status
            task['status_message'] = message
            task['updated_at'] = datetime.utcnow().isoformat()
            
            await self.redis.hset(
                self.processing_key, 
                task_id, 
                json.dumps(task)
            )
            
            print(f"📊 任务状态更新（异步）: {task_id} -> {status}")
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """获取队列状态（异步）"""
        await self.connect()
        
        queue_length = await self.redis.llen(self.queue_name)
        processing_tasks = await self.redis.hlen(self.processing_key)
        
        return {
            "queue_length": queue_length,
            "processing_tasks": processing_tasks,
            "total_tasks": queue_length + processing_tasks
        }
    
    async def publish_notification(self, channel: str, data: Dict[str, Any]):
        """发布通知消息（异步）"""
        await self.connect()
        
        # 异步发布消息
        published = await self.redis.publish(
            channel, 
            json.dumps(data, ensure_ascii=False)
        )
        
        print(f"📡 异步发布通知: {channel} -> {data.get('type', 'unknown')} (订阅者: {published})")
        return published
    