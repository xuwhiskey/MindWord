"""
模型提供者常量管理 - FastAPI版本
"""
from typing import Dict, List, Optional
from apps.models_provider.impl.fastapi_provider_registry import get_provider_registry, get_provider, get_all_providers, get_providers_info


class ModelProviderConstants:
    """模型提供者常量类 - FastAPI兼容版本"""
    
    @staticmethod
    def get_provider(provider_code: str):
        """根据提供者代码获取提供者实例"""
        return get_provider(provider_code)
    
    @staticmethod
    def get_all_providers():
        """获取所有提供者"""
        return get_all_providers()
    
    @staticmethod
    def get_providers_info():
        """获取所有提供者信息"""
        return get_providers_info()
    
    @staticmethod
    def get_models_by_type(model_type: str):
        """获取指定类型的所有模型"""
        registry = get_provider_registry()
        return registry.get_models_by_type(model_type)
    
    @staticmethod
    def get_model_types(provider_code: Optional[str] = None):
        """获取模型类型列表"""
        registry = get_provider_registry()
        if provider_code:
            # 如果指定了提供者，获取该提供者的模型类型
            provider = registry.get_provider(provider_code)
            if provider:
                type_list = provider.get_model_type_list()
                # 转换为前端期望的格式
                result = []
                for type_info in type_list:
                    result.append({
                        'type': type_info['value'],  # 前端期望的 'type' 字段
                        'name': type_info['key']     # 前端期望的 'name' 字段
                    })
                return result
            return []
        else:
            # 否则获取所有提供者支持的模型类型
            return registry.get_model_types()
    
    @staticmethod
    def validate_credential(provider_code: str, model_type: str, model_name: str, 
                           model_credential: Dict, model_params: Dict) -> bool:
        """验证认证信息"""
        registry = get_provider_registry()
        return registry.validate_credential(provider_code, model_type, model_name, model_credential, model_params)
    
    @staticmethod
    def create_model(provider_code: str, model_type: str, model_name: str, 
                     model_credential: Dict, **model_kwargs):
        """创建模型实例"""
        registry = get_provider_registry()
        return registry.create_model(provider_code, model_type, model_name, model_credential, **model_kwargs) 