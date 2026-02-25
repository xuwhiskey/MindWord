"""
Redis队列Worker - 处理文档处理任务
"""
import os
import asyncio
import signal
import json
import traceback
from typing import Dict, Any, Optional, List
from datetime import datetime

from .services.global_redis import get_worker_mixed_redis_manager, ensure_worker_redis_connection
from .services.knowledge_service import KnowledgeService
from apps.common.database.database import AsyncSessionLocal

class DocumentProcessingWorker:
    """文档处理Worker"""
    
    def __init__(self, redis_url: str = None):
        # 使用Worker专用混合Redis管理器
        self.redis_queue_manager = get_worker_mixed_redis_manager()
        self.running = True
        self.worker_id = f"worker_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{os.getpid()}"
        self.processed_tasks = 0
        self.failed_tasks = 0
        self.start_time = datetime.utcnow()
        
        print(f"🔧 初始化Worker: {self.worker_id}")
        print(f"🔗 Worker拥有混合Redis管理器，实例ID: {id(self.redis_queue_manager)}")
        print(f"🎯 Worker将负责异步Redis消息发布")
    
    async def cleanup(self):
        """清理Worker资源"""
        try:
            print(f"🧹 清理Worker资源: {self.worker_id}")
        except Exception as e:
            print(f"❌ 清理Worker资源失败: {e}")
        
    async def start(self):
        """启动Worker"""
        print(f"🚀 启动文档处理Worker: {self.worker_id}")
        
        # 确保Worker异步Redis连接
        redis_manager = await ensure_worker_redis_connection()
        print(f"✅ Worker {self.worker_id} 已启动，异步Redis管理器: {id(redis_manager)}")
        print("⏳ 等待任务...")
        
        while self.running:
            try:
                if not self.running:
                    break
                    
                try:
                    task = await asyncio.wait_for(
                        self.redis_queue_manager.get_next_task(), 
                        timeout=1.0
                    )
                    if task:
                        await self._process_task(task)
                except asyncio.TimeoutError:
                    continue
                    
            except Exception as e:
                if not self.running:
                    break
                print(f"❌ Worker {self.worker_id} 处理任务时出错: {e}")
                traceback.print_exc()
                await asyncio.sleep(1)
        
        print(f"🛑 Worker {self.worker_id} 已停止")

    async def _handle_progress_update(self, document_id: str, stage: str, message: str, user_id: Optional[str] = None):
        """
        ✅ NEW HELPER: Centralizes DB updates and SSE notifications for each progress step.
        """
        async with AsyncSessionLocal() as db_session:
            knowledge_service = KnowledgeService(db_session, self.redis_queue_manager)
            
            # Atomically update the database status
            await knowledge_service._update_document_status(document_id, stage, message)
            
            # # Send the notification to the frontend with user_id
            await self._notify_frontend_status_update(document_id, stage, message, user_id)

    async def _finalize_task(self, task_id: str, document_id: str, final_status: str, final_message: str, user_id: Optional[str] = None):
        """
        ✅ NEW HELPER: Centralizes all final actions for a task (completed or failed).
        """
        # Update the master task status in Redis HASH
        await self.redis_queue_manager.update_task_status(task_id, final_status, final_message)
        
        # Update the final status in the database
        async with AsyncSessionLocal() as db:
            knowledge_service = KnowledgeService(db, self.redis_queue_manager)
            await knowledge_service._update_document_status(document_id, final_status, final_message)

        # Send the final notification to the frontend with user_id
        await self._notify_frontend_status_update(document_id, final_status, final_message, user_id)

    async def _process_task(self, task: Dict[str, Any]):
        """
        ✅ Processes a single task with user-specific notifications.
        """
        task_id = task['task_id']
        document_id = task['document_id']
        filename = task.get('filename', 'unknown')
        user_id = task.get('user_id')  # 获取用户ID
        
        # This will hold the final result from the service
        result = None
        
        try:
            print(f"🔄 Worker {self.worker_id} starting task: {task_id} ({filename}) for user: {user_id}")
            print(f"📋 Task parameters: chunk_size={task.get('chunk_size', 500)}, chunk_overlap={task.get('chunk_overlap', 50)}, generate_questions={task.get('generate_questions', True)}, vectorize={task.get('vectorize', True)}")

            # Create a DB session specifically for the main processing logic
            async with AsyncSessionLocal() as db:
                knowledge_service = KnowledgeService(db, self.redis_queue_manager)

                # Initial "processing" status update with user_id
                await self._handle_progress_update(
                    document_id, "processing", f"Starting to process document: {filename}", user_id
                )
                
                file_content = bytes.fromhex(task['file_content']) if task.get('file_content') else b''

                # Execute the main document processing task
                result = await knowledge_service.upload_and_process_document_async(
                    document_id=document_id,
                    knowledge_id=task['knowledge_id'],
                    file_content=file_content,
                    filename=filename,
                    content_type=task.get('content_type', 'text/plain'),
                    user_id=user_id,
                    chunk_size=task.get('chunk_size', 500),
                    chunk_overlap=task.get('chunk_overlap', 50),
                    generate_questions=task.get('generate_questions', True),
                    vectorize=task.get('vectorize', True),
                    # ✅ Pass user_id to the progress callback
                    progress_callback=lambda stage, message: asyncio.create_task(
                        self._handle_progress_update(document_id, stage, message, user_id)
                    )
                )

        except Exception as e:
            self.failed_tasks += 1
            final_status = "failed"
            final_message = f"An unexpected error occurred: {str(e)}"
            print(f"❌ Worker {self.worker_id} task CRASHED: {task_id}, Error: {e}")
            traceback.print_exc()
            
            # Finalize with the crash details and user_id
            await self._finalize_task(task_id, document_id, final_status, final_message, user_id)
            return

        # Determine the final outcome from the result
        if result and result.get('status') == 'completed':
            self.processed_tasks += 1
            final_status = "completed"
            final_message = f"Document processing completed successfully: {filename}"
            print(f"✅ Worker {self.worker_id} task finished: {task_id}")
        else:
            self.failed_tasks += 1
            final_status = "failed"
            final_message = result.get('message', 'Processing failed with an unknown error.') if result else 'Processing resulted in an unknown state.'
            print(f"❌ Worker {self.worker_id} task failed: {task_id} - {final_message}")

        # Use the single, unified finalization helper with user_id
        await self._finalize_task(task_id, document_id, final_status, final_message, user_id)

    async def _notify_frontend_status_update(self, document_id: str, status: str, message: str, user_id: Optional[str] = None):
        """通知前端状态更新（异步）- 支持用户专属频道"""
        try:
            # 根据处理阶段确定消息类型和详细描述
            message_type = "document_status_update"
            display_message = message
            
            # 根据不同的处理阶段设置消息类型和描述
            status_mapping = {
                "processing": "document_processing",
                "chunking": "document_chunking", 
                "vectorizing": "document_vectorizing",
                "generating_questions": "document_generating_questions",
                "completed": "document_completed",
                "failed": "document_failed"
            }
            
            message_type = status_mapping.get(status, "document_status_update")
            
            if status == "failed":
                display_message = message
            
            # 构建通知数据
            notification_data = {
                "type": message_type,
                "document_id": document_id,
                "status": status,
                "message": display_message,
                "timestamp": datetime.utcnow().isoformat(),
                "worker_id": self.worker_id
            }
            
            # 如果知道用户ID，添加到消息中
            if user_id:
                notification_data["target_user_id"] = user_id
            
            # 使用Redis管理器的异步发布方法
            published = await self.redis_queue_manager.publish_notification(
                "document_status",  # 基础频道名称
                notification_data,
                target_user_id=user_id  # 指定目标用户
            )
            
            log_message = f"📡 Worker {self.worker_id} 发布状态更新: {document_id} -> {status}"
            if user_id:
                log_message += f" (用户: {user_id})"
            log_message += f" 订阅者:{published}"
            
            print(log_message)
            
        except Exception as e:
            print(f"⚠️ 发送状态更新通知失败: {e}")
            traceback.print_exc()

    async def _notify_frontend_status_update_with_user(self, document_id: str, status: str, message: str, user_id: str):
        """通知特定用户前端状态更新（便捷方法）"""
        return await self._notify_frontend_status_update(document_id, status, message, user_id)

    async def _notify_broadcast_status_update(self, document_id: str, status: str, message: str):
        """广播状态更新给所有用户"""
        return await self._notify_frontend_status_update(document_id, status, message, None)

    # 便捷方法
    async def _notify_document_processing_start(self, document_id: str, user_id: Optional[str] = None):
        """通知文档处理开始"""
        await self._notify_frontend_status_update(
            document_id, "processing", "文档处理开始", user_id
        )

    async def _notify_document_chunking(self, document_id: str, user_id: Optional[str] = None):
        """通知文档分块处理"""
        await self._notify_frontend_status_update(
            document_id, "chunking", "文档分块处理中", user_id
        )

    async def _notify_document_vectorizing(self, document_id: str, user_id: Optional[str] = None):
        """通知文档向量化处理"""
        await self._notify_frontend_status_update(
            document_id, "vectorizing", "文档向量化处理中", user_id
        )

    async def _notify_document_completed(self, document_id: str, user_id: Optional[str] = None):
        """通知文档处理完成"""
        await self._notify_frontend_status_update(
            document_id, "completed", "文档处理完成", user_id
        )

    async def _notify_document_failed(self, document_id: str, error_message: str, user_id: Optional[str] = None):
        """通知文档处理失败"""
        await self._notify_frontend_status_update(
            document_id, "failed", f"处理失败: {error_message}", user_id
        )
    
    def stop(self):
        """停止Worker"""
        print(f"🛑 Worker {self.worker_id} 正在停止...")
        self.running = False
    
    async def graceful_shutdown(self):
        """优雅关闭Worker"""
        print(f"🛑 Worker {self.worker_id} 正在优雅关闭...")
        self.running = False
        await self.cleanup()
        print(f"✅ Worker {self.worker_id} 优雅关闭完成")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取Worker统计信息"""
        return {
            "worker_id": self.worker_id,
            "processed_tasks": self.processed_tasks,
            "failed_tasks": self.failed_tasks,
            "running": self.running
        }


class WorkerManager:
    """Worker管理器"""
    
    def __init__(self, redis_url: str, worker_count: int = 1):
        self.redis_url = redis_url
        self.worker_count = worker_count
        self.workers: List[DocumentProcessingWorker] = []
        self.tasks: List[asyncio.Task] = []
        
    async def start_workers(self):
        """启动所有Worker"""
        print(f"🚀 启动 {self.worker_count} 个Worker...")
        
        def signal_handler(signum, frame):
            print(f"🛑 收到信号 {signum}，正在停止所有Worker...")
            asyncio.create_task(self.stop_workers())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        for i in range(self.worker_count):
            worker = DocumentProcessingWorker(self.redis_url)
            self.workers.append(worker)
            task = asyncio.create_task(worker.start())
            self.tasks.append(task)
            await asyncio.sleep(0.1)
        
        print("✅ 所有Worker已启动")
        
        try:
            await asyncio.gather(*self.tasks, return_exceptions=True)
        except Exception as e:
            print(f"⚠️ Worker执行异常: {e}")
        finally:
            await self.stop_workers()
    
    async def stop_workers(self):
        """停止所有Worker"""
        print("🛑 正在停止所有Worker...")
        
        for worker in self.workers:
            worker.stop()
        
        for task in self.tasks:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        print("✅ 所有Worker已停止")
    
    async def graceful_shutdown_all(self):
        """优雅关闭所有Worker"""
        print("🛑 正在优雅关闭所有Worker...")
        
        for worker in self.workers:
            await worker.graceful_shutdown()
        
        for task in self.tasks:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        try:
            from .services.global_redis import get_worker_mixed_redis_manager
            redis_manager = get_worker_mixed_redis_manager()
            await redis_manager.close_connections()
            print("✅ Redis连接已关闭")
        except Exception as e:
            print(f"❌ 关闭Redis连接失败: {e}")
        
        print("✅ 所有Worker已优雅关闭")
    
    def get_worker_stats(self) -> List[Dict[str, Any]]:
        """获取所有Worker的统计信息"""
        return [worker.get_stats() for worker in self.workers]


# 启动Worker的脚本
async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="文档处理Worker启动脚本")
    parser.add_argument("--mode", choices=["single", "pool"], default="single", 
                       help="启动模式: single(单个) 或 pool(池)")
    parser.add_argument("--workers", type=int, default=1, 
                       help="Worker数量 (pool模式)")
    parser.add_argument("--redis-url", default="redis://localhost:6379/0",
                       help="Redis连接URL")
    
    args = parser.parse_args()
    
    try:
        if args.mode == "single":
            worker = DocumentProcessingWorker(args.redis_url)
            await worker.start()
        else:
            manager = WorkerManager(args.redis_url, args.workers)
            await manager.start_workers()
    except KeyboardInterrupt:
        print("\n🛑 收到中断信号，正在退出...")
    except Exception as e:
        print(f"❌ 程序执行异常: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())