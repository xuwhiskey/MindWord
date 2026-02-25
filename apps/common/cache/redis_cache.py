"""
Redis缓存管理
"""
import json
from typing import Optional, Any
import redis.asyncio as aioredis
from apps.common.config.settings import get_settings

settings = get_settings()

# 全局Redis连接
redis_client: Optional[aioredis.Redis] = None


async def init_redis():
    """初始化Redis连接"""
    global redis_client
    redis_client = aioredis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True
    )
    await redis_client.ping()


async def get_redis() -> aioredis.Redis:
    """获取Redis客户端"""
    if redis_client is None:
        await init_redis()
    return redis_client


class CacheManager:
    """缓存管理器"""
    
    def __init__(self, redis_client: aioredis.Redis):
        self.redis = redis_client
    
    async def set(self, key: str, value: Any, expire: int = 3600):
        """设置缓存"""
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        await self.redis.set(key, value, ex=expire)
    
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        value = await self.redis.get(key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
    
    async def delete(self, key: str):
        """删除缓存"""
        await self.redis.delete(key)
    
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        return await self.redis.exists(key) > 0
    
    async def expire(self, key: str, seconds: int):
        """设置过期时间"""
        await self.redis.expire(key, seconds)
    
    async def ttl(self, key: str) -> int:
        """获取剩余过期时间"""
        return await self.redis.ttl(key)


async def get_cache_manager() -> CacheManager:
    """获取缓存管理器"""
    redis_client = await get_redis()
    return CacheManager(redis_client) 