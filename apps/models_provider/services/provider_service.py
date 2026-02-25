"""
模型提供者服务层
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from apps.models_provider.impl.provider_constants import ModelProviderConstants


class ProviderService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_providers(self) -> List[Dict[str, Any]]:
        """获取所有模型提供者"""
        try:
            return ModelProviderConstants.get_providers_info()
        except Exception as e:
            print(f"获取模型提供者失败: {e}")
            return []
    
    async def get_model_types(self, provider: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取模型类型列表"""
        try:
            if provider:
                provider_instance = ModelProviderConstants.get_provider(provider)
                if provider_instance:
                    type_list = provider_instance.get_model_type_list()
                    # 转换为前端期望的格式
                    result = []
                    for type_info in type_list:
                        result.append({
                            'type': type_info['value'],  # 前端期望的 'type' 字段
                            'name': type_info['key']     # 前端期望的 'name' 字段
                        })
                    return result
                return []
            
            # 返回所有提供者支持的模型类型（去重）
            return ModelProviderConstants.get_model_types()
        except Exception as e:
            print(f"获取模型类型列表失败: {e}")
            return []
    
    async def get_provider_model_list(self, provider: str, model_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取提供者的模型列表"""
        try:
            provider_instance = ModelProviderConstants.get_provider(provider)
            if not provider_instance:
                print(f"未找到提供者: {provider}")
                return []
            
            if model_type:
                return provider_instance.get_model_list(model_type)
            else:
                return provider_instance.get_model_info_manage().get_model_list()
        except Exception as e:
            print(f"获取提供者模型列表失败: {e}")
            return []
    
    async def get_model_params_form(self, provider: str, model_type: str, model_name: str) -> Optional[List[Dict[str, Any]]]:
        """获取模型参数表单"""
        try:
            provider_instance = ModelProviderConstants.get_provider(provider)
            if not provider_instance:
                print(f"未找到提供者: {provider}")
                return None
            
            # 获取模型信息
            model_info = provider_instance.get_model_info_manage().get_model_info(model_type, model_name)
            return model_info.model_credential.get_model_params_setting_form(model_name)
        except Exception as e:
            print(f"获取模型参数表单失败: {e}")
            return None
    
    async def get_model_credential_form(self, provider: str, model_type: str, model_name: str) -> Optional[List[Dict[str, Any]]]:
        """获取模型认证表单"""
        try:
            provider_instance = ModelProviderConstants.get_provider(provider)
            if not provider_instance:
                print(f"未找到提供者: {provider}")
                return None
            
            # 获取模型信息
            model_info = provider_instance.get_model_info_manage().get_model_info(model_type, model_name)
            # 这里需要根据具体的认证表单实现来返回
            # 暂时返回空列表，后续可以根据需要完善
            return []
        except Exception as e:
            print(f"获取模型认证表单失败: {e}")
            return None 