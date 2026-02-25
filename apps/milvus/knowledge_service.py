"""
Milvus知识库服务导出模块
提供统一的Milvus服务接口
"""

try:
    from .milvus_knowledge_service import milvus_knowledge_service
    MILVUS_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ 无法导入Milvus服务: {e}")
    MILVUS_AVAILABLE = False
    milvus_knowledge_service = None
except Exception as e:
    print(f"⚠️ Milvus服务初始化失败: {e}")
    MILVUS_AVAILABLE = False
    milvus_knowledge_service = None

__all__ = ['milvus_knowledge_service', 'MILVUS_AVAILABLE']