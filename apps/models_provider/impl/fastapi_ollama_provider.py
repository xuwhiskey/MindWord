"""
FastAPI兼容的Ollama模型提供者实现
支持本地安装的Ollama模型
"""
import requests
import json
from typing import List, Dict, Any, Optional

from apps.models_provider.impl.fastapi_base_provider import (
    IModelProvider, ModelProvideInfo, ModelInfo, ModelTypeConst, ModelInfoManage,
    BaseModelCredential, MindWordBaseModel
)
from apps.models_provider.impl.fastapi_utils import get_icon_content
from apps.common.oneapi_config import get_default_ollama_url


class OllamaModelCredential(BaseModelCredential):
    """Ollama模型认证类"""

    def __init__(self):
        self.base_url = get_default_ollama_url()
    
    def is_valid(self, model_type: str, model_name, model: Dict[str, object], model_params, provider,
                 raise_exception=True):
        """验证认证信息"""
        try:
            # 检查Ollama服务是否可用
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                return True
            else:
                if raise_exception:
                    raise Exception(f"Ollama服务不可用: {response.status_code}")
                return False
        except Exception as e:
            if raise_exception:
                raise Exception(f"无法连接到Ollama服务: {str(e)}")
            return False

    def encryption_dict(self, model_info: Dict[str, object]):
        """加密敏感信息"""
        # Ollama本地服务，无需加密
        return model_info

    def get_model_params_setting_form(self, model_name):
        """获取模型参数设置表单"""
        # 返回Ollama模型的通用参数表单
        return [
            {
                "field": "temperature",
                "label": "温度",
                "input_type": "Slider",
                "default_value": 0.7,
                "required": False,
                "show_default_value": True,
                "attrs": {
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "show-input": True,
                    "show-input-controls": False
                },
                "props_info": {
                    "description": "控制输出的随机性，值越高越随机"
                }
            },
            {
                "field": "top_p",
                "label": "Top P",
                "input_type": "Slider",
                "default_value": 0.9,
                "required": False,
                "show_default_value": True,
                "attrs": {
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.1,
                    "show-input": True,
                    "show-input-controls": False
                },
                "props_info": {
                    "description": "控制输出的多样性"
                }
            },
            {
                "field": "max_tokens",
                "label": "最大令牌数",
                "input_type": "TextInput",
                "default_value": 2048,
                "required": False,
                "show_default_value": True,
                "attrs": {
                    "type": "number",
                    "min": 1,
                    "max": 8192,
                    "placeholder": "请输入最大令牌数"
                },
                "props_info": {
                    "description": "生成的最大令牌数"
                }
            }
        ]


class OllamaChatModel(MindWordBaseModel):
    """Ollama聊天模型"""
    
    def __init__(self, model_name: str, base_url: str = None):
        self.model_name = model_name
        self.base_url = base_url or get_default_ollama_url()
    
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """聊天接口"""
        try:
            url = f"{self.base_url}/api/chat"
            data = {
                "model": self.model_name,
                "messages": messages,
                **kwargs
            }
            response = requests.post(url, json=data, timeout=30)
            response.raise_for_status()
            result = response.json()
            return result.get("message", {}).get("content", "")
        except Exception as e:
            raise Exception(f"Ollama聊天请求失败: {str(e)}")
    
    @staticmethod
    def new_instance(model_type, model_name, model_credential: Dict[str, object], **model_kwargs):
        """创建新实例"""
        base_url = model_credential.get("base_url", get_default_ollama_url())
        return OllamaChatModel(model_name, base_url)


class OllamaEmbeddingModel(MindWordBaseModel):
    """Ollama嵌入模型"""
    
    def __init__(self, model_name: str, base_url: str = None):
        self.model_name = model_name
        self.base_url = base_url or get_default_ollama_url()
    
    def embed(self, texts: List[str], **kwargs) -> List[List[float]]:
        """嵌入接口"""
        try:
            url = f"{self.base_url}/api/embeddings"
            data = {
                "model": self.model_name,
                "prompt": texts[0] if len(texts) == 1 else texts,
                **kwargs
            }
            response = requests.post(url, json=data, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            if len(texts) == 1:
                return [result.get("embedding", [])]
            else:
                # 处理多个文本的情况
                embeddings = []
                for item in result.get("embeddings", []):
                    embeddings.append(item.get("embedding", []))
                return embeddings
        except Exception as e:
            raise Exception(f"Ollama嵌入请求失败: {str(e)}")
    
    @staticmethod
    def new_instance(model_type, model_name, model_credential: Dict[str, object], **model_kwargs):
        """创建新实例"""
        base_url = model_credential.get("base_url", get_default_ollama_url())
        return OllamaEmbeddingModel(model_name, base_url)


def get_available_ollama_models():
    """获取可用的Ollama模型列表"""
    try:
        response = requests.get(f"{get_default_ollama_url()}/api/tags", timeout=5)
        if response.status_code == 200:
            data = response.json()
            return data.get("models", [])
        else:
            print(f"获取Ollama模型列表失败: {response.status_code}")
            return []
    except Exception as e:
        print(f"无法连接到Ollama服务: {str(e)}")
        return []


# 创建认证实例
ollama_credential = OllamaModelCredential()

# 获取本地安装的模型
available_models = get_available_ollama_models()

# 定义模型信息 - 基于本地安装的模型
model_info_list = []
embedding_model_info_list = []

# 检查并添加大语言模型
llm_models = ["deepseek-r1:7b"]
for model_name in llm_models:
    if any(model["name"] == model_name for model in available_models):
        model_info_list.append(
            ModelInfo(
                model_name, 
                f'Ollama {model_name} 大语言模型', 
                ModelTypeConst.LLM,
                ollama_credential, 
                OllamaChatModel
            )
        )

# 检查并添加向量模型
embedding_models = ["bge-m3:latest", "nomic-embed-text:latest"]
for model_name in embedding_models:
    if any(model["name"] == model_name for model in available_models):
        embedding_model_info_list.append(
            ModelInfo(
                model_name, 
                f'Ollama {model_name} 向量模型', 
                ModelTypeConst.EMBEDDING,
                ollama_credential, 
                OllamaEmbeddingModel
            )
        )

# 如果没有检测到模型，添加默认配置
if not model_info_list and not embedding_model_info_list:
    print("⚠️ 未检测到本地Ollama模型，使用默认配置")
    model_info_list = [
        ModelInfo(
            "deepseek-r1:7b", 
            "DeepSeek R1 7B 大语言模型", 
            ModelTypeConst.LLM,
            ollama_credential, 
            OllamaChatModel
        )
    ]
    embedding_model_info_list = [
        ModelInfo(
            "bge-m3:latest", 
            "BGE-M3 向量模型", 
            ModelTypeConst.EMBEDDING,
            ollama_credential, 
            OllamaEmbeddingModel
        ),
        ModelInfo(
            "nomic-embed-text:latest", 
            "Nomic Embed Text 向量模型", 
            ModelTypeConst.EMBEDDING,
            ollama_credential, 
            OllamaEmbeddingModel
        )
    ]

# 构建模型信息管理器
model_info_manage = (
    ModelInfoManage.builder()
    .append_model_info_list(model_info_list)
    .append_default_model_info(model_info_list[0] if model_info_list else None)
    .append_model_info_list(embedding_model_info_list)
    .append_default_model_info(embedding_model_info_list[0] if embedding_model_info_list else None)
    .build()
)


class FastAPIOllamaModelProvider(IModelProvider):
    """FastAPI兼容的Ollama模型提供者"""

    def get_model_info_manage(self):
        """获取模型信息管理器"""
        return model_info_manage

    def get_model_provide_info(self):
        """获取提供者信息"""
        # 使用简单的SVG图标
        icon_content = """
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect width="24" height="24" rx="4" fill="#4F46E5"/>
            <path d="M12 6L18 12L12 18L6 12L12 6Z" fill="white"/>
            <circle cx="12" cy="12" r="2" fill="#4F46E5"/>
        </svg>
        """
        return ModelProvideInfo(
            provider='model_ollama_provider', 
            name='Ollama', 
            icon=icon_content
        )

    def get_dialogue_number(self):
        """获取对话数量"""
        return 3
    
    def get_model_type_list(self):
        """获取支持的模型类型列表"""
        types = []
        if model_info_list:
            types.append({"key": "大语言模型", "value": ModelTypeConst.LLM})
        if embedding_model_info_list:
            types.append({"key": "向量模型", "value": ModelTypeConst.EMBEDDING})
        return types
    
    def get_model_list(self, model_type: str = None):
        """获取模型列表"""
        models = []
        
        # 添加大语言模型
        if model_type is None or model_type == ModelTypeConst.LLM:
            for model_info in model_info_list:
                models.append({
                    "name": model_info.name,
                    "description": model_info.desc,
                    "type": model_info.model_type,
                    "provider": "ollama"
                })
        
        # 添加向量模型
        if model_type is None or model_type == ModelTypeConst.EMBEDDING:
            for model_info in embedding_model_info_list:
                models.append({
                    "name": model_info.name,
                    "description": model_info.desc,
                    "type": model_info.model_type,
                    "provider": "ollama"
                })
        
        return models
    
    def is_valid_credential(self, model_type: str, model_name: str, model_credential: Dict, model_params: Dict):
        """验证认证信息"""
        return ollama_credential.is_valid(model_type, model_name, {}, model_params, "ollama", raise_exception=False)
    
    def get_model(self, model_type: str, model_name: str, model_credential: Dict, **model_kwargs):
        """获取模型实例"""
        if model_type == ModelTypeConst.LLM:
            return OllamaChatModel.new_instance(model_type, model_name, model_credential, **model_kwargs)
        elif model_type == ModelTypeConst.EMBEDDING:
            return OllamaEmbeddingModel.new_instance(model_type, model_name, model_credential, **model_kwargs)
        else:
            raise ValueError(f"不支持的模型类型: {model_type}")
