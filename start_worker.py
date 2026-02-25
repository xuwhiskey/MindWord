 #!/usr/bin/env python3
"""
文档处理Worker启动脚本
"""
import os
import sys
import asyncio
import argparse
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from apps.knowledge.worker import DocumentProcessingWorker, WorkerManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('worker.log')
    ]
)

logger = logging.getLogger(__name__)

async def start_single_worker(redis_url: str, worker_id: str = None):
    """启动单个Worker"""
    try:
        worker = DocumentProcessingWorker(redis_url)
        if worker_id:
            worker.worker_id = worker_id
        
        logger.info(f"启动单个Worker: {worker.worker_id}")
        await worker.start()
        
    except Exception as e:
        logger.error(f"❌ Worker启动失败: {e}")
        raise

async def start_worker_pool(redis_url: str, worker_count: int):
    """启动Worker池"""
    try:
        manager = WorkerManager(redis_url, worker_count)
        logger.info(f"启动Worker池，数量: {worker_count}")
        await manager.start_workers()
        
    except Exception as e:
        logger.error(f"❌ Worker池启动失败: {e}")
        raise

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='文档处理Worker启动脚本')
    parser.add_argument(
        '--mode', 
        choices=['single', 'pool'], 
        default='pool',
        help='启动模式: single(单个Worker) 或 pool(Worker池)'
    )
    parser.add_argument(
        '--workers', 
        type=int, 
        default=2,
        help='Worker数量 (仅在pool模式下有效)'
    )
    parser.add_argument(
        '--redis-url', 
        default=os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
        help='Redis连接URL'
    )
    parser.add_argument(
        '--worker-id', 
        help='Worker ID (仅在single模式下有效)'
    )
    parser.add_argument(
        '--log-level', 
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='日志级别'
    )
    
    args = parser.parse_args()
    
    # 设置日志级别
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    logger.info("文档处理Worker启动脚本")
    logger.info("配置信息:")
    logger.info(f"   - 启动模式: {args.mode}")
    logger.info(f"   - Redis URL: {args.redis_url}")
    logger.info(f"   - 日志级别: {args.log_level}")
    
    if args.mode == 'single':
        logger.info(f"   - Worker ID: {args.worker_id or '自动生成'}")
    else:
        logger.info(f"   - Worker数量: {args.workers}")
    
    try:
        if args.mode == 'single':
            asyncio.run(start_single_worker(args.redis_url, args.worker_id))
        else:
            asyncio.run(start_worker_pool(args.redis_url, args.workers))
            
    except KeyboardInterrupt:
        logger.info("🛑 收到停止信号，正在退出...")
    except Exception as e:
        logger.error(f"❌ 启动失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()