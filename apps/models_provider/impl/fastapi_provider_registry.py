"""
FastAPI兼容的模型提供者注册管理器
"""
from typing import Dict, List, Optional, Type
from apps.models_provider.impl.fastapi_base_provider import IModelProvider, ModelTypeConst
from apps.models_provider.impl.fastapi_ollama_provider import FastAPIOllamaModelProvider
from apps.models_provider.impl.fastapi_oneapi_provider import FastAPIOneAPIModelProvider


class ModelProviderRegistry:
    """模型提供者注册管理器"""
    
    def __init__(self):
        self._providers: Dict[str, IModelProvider] = {}
        self._provider_classes: Dict[str, Type[IModelProvider]] = {}
        self._initialized = False
    
    def register_provider(self, provider_code: str, provider_class: Type[IModelProvider]):
        """注册提供者类"""
        self._provider_classes[provider_code] = provider_class
    
    def register_provider_instance(self, provider_code: str, provider_instance: IModelProvider):
        """注册提供者实例"""
        self._providers[provider_code] = provider_instance
    
    def get_provider(self, provider_code: str) -> Optional[IModelProvider]:
        """获取提供者实例"""
        if provider_code not in self._providers:
            if provider_code in self._provider_classes:
                # 延迟初始化
                provider_instance = self._provider_classes[provider_code]()
                self._providers[provider_code] = provider_instance
            else:
                return None
        return self._providers[provider_code]
    
    def get_all_providers(self) -> List[IModelProvider]:
        """获取所有提供者"""
        # 确保所有注册的提供者都被初始化
        for provider_code in self._provider_classes:
            if provider_code not in self._providers:
                self.get_provider(provider_code)
        return list(self._providers.values())
    
    def get_providers_info(self) -> List[Dict]:
        """获取所有提供者信息"""
        providers = self.get_all_providers()
        result = []
        for provider in providers:
            info = provider.get_model_provide_info()
            code = info.provider.replace('model_', '').replace('_provider', '')
            try:
                type_list = provider.get_model_type_list()
                model_types = [t.get("value") or t.get("type") for t in type_list if t]
            except Exception:
                model_types = []
            result.append({
                'code': code,
                'provider': code,
                'name': info.name,
                'icon': info.icon,
                'model_types': model_types,
            })
        return result
    
    def get_provider_by_name(self, provider_name: str) -> Optional[IModelProvider]:
        """根据提供者名称获取提供者"""
        for provider in self.get_all_providers():
            if provider.get_model_provide_info().name == provider_name:
                return provider
        return None
    
    def get_models_by_type(self, model_type: str) -> List[Dict]:
        """获取指定类型的所有模型"""
        models = []
        for provider in self.get_all_providers():
            try:
                provider_models = provider.get_model_list(model_type)
                models.extend(provider_models)
            except Exception as e:
                print(f"获取提供者 {provider.get_model_provide_info().name} 的模型失败: {e}")
        return models
    
    def get_model_types(self) -> List[Dict]:
        """获取所有支持的模型类型"""
        type_set = set()
        for provider in self.get_all_providers():
            try:
                provider_types = provider.get_model_type_list()
                for type_info in provider_types:
                    type_set.add((type_info['key'], type_info['value']))
            except Exception as e:
                print(f"获取提供者 {provider.get_model_provide_info().name} 的模型类型失败: {e}")
        
        # 转换为前端期望的格式
        result = []
        for key, value in sorted(type_set):
            result.append({
                'type': value,  # 前端期望的 'type' 字段
                'name': key     # 前端期望的 'name' 字段
            })
        return result
    
    def get_model_info(self, provider_code: str, model_type: str, model_name: str):
        """获取模型信息"""
        provider = self.get_provider(provider_code)
        if not provider:
            raise ValueError(f"提供者 {provider_code} 不存在")
        
        return provider.get_model_info_manage().get_model_info(model_type, model_name)
    
    def validate_credential(self, provider_code: str, model_type: str, model_name: str, 
                           model_credential: Dict, model_params: Dict) -> bool:
        """验证认证信息"""
        provider = self.get_provider(provider_code)
        if not provider:
            return False
        
        try:
            return provider.is_valid_credential(model_type, model_name, model_credential, model_params)
        except Exception:
            return False
    
    def create_model(self, provider_code: str, model_type: str, model_name: str, 
                     model_credential: Dict, **model_kwargs):
        """创建模型实例"""
        provider = self.get_provider(provider_code)
        if not provider:
            raise ValueError(f"提供者 {provider_code} 不存在")
        
        return provider.get_model(model_type, model_name, model_credential, **model_kwargs)


# 全局提供者注册表实例
provider_registry = ModelProviderRegistry()


def register_default_providers():
    """注册默认提供者：仅保留 Ollama（本地）与 One-API（统一网关）"""
    provider_registry.register_provider("ollama", FastAPIOllamaModelProvider)
    provider_registry.register_provider("oneapi", FastAPIOneAPIModelProvider)


def get_provider_registry() -> ModelProviderRegistry:
    """获取提供者注册表"""
    if not provider_registry._initialized:
        register_default_providers()
        provider_registry._initialized = True
    return provider_registry


# 便捷函数
def get_provider(provider_code: str) -> Optional[IModelProvider]:
    """获取提供者"""
    return get_provider_registry().get_provider(provider_code)


def get_all_providers() -> List[IModelProvider]:
    """获取所有提供者"""
    return get_provider_registry().get_all_providers()


def get_providers_info() -> List[Dict]:
    """获取所有提供者信息"""
    return get_provider_registry().get_providers_info()


def get_models_by_type(model_type: str) -> List[Dict]:
    """获取指定类型的所有模型"""
    return get_provider_registry().get_models_by_type(model_type)


def get_model_types() -> List[Dict]:
    """获取所有支持的模型类型"""
    return get_provider_registry().get_model_types() 