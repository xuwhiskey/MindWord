# 创建一个新的 knowledge_service.py 文件
import os
import uuid
from datetime import datetime
from typing import List, Dict, Any
from pymilvus import connections, Collection, utility
from pymilvus import FieldSchema, DataType, CollectionSchema
import json

class MilvusKnowledgeService:
    """Milvus知识库服务
    
    使用说明:
    1. embedding_dim 参数必须由向量模型动态决定，不能硬编码
    2. 当向量维度不匹配时，服务会自动删除旧集合并重建
    3. 调用示例:
       service = MilvusKnowledgeService()
       collection_name = service.create_knowledge_collection(
           knowledge_id="uuid",
           knowledge_name="知识库名称", 
           knowledge_type="类型",
           embedding_dim=1024  # 从向量模型获取的实际维度
       )
    """
    
    def __init__(self, db_name: str = "RAG_db"):
        self.db_name = db_name
        self.connect()
    
    def connect(self):
        """连接到Milvus"""
        try:
            from apps.common.oneapi_config import get_default_milvus_host
            host = os.environ.get("MILVUS_HOST", get_default_milvus_host())
            port = os.environ.get("MILVUS_PORT", "19530")
            connections.connect(alias="default", host=host, port=port)
            print(f"✅ 成功连接到Milvus数据库: {self.db_name}")
        except Exception as e:
            print(f"❌ 连接Milvus失败: {e}")
            raise
    
    def validate_collection_schema(self, collection_name: str, embedding_dim: int) -> bool:
        """验证集合schema是否正确"""
        try:
            print(f"🔍 验证集合 {collection_name} 的schema，期望向量维度: {embedding_dim}")
            
            if not utility.has_collection(collection_name):
                print(f"❌ 集合 {collection_name} 不存在")
                return False
            
            collection = Collection(collection_name)
            schema = collection.schema
            
            # 检查必要的字段是否存在
            required_fields = {
                "id": DataType.VARCHAR,
                "knowledge_id": DataType.VARCHAR,
                "document_id": DataType.VARCHAR,
                "paragraph_id": DataType.VARCHAR,
                "content": DataType.VARCHAR,
                "content_type": DataType.VARCHAR,
                "source_url": DataType.VARCHAR,
                "metadata": DataType.JSON,
                "embedding": DataType.FLOAT_VECTOR,
                "create_time": DataType.VARCHAR,
                "update_time": DataType.VARCHAR
            }
            
            field_dict = {field.name: field.dtype for field in schema.fields}
            
            for field_name, expected_type in required_fields.items():
                if field_name not in field_dict:
                    print(f"⚠️ 缺少字段: {field_name}")
                    return False
                
                if field_name == "embedding":
                    # 检查向量字段的维度
                    if field_dict[field_name] != expected_type:
                        print(f"⚠️ 字段 {field_name} 类型不匹配: 期望 {expected_type}, 实际 {field_dict[field_name]}")
                        return False
                    
                    # 获取向量字段的维度
                    for field in schema.fields:
                        if field.name == "embedding":
                            current_dim = field.params.get("dim")
                            if current_dim != embedding_dim:
                                print(f"⚠️ 向量维度不匹配: 期望 {embedding_dim}, 实际 {current_dim}")
                                return False
                            else:
                                print(f"✅ 向量维度匹配: {current_dim}")
                            break
            
            print(f"✅ 集合 {collection_name} 的schema验证通过")
            return True
            
        except Exception as e:
            print(f"❌ 验证集合schema失败: {e}")
            return False
    
    def create_knowledge_collection(self, knowledge_id: str, knowledge_name: str, 
                                  knowledge_type: str, embedding_dim: int) -> str:
        """创建知识库集合"""
        try:
            print(f"🔍 创建知识库集合，向量维度: {embedding_dim}")
            
            # 将UUID中的连字符替换为下划线，确保集合名称合法
            safe_knowledge_id = knowledge_id.replace('-', '_')
            collection_name = f"knowledge_{safe_knowledge_id}"
            
            if utility.has_collection(collection_name):
                print(f"⚠️ 集合 {collection_name} 已存在")
                # 检查并修复向量维度问题
                if self.check_and_fix_collection_dimensions(collection_name, embedding_dim):
                    print(f"✅ 现有集合 {collection_name} 的向量维度正确: {embedding_dim}")
                    return collection_name
                else:
                    print(f"🔄 集合 {collection_name} 需要重建以修复维度问题")
                    # 集合已被删除，继续创建新集合
            
            fields = [
                FieldSchema(name="id", dtype=DataType.VARCHAR, max_length=36, is_primary=True),
                FieldSchema(name="knowledge_id", dtype=DataType.VARCHAR, max_length=36),
                FieldSchema(name="document_id", dtype=DataType.VARCHAR, max_length=36),
                FieldSchema(name="paragraph_id", dtype=DataType.VARCHAR, max_length=36),
                FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="content_type", dtype=DataType.VARCHAR, max_length=50),
                FieldSchema(name="source_url", dtype=DataType.VARCHAR, max_length=500),
                FieldSchema(name="metadata", dtype=DataType.JSON),
                FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=embedding_dim),
                FieldSchema(name="create_time", dtype=DataType.VARCHAR, max_length=50),
                FieldSchema(name="update_time", dtype=DataType.VARCHAR, max_length=50)
            ]
            
            schema = CollectionSchema(fields, description=f"知识库 {knowledge_name} 的向量数据")
            collection = Collection(collection_name, schema)
            
            index_params = {
                "metric_type": "COSINE",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 1024}
            }
            collection.create_index("embedding", index_params)
            
            print(f"✅ 成功创建知识库集合: {collection_name}")
            return collection_name
            
        except Exception as e:
            print(f"❌ 创建知识库集合失败: {e}")
            raise
    
    def insert_documents(self, collection_name: str, documents: List[Dict[str, Any]]) -> bool:
        """插入文档到向量库"""
        try:
            print(f"🔍 开始插入文档到集合: {collection_name}")
            
            if not utility.has_collection(collection_name):
                raise ValueError(f"集合 {collection_name} 不存在")
            
            # 调试：打印原始文档数据
            print(f"🔍 收到 {len(documents)} 个文档:")
            for i, doc in enumerate(documents[:2]):  # 只打印前2个文档避免日志过长
                print(f"  文档 {i+1}: {doc}")
            
            # 从传入的文档中获取向量维度作为期望维度
            if not documents or not documents[0].get("embedding"):
                print(f"❌ 文档中没有向量数据")
                return False
            
            expected_embedding_dim = len(documents[0]["embedding"])
            print(f"🔍 传入文档的向量维度: {expected_embedding_dim}")
            
            # 获取集合的当前向量维度
            current_embedding_dim = self.get_collection_embedding_dim(collection_name)
            if current_embedding_dim == -1:
                print(f"❌ 无法获取集合 {collection_name} 的向量维度")
                return False
            
            print(f"🔍 集合 {collection_name} 的当前向量维度: {current_embedding_dim}")
            
            # 检查维度是否匹配
            if current_embedding_dim != expected_embedding_dim:
                print(f"❌ 向量维度不匹配: 期望={expected_embedding_dim}, 实际={current_embedding_dim}")
                print(f"⚠️ 需要重建集合以匹配新的向量维度")
                return False
            
            # 验证集合schema
            if not self.validate_collection_schema(collection_name, expected_embedding_dim):
                print(f"⚠️ 集合 {collection_name} 的schema不正确，请先重建集合")
                return False
            
            collection = Collection(collection_name)
            collection.load()
            
            insert_data = []
            for i, doc in enumerate(documents):
                # 确保所有ID字段都在长度限制内，如果超长则生成新的UUID
                doc_id = doc.get("id", "")
                if not doc_id or len(str(doc_id)) > 36:
                    doc_id = str(uuid.uuid4())
                    if not doc_id:
                        print(f"⚠️ 文档ID为空，已生成新的UUID: {doc_id}")
                    else:
                        print(f"⚠️ 文档ID过长({len(str(doc.get('id', '')))}字符)，已生成新的UUID: {doc_id}")
                
                knowledge_id = doc.get("knowledge_id", "")
                if not knowledge_id or len(str(knowledge_id)) > 36:
                    knowledge_id = str(uuid.uuid4())
                    if not knowledge_id:
                        print(f"⚠️ knowledge_id为空，已生成新的UUID: {knowledge_id}")
                    else:
                        print(f"⚠️ knowledge_id过长({len(str(doc.get('knowledge_id', '')))}字符)，已生成新的UUID: {knowledge_id}")
                
                document_id = doc.get("document_id", "")
                if not document_id or len(str(document_id)) > 36:
                    document_id = str(uuid.uuid4())
                    if not document_id:
                        print(f"⚠️ document_id为空，已生成新的UUID: {document_id}")
                    else:
                        print(f"⚠️ document_id过长({len(str(doc.get('document_id', '')))}字符)，已生成新的UUID: {document_id}")
                
                paragraph_id = doc.get("paragraph_id", "")
                if not paragraph_id or len(str(paragraph_id)) > 36:
                    paragraph_id = str(uuid.uuid4())
                    if not paragraph_id:
                        print(f"⚠️ paragraph_id为空，已生成新的UUID: {paragraph_id}")
                    else:
                        print(f"⚠️ paragraph_id过长({len(str(doc.get('paragraph_id', '')))}字符)，已生成新的UUID: {paragraph_id}")
                
                print(f"🔍 Milvus插入第{i+1}个文档:")
                print(f"  - id: '{doc_id}' (长度: {len(str(doc_id))})")
                print(f"  - knowledge_id: '{knowledge_id}' (长度: {len(str(knowledge_id))})")
                print(f"  - document_id: '{document_id}' (长度: {len(str(document_id))})")
                print(f"  - paragraph_id: '{paragraph_id}' (长度: {len(str(paragraph_id))})")
                
                # 使用字典格式插入，避免字段顺序问题
                insert_data.append({
                    "id": doc_id,
                    "knowledge_id": knowledge_id,
                    "document_id": document_id,
                    "paragraph_id": paragraph_id,
                    "content": doc.get("content", ""),
                    "content_type": doc.get("content_type", "text"),
                    "source_url": doc.get("source_url", ""),
                    "metadata": json.dumps(doc.get("metadata", {}), ensure_ascii=False),
                    "embedding": doc.get("embedding", []),
                    "create_time": doc.get("create_time", datetime.now().isoformat()),
                    "update_time": doc.get("update_time", datetime.now().isoformat())
                })
            
            # 最终验证：确保所有ID字段都在长度限制内
            for i, item in enumerate(insert_data):
                for field_name in ["id", "knowledge_id", "document_id", "paragraph_id"]:
                    if field_name in item and len(str(item[field_name])) > 36:
                        print(f"❌ 错误：字段 {field_name} 仍然超长: {len(str(item[field_name]))} 字符")
                        print(f"   值: {item[field_name]}")
                        raise ValueError(f"字段 {field_name} 长度超出限制: {len(str(item[field_name]))} > 36")
            
            print(f"✅ 数据验证通过，准备插入 {len(insert_data)} 个文档")
            collection.insert(insert_data)
            collection.load()
            collection.flush()
            
            print(f"✅ 成功插入 {len(documents)} 个文档到集合 {collection_name}")
            return True
            
        except Exception as e:
            print(f"❌ 插入文档失败: {e}")
            raise
    
    def search_similar(self, collection_name: str, query_embedding: List[float], 
                       top_k: int = 5, score_threshold: float = 0.7) -> List[Dict[str, Any]]:
        """搜索相似文档"""
        try:
            if not utility.has_collection(collection_name):
                print(f"❌ 集合 {collection_name} 不存在")
                return []
            
            # 检查向量维度是否匹配
            current_dim = self.get_collection_embedding_dim(collection_name)
            query_dim = len(query_embedding)
            
            print(f"🔍 搜索向量维度检查:")
            print(f"  - 集合向量维度: {current_dim}")
            print(f"  - 查询向量维度: {query_dim}")
            
            if current_dim != query_dim:
                print(f"❌ 向量维度不匹配: 集合={current_dim}, 查询={query_dim}")
                print(f"⚠️ 需要重建集合以匹配新的向量维度")
                return []
            
            print(f"✅ 向量维度匹配，开始搜索")
            
            collection = Collection(collection_name)
            collection.load()
            
            # 降低相似度阈值以提高召回率
            adjusted_threshold = min(score_threshold, 0.3)
            print(f"🔍 使用调整后的相似度阈值: {adjusted_threshold}")
            
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": 10}
            }
            
            print(f"🔍 开始Milvus搜索，参数: top_k={top_k}, threshold={adjusted_threshold}")
            
            results = collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                output_fields=["id", "knowledge_id", "document_id", "paragraph_id", 
                             "content", "content_type", "source_url", "metadata", 
                             "create_time", "update_time"]
            )
            
            print(f"🔍 Milvus搜索返回原始结果数量: {len(results)}")
            
            search_results = []
            for hits in results:
                print(f"🔍 处理搜索结果组，包含 {len(hits)} 个命中")
                for hit in hits:
                    print(f"  📊 命中分数: {hit.score:.6f}, 阈值: {adjusted_threshold}")
                    if hit.score >= adjusted_threshold:
                        search_results.append({
                            "id": hit.entity.get("id"),
                            "knowledge_id": hit.entity.get("knowledge_id"),
                            "document_id": hit.entity.get("document_id"),
                            "paragraph_id": hit.entity.get("paragraph_id"),
                            "content": hit.entity.get("content"),
                            "content_type": hit.entity.get("content_type"),
                            "source_url": hit.entity.get("source_url"),
                            "metadata": json.loads(hit.entity.get("metadata", "{}")),
                            "score": hit.score,
                            "create_time": hit.entity.get("create_time"),
                            "update_time": hit.entity.get("update_time")
                        })
                        print(f"  ✅ 添加命中结果: {hit.entity.get('paragraph_id')}")
                    else:
                        print(f"  ❌ 分数不足，跳过: {hit.entity.get('paragraph_id')}")
            
            print(f"✅ Milvus搜索完成，最终返回 {len(search_results)} 个结果")
            return search_results
            
        except Exception as e:
            print(f"❌ 搜索相似文档失败: {e}")
            return []
    
    def delete_knowledge_collection(self, collection_name: str) -> bool:
        """删除知识库集合"""
        try:
            if utility.has_collection(collection_name):
                utility.drop_collection(collection_name)
                print(f"✅ 成功删除集合: {collection_name}")
                return True
            return False
        except Exception as e:
            print(f"❌ 删除集合失败: {e}")
            return False
    
    def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """获取集合信息"""
        try:
            if not utility.has_collection(collection_name):
                return {}
            
            collection = Collection(collection_name)
            
            # 兼容不同版本的 pymilvus 客户端
            stats = {}
            try:
                # 尝试新版本的方法
                if hasattr(collection, 'get_statistics'):
                    stats = collection.get_statistics()
                elif hasattr(collection, 'get_statistics_info'):
                    stats = collection.get_statistics_info()
                else:
                    # 如果都不存在，使用基本信息
                    stats = {
                        "row_count": collection.num_entities,
                        "collection_name": collection_name
                    }
            except Exception as stats_error:
                print(f"⚠️ 获取集合统计信息失败，使用基本信息: {stats_error}")
                stats = {
                    "row_count": collection.num_entities,
                    "collection_name": collection_name
                }
            
            return {
                "name": collection_name,
                "num_entities": collection.num_entities,
                "schema": collection.schema.to_dict(),
                "stats": stats
            }
        except Exception as e:
            print(f"❌ 获取集合信息失败: {e}")
            return {}
    
    def list_knowledge_collections(self) -> List[str]:
        """列出所有知识库集合"""
        try:
            collections = utility.list_collections()
            knowledge_collections = [col for col in collections if col.startswith("knowledge_")]
            return knowledge_collections
        except Exception as e:
            print(f"❌ 列出集合失败: {e}")
            return []
    
    def check_and_fix_collection_dimensions(self, collection_name: str, expected_dim: int) -> bool:
        """检查并修复集合的向量维度不匹配问题"""
        try:
            if not utility.has_collection(collection_name):
                print(f"⚠️ 集合 {collection_name} 不存在")
                return False
            
            collection = Collection(collection_name)
            schema = collection.schema
            
            # 检查向量字段的维度
            for field in schema.fields:
                if field.name == "embedding":
                    current_dim = field.params.get("dim")
                    if current_dim != expected_dim:
                        print(f"⚠️ 向量维度不匹配: 期望 {expected_dim}, 实际 {current_dim}")
                        print(f"🔄 删除并重建集合 {collection_name} 以修复维度问题...")
                        
                        # 删除旧集合
                        utility.drop_collection(collection_name)
                        print(f"✅ 已删除旧集合 {collection_name}")
                        
                        # 返回False，让调用方重新创建集合
                        return False
                    else:
                        print(f"✅ 集合 {collection_name} 的向量维度正确: {current_dim}")
                        return True
            
            print(f"⚠️ 集合 {collection_name} 中未找到向量字段")
            return False
            
        except Exception as e:
            print(f"❌ 检查集合维度失败: {e}")
            return False
    
    def get_collection_embedding_dim(self, collection_name: str) -> int:
        """获取集合的向量维度"""
        try:
            if not utility.has_collection(collection_name):
                return -1
            
            collection = Collection(collection_name)
            schema = collection.schema
            
            for field in schema.fields:
                if field.name == "embedding":
                    return field.params.get("dim", -1)
            
            return -1
            
        except Exception as e:
            print(f"❌ 获取集合向量维度失败: {e}")
            return -1

    def debug_collection_dimensions(self, collection_name: str):
        """调试集合的向量维度信息"""
        try:
            if not utility.has_collection(collection_name):
                print(f"❌ 集合 {collection_name} 不存在")
                return
            
            collection = Collection(collection_name)
            schema = collection.schema
            
            print(f"🔍 集合 {collection_name} 的schema信息:")
            for field in schema.fields:
                if field.name == "embedding":
                    dim = field.params.get("dim", "未知")
                    print(f"  - 向量字段 '{field.name}': 维度 = {dim}")
                else:
                    print(f"  - 字段 '{field.name}': 类型 = {field.dtype}")
            
        except Exception as e:
            print(f"❌ 调试集合维度失败: {e}")
    
    def force_rebuild_collection_for_dimension(self, collection_name: str, new_embedding_dim: int) -> bool:
        """强制重建集合以修复维度问题"""
        try:
            print(f"🔄 强制重建集合 {collection_name}，新向量维度: {new_embedding_dim}")
            
            if utility.has_collection(collection_name):
                print(f"⚠️ 删除现有集合 {collection_name}")
                utility.drop_collection(collection_name)
                print(f"✅ 集合 {collection_name} 已删除")
            
            return True
            
        except Exception as e:
            print(f"❌ 强制重建集合失败: {e}")
            return False
    
    def debug_insertion_flow(self, collection_name: str, documents: List[Dict[str, Any]]) -> None:
        """调试插入流程的各个步骤"""
        try:
            print(f"🔍 === 调试插入流程 ===")
            print(f"集合名称: {collection_name}")
            print(f"文档数量: {len(documents)}")
            
            # 检查集合是否存在
            if utility.has_collection(collection_name):
                print(f"✅ 集合存在")
                
                # 获取向量维度
                dim = self.get_collection_embedding_dim(collection_name)
                print(f"向量维度: {dim}")
                
                # 获取集合信息
                info = self.get_collection_info(collection_name)
                print(f"集合信息: {info}")
            else:
                print(f"❌ 集合不存在")
            
            print(f"🔍 === 调试完成 ===")
            
        except Exception as e:
            print(f"❌ 调试插入流程失败: {e}")
    
    def force_rebuild_collection_with_new_dimension(self, collection_name: str, new_embedding_dim: int) -> bool:
        """强制重建集合以匹配新的向量维度"""
        try:
            print(f"🔄 强制重建集合 {collection_name}，新向量维度: {new_embedding_dim}")
            
            if utility.has_collection(collection_name):
                print(f"⚠️ 删除现有集合 {collection_name}")
                utility.drop_collection(collection_name)
                print(f"✅ 集合 {collection_name} 已删除")
            
            print(f"✅ 集合 {collection_name} 已准备好重建")
            return True
            
        except Exception as e:
            print(f"❌ 强制重建集合失败: {e}")
            return False
    
    def auto_fix_dimension_mismatch(self, collection_name: str, expected_dim: int) -> bool:
        """自动修复向量维度不匹配问题"""
        try:
            print(f"🔧 自动修复集合 {collection_name} 的向量维度问题")
            
            if not utility.has_collection(collection_name):
                print(f"✅ 集合不存在，可以创建新集合")
                return True
            
            current_dim = self.get_collection_embedding_dim(collection_name)
            if current_dim == expected_dim:
                print(f"✅ 向量维度匹配: {current_dim}")
                return True
            
            print(f"⚠️ 向量维度不匹配: 当前={current_dim}, 期望={expected_dim}")
            print(f"🔄 自动删除旧集合并准备重建")
            
            # 删除旧集合
            utility.drop_collection(collection_name)
            print(f"✅ 旧集合已删除，可以重新创建")
            
            return True
            
        except Exception as e:
            print(f"❌ 自动修复维度问题失败: {e}")
            return False

    def diagnose_and_fix_dimension_issue(self, collection_name: str, expected_dim: int) -> str:
        """诊断并修复向量维度问题，返回可用的集合名称"""
        try:
            print(f"🔍 === 诊断向量维度问题 ===")
            print(f"集合名称: {collection_name}")
            print(f"期望维度: {expected_dim}")
            
            if not utility.has_collection(collection_name):
                print(f"✅ 集合不存在，可以创建新集合")
                return collection_name
            
            current_dim = self.get_collection_embedding_dim(collection_name)
            print(f"当前维度: {current_dim}")
            
            if current_dim == expected_dim:
                print(f"✅ 维度匹配，无需修复")
                return collection_name
            
            print(f"❌ 维度不匹配: 当前={current_dim}, 期望={expected_dim}")
            print(f"🔄 自动删除旧集合并重建")
            
            # 删除旧集合
            utility.drop_collection(collection_name)
            print(f"✅ 旧集合已删除")
            
            return collection_name
            
        except Exception as e:
            print(f"❌ 诊断和修复维度问题失败: {e}")
            return collection_name
    
    def delete_by_document_id(self, collection_name: str, document_id: str) -> int:
        """根据文档ID删除向量"""
        try:
            print(f"🗑️ 从集合 {collection_name} 中删除文档 {document_id} 的所有向量")
            
            if not utility.has_collection(collection_name):
                print(f"⚠️ 集合 {collection_name} 不存在")
                return 0
            
            collection = Collection(collection_name)
            
            # 先检查集合中是否有数据
            if collection.num_entities == 0:
                print(f"ℹ️ 集合 {collection_name} 中没有数据")
                return 0
            
            print(f"📊 集合 {collection_name} 中共有 {collection.num_entities} 个实体")
            
            # 先查询要删除的条目，确认有数据要删除
            query_result = collection.query(
                expr=f'document_id == "{document_id}"',
                output_fields=["id", "document_id"],
                limit=10000,
                consistency_level="Strong"
            )
            
            if not query_result:
                print(f"ℹ️ 未找到文档 {document_id} 的相关向量")
                return 0
            
            print(f"🔍 找到 {len(query_result)} 个要删除的向量")
            
            # 构建删除表达式
            expr = f'document_id == "{document_id}"'
            print(f"🔍 删除表达式: {expr}")
            
            # 执行删除
            result = collection.delete(expr)
            print(f"✅ 删除结果: {result}")
            
            # 获取删除的向量数量
            deleted_count = result.delete_count if hasattr(result, 'delete_count') else 0
            print(f"✅ 成功删除 {deleted_count} 个向量")
            
            # 刷新集合统计信息
            collection.flush()
            
            # 验证删除结果
            remaining_result = collection.query(
                expr=f'document_id == "{document_id}"',
                output_fields=["id"],
                limit=10000,
                consistency_level="Strong"
            )
            
            remaining_count = len(remaining_result)
            if remaining_count > 0:
                print(f"⚠️ 删除不完全，仍有 {remaining_count} 个向量未删除")
            else:
                print(f"✅ 删除完成，验证通过")
            
            return deleted_count
            
        except Exception as e:
            print(f"❌ 删除文档向量失败: {e}")
            import traceback
            traceback.print_exc()
            return 0
    
    def delete_by_paragraph_ids(self, collection_name: str, paragraph_ids: List[str]) -> int:
        """根据段落ID列表删除向量"""
        try:
            print(f"🗑️ 从集合 {collection_name} 中删除 {len(paragraph_ids)} 个段落向量")
            
            if not utility.has_collection(collection_name):
                print(f"⚠️ 集合 {collection_name} 不存在")
                return 0
            
            collection = Collection(collection_name)
            
            # 先检查集合中是否有数据
            if collection.num_entities == 0:
                print(f"ℹ️ 集合 {collection_name} 中没有数据")
                return 0
            
            print(f"📊 集合 {collection_name} 中共有 {collection.num_entities} 个实体")
            
            # 先查询要删除的条目，确认有数据要删除
            if len(paragraph_ids) == 1:
                query_expr = f'paragraph_id == "{paragraph_ids[0]}"'
            else:
                paragraph_ids_str = '", "'.join(paragraph_ids)
                query_expr = f'paragraph_id in ["{paragraph_ids_str}"]'
            
            query_result = collection.query(
                expr=query_expr,
                output_fields=["id", "paragraph_id"],
                limit=10000,
                consistency_level="Strong"
            )
            
            if not query_result:
                print(f"ℹ️ 未找到段落 {paragraph_ids} 的相关向量")
                return 0
            
            print(f"🔍 找到 {len(query_result)} 个要删除的向量")
            
            # 构建删除表达式
            if len(paragraph_ids) == 1:
                expr = f'paragraph_id == "{paragraph_ids[0]}"'
            else:
                # 多个段落ID，使用in操作符
                paragraph_ids_str = '", "'.join(paragraph_ids)
                expr = f'paragraph_id in ["{paragraph_ids_str}"]'
            
            print(f"🔍 删除表达式: {expr}")
            
            # 执行删除
            result = collection.delete(expr)
            print(f"✅ 删除结果: {result}")
            
            # 获取删除的向量数量
            deleted_count = result.delete_count if hasattr(result, 'delete_count') else 0
            print(f"✅ 成功删除 {deleted_count} 个向量")
            
            # 刷新集合统计信息
            collection.flush()
            
            # 验证删除结果
            remaining_result = collection.query(
                expr=query_expr,
                output_fields=["id"],
                limit=10000,
                consistency_level="Strong"
            )
            
            remaining_count = len(remaining_result)
            if remaining_count > 0:
                print(f"⚠️ 删除不完全，仍有 {remaining_count} 个向量未删除")
            else:
                print(f"✅ 删除完成，验证通过")
            
            return deleted_count
            
        except Exception as e:
            print(f"❌ 删除段落向量失败: {e}")
            import traceback
            traceback.print_exc()
            return 0

# 全局实例
milvus_knowledge_service = MilvusKnowledgeService()