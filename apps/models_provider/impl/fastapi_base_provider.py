"""
FastAPI兼容的基础模型提供者系统
"""
from abc import ABC, abstractmethod
from enum import Enum
from functools import reduce
from typing import Dict, Iterator, Type, List, Optional, Any
from pydantic import BaseModel
import uuid


class DownModelChunkStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"
    PULLING = "pulling"
    UNKNOWN = 'unknown'


class ValidCode(int, Enum):
    VALID_ERROR = 500
    MODEL_NOT_FOUND = 404


class DownModelChunk(BaseModel):
    """模型下载块信息"""
    model_config = {"protected_namespaces": ()}
    
    status: DownModelChunkStatus
    digest: str
    progress: int
    details: str
    index: int

    def to_dict(self):
        return {
            "details": self.details,
            "status": self.status.value,
            "digest": self.digest,
            "progress": self.progress,
            "index": self.index
        }


class ModelTypeConst(str, Enum):
    """模型类型常量"""
    LLM = "LLM"
    EMBEDDING = "EMBEDDING"
    STT = "STT"
    TTS = "TTS"
    IMAGE = "IMAGE"
    TTI = "TTI"
    RERANKER = "RERANKER"

    @property
    def message(self) -> str:
        """获取类型显示名称"""
        messages = {
            "LLM": "大语言模型",
            "EMBEDDING": "向量模型",
            "STT": "语音识别",
            "TTS": "语音合成",
            "IMAGE": "视觉模型",
            "TTI": "图像生成",
            "RERANKER": "重排序"
        }
        return messages.get(self.value, self.value)


class IModelProvider(ABC):
    """模型提供者接口"""
    
    @abstractmethod
    def get_model_info_manage(self):
        """获取模型信息管理器"""
        pass

    @abstractmethod
    def get_model_provide_info(self):
        """获取提供者信息"""
        pass

    def get_model_type_list(self):
        """获取模型类型列表"""
        return self.get_model_info_manage().get_model_type_list()

    def get_model_list(self, model_type):
        """获取指定类型的模型列表"""
        if model_type is None:
            raise ValueError('模型类型不能为空')
        return self.get_model_info_manage().get_model_list_by_model_type(model_type)

    def get_model_credential(self, model_type, model_name):
        """获取模型认证信息"""
        model_info = self.get_model_info_manage().get_model_info(model_type, model_name)
        return model_info.model_credential

    def get_model_params(self, model_type, model_name):
        """获取模型参数"""
        model_info = self.get_model_info_manage().get_model_info(model_type, model_name)
        return model_info.model_credential

    def is_valid_credential(self, model_type, model_name, model_credential: Dict[str, object],
                            model_params: Dict[str, object], raise_exception=False):
        """验证认证信息"""
        model_info = self.get_model_info_manage().get_model_info(model_type, model_name)
        return model_info.model_credential.is_valid(model_type, model_name, model_credential, model_params, self,
                                                    raise_exception=raise_exception)

    def get_model(self, model_type, model_name, model_credential: Dict[str, object], **model_kwargs) -> BaseModel:
        """获取模型实例"""
        model_info = self.get_model_info_manage().get_model_info(model_type, model_name)
        return model_info.model_class.new_instance(model_type, model_name, model_credential, **model_kwargs)

    def get_dialogue_number(self):
        """获取对话数量"""
        return 3

    def down_model(self, model_type: str, model_name, model_credential: Dict[str, object]) -> Iterator[DownModelChunk]:
        """下载模型"""
        raise NotImplementedError('当前平台不支持下载模型')


class MindWordBaseModel(ABC):
    """MindWord基础模型类"""
    
    @staticmethod
    @abstractmethod
    def new_instance(model_type, model_name, model_credential: Dict[str, object], **model_kwargs):
        """创建新实例"""
        pass

    @staticmethod
    def is_cache_model():
        """是否为缓存模型"""
        return True

    @staticmethod
    def filter_optional_params(model_kwargs):
        """过滤可选参数"""
        optional_params = {}
        for key, value in model_kwargs.items():
            if key not in ['model_id', 'use_local', 'streaming', 'show_ref_label', 'stream']:
                if key == 'extra_body' and isinstance(value, dict):
                    optional_params = {**optional_params, **value}
                else:
                    optional_params[key] = value
        return optional_params


class BaseModelCredential(ABC):
    """基础模型认证类"""

    @abstractmethod
    def is_valid(self, model_type: str, model_name, model: Dict[str, object], model_params, provider,
                 raise_exception=True):
        """验证认证信息"""
        pass

    @abstractmethod
    def encryption_dict(self, model_info: Dict[str, object]):
        """加密敏感信息"""
        pass

    def get_model_params_setting_form(self, model_name):
        """获取模型参数设置表单"""
        return []

    @staticmethod
    def encryption(message: str):
        """加密敏感字段数据"""
        if not message or len(message) < 6:
            return message
        return message[:3] + "*" * (len(message) - 6) + message[-3:]


class ModelInfo:
    """模型信息类"""
    
    def __init__(self, name: str, desc: str, model_type: ModelTypeConst, model_credential: BaseModelCredential,
                 model_class: Type[MindWordBaseModel], **keywords):
        self.name = name
        self.desc = desc
        self.model_type = model_type.name
        self.model_credential = model_credential
        self.model_class = model_class
        if keywords is not None:
            for key in keywords.keys():
                self.__setattr__(key, keywords.get(key))

    def get_name(self):
        """获取模型名称"""
        return self.name

    def get_desc(self):
        """获取模型描述"""
        return self.desc

    def get_model_type(self):
        """获取模型类型"""
        return self.model_type

    def get_model_class(self):
        """获取模型类"""
        return self.model_class

    def to_dict(self):
        """转换为字典"""
        result = {}
        for attr in vars(self):
            if not attr.startswith("__") and attr not in ['model_credential', 'model_class']:
                value = self.__getattribute__(attr)
                # 将 'desc' 转换为 'description' 以匹配前端期望
                if attr == 'desc':
                    result['description'] = value
                else:
                    result[attr] = value
        return result


class ModelInfoManage:
    """模型信息管理器"""
    
    def __init__(self):
        self.model_dict = {}
        self.model_list = []
        self.default_model_list = []
        self.default_model_dict = {}

    def append_model_info(self, model_info: ModelInfo):
        """添加模型信息"""
        self.model_list.append(model_info)
        model_type_dict = self.model_dict.get(model_info.model_type)
        if model_type_dict is None:
            self.model_dict[model_info.model_type] = {model_info.name: model_info}
        else:
            model_type_dict[model_info.name] = model_info

    def append_default_model_info(self, model_info: ModelInfo):
        """添加默认模型信息"""
        self.default_model_list.append(model_info)
        self.default_model_dict[model_info.model_type] = model_info

    def get_model_list(self):
        """获取所有模型列表"""
        return [model.to_dict() for model in self.model_list]

    def get_model_list_by_model_type(self, model_type):
        """根据类型获取模型列表"""
        return [model.to_dict() for model in self.model_list if model.model_type == model_type]

    def get_model_type_list(self):
        """获取模型类型列表"""
        return [{'key': _type.message, 'value': _type.value} for _type in ModelTypeConst if
                len([model for model in self.model_list if model.model_type == _type.name]) > 0]

    def get_model_info(self, model_type, model_name) -> ModelInfo:
        """获取模型信息"""
        model_info = self.model_dict.get(model_type, {}).get(model_name, self.default_model_dict.get(model_type))
        if model_info is None:
            raise ValueError('模型不支持')
        return model_info

    class builder:
        """构建器模式"""
        
        def __init__(self):
            self.modelInfoManage = ModelInfoManage()

        def append_model_info(self, model_info: ModelInfo):
            """添加模型信息"""
            self.modelInfoManage.append_model_info(model_info)
            return self

        def append_model_info_list(self, model_info_list: List[ModelInfo]):
            """添加模型信息列表"""
            for model_info in model_info_list:
                self.modelInfoManage.append_model_info(model_info)
            return self

        def append_default_model_info(self, model_info: ModelInfo):
            """添加默认模型信息"""
            self.modelInfoManage.append_default_model_info(model_info)
            return self

        def build(self):
            """构建"""
            return self.modelInfoManage


class ModelProvideInfo:
    """模型提供者信息"""
    
    def __init__(self, provider: str, name: str, icon: str):
        self.provider = provider
        self.name = name
        self.icon = icon

    def to_dict(self):
        """转换为字典"""
        return reduce(lambda x, y: {**x, **y},
                      [{attr: self.__getattribute__(attr)} for attr in vars(self) if
                       not attr.startswith("__")], {}) 