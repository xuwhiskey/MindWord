# apps/knowledge/services/app_initializer.py
"""
应用初始化器：在应用启动时完成Redis连接、订阅和token验证等初始化工作
"""

import asyncio
from typing import Optional
from apps.common.auth.jwt_auth import init_jwt
from .mixed_redis_manager import mixed_redis_manager
from .global_redis import redis_queue_manager


class AppInitializer:
    """应用初始化器"""
    
    def __init__(self):
        self.is_initialized = False
        self.redis_connected = False
        self.jwt_initialized = False
        self.current_user = None
        self.global_pubsub = None  # 全局pubsub实例
        
    async def initialize(self):
        """初始化所有组件"""
        if self.is_initialized:
            return
            
        print("🚀 开始应用初始化...")
        
        # 1. 初始化JWT
        await self._init_jwt()
        
        # 2. 初始化Redis连接
        await self._init_redis()
        
        # 3. 初始化用户认证（模拟）
        await self._init_user_auth()
        
        # 4. 初始化全局pubsub
        await self._init_global_pubsub()
        
        self.is_initialized = True
        print("✅ 应用初始化完成")
        
    async def cleanup(self):
        """清理资源"""
        if self.global_pubsub:
            try:
                self.global_pubsub.unsubscribe("document_status_updates")
                self.global_pubsub.close()
                print("🧹 全局pubsub资源已清理")
            except Exception as e:
                print(f"⚠️ 全局pubsub资源清理错误: {e}")
            finally:
                self.global_pubsub = None
                
    async def _init_jwt(self):
        """初始化JWT配置"""
        try:
            init_jwt()
            self.jwt_initialized = True
            print("✅ JWT初始化完成")
        except Exception as e:
            print(f"❌ JWT初始化失败: {e}")
            
    async def _init_redis(self):
        """初始化Redis连接"""
        try:
            # 连接异步Redis（用于发布）
            await mixed_redis_manager.connect_async()
            
            # 连接同步Redis（用于订阅）
            mixed_redis_manager.connect_sync()
            
            self.redis_connected = True
            print("✅ Redis连接初始化完成")
        except Exception as e:
            print(f"❌ Redis连接初始化失败: {e}")
            
    async def _init_user_auth(self):
        """初始化用户认证（模拟默认用户）"""
        try:
            # 创建默认用户（模拟）
            from apps.common.auth.jwt_auth import User
            self.current_user = User(
                id="default_user",
                username="default_user",
                email="default@example.com",
                role="admin",
                is_active=True
            )
            print("✅ 用户认证初始化完成")
        except Exception as e:
            print(f"❌ 用户认证初始化失败: {e}")
            
    async def _init_global_pubsub(self):
        """初始化全局pubsub实例"""
        try:
            if self.redis_connected:
                # 创建全局pubsub实例并订阅频道
                redis_client = redis_queue_manager.redis
                if redis_client:
                    self.global_pubsub = redis_client.pubsub()
                    self.global_pubsub.subscribe("document_status_updates")
                    print("✅ 全局Redis pubsub初始化完成")
                else:
                    print("❌ 无法获取Redis客户端进行pubsub初始化")
            else:
                print("❌ Redis未连接，无法初始化pubsub")
        except Exception as e:
            print(f"❌ 全局pubsub初始化失败: {e}")


# 全局初始化器实例
app_initializer = AppInitializer()