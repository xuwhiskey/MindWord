"""
One-API 统一模型网关提供者实现
通过 One-API 调用所有云端/第三方模型（OpenAI 兼容接口）
"""
from typing import List, Dict, Any, Optional

from apps.models_provider.impl.fastapi_base_provider import (
    IModelProvider, ModelProvideInfo, ModelInfo, ModelTypeConst, ModelInfoManage,
    BaseModelCredential, MindWordBaseModel
)
from apps.models_provider.impl.fastapi_utils import get_icon_content


class OneAPIModelCredential(BaseModelCredential):
    """One-API 模型认证类（base_url、api_key 可选，不填则使用系统配置）"""

    def is_valid(self, model_type: str, model_name, model: Dict[str, object], model_params, provider,
                 raise_exception=True):
        """验证认证信息：有 api_key 或系统配置即可"""
        try:
            from apps.common.oneapi_config import get_config as get_oneapi_config, get_default_oneapi_url
            c = get_oneapi_config()
            base_url = (model or {}).get("base_url") or c.get("base_url") or get_default_oneapi_url()
            api_key = (model or {}).get("api_key") or c.get("api_key") or ""
            if not api_key and raise_exception:
                raise Exception("请配置 One-API API Key（系统设置或模型凭据）")
            return True
        except Exception as e:
            if raise_exception:
                raise e
            return False

    def encryption_dict(self, model_info: Dict[str, object]):
        """加密敏感信息"""
        return model_info

    def get_model_params_setting_form(self, model_name):
        """获取模型参数设置表单（与 OpenAI 兼容）"""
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
                "props_info": {"description": "控制输出的随机性，值越高越随机"}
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
                "props_info": {"description": "控制输出的多样性"}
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
                    "max": 81920,
                    "placeholder": "请输入最大令牌数"
                },
                "props_info": {"description": "生成的最大令牌数"}
            }
        ]


class OneAPIChatModel(MindWordBaseModel):
    """One-API 聊天模型占位"""

    @staticmethod
    def new_instance(model_type, model_name, model_credential: Dict[str, object], **model_kwargs):
        return type('OneAPIChatModelInstance', (), {
            'model_type': model_type,
            'model_name': model_name,
            'model_credential': model_credential,
            **model_kwargs
        })()


class OneAPIEmbeddingModel(MindWordBaseModel):
    """One-API 嵌入模型占位"""

    @staticmethod
    def new_instance(model_type, model_name, model_credential: Dict[str, object], **model_kwargs):
        return type('OneAPIEmbeddingModelInstance', (), {
            'model_type': model_type,
            'model_name': model_name,
            'model_credential': model_credential,
            **model_kwargs
        })()


# 通用凭据与模型信息（One-API 模型名由用户输入或从 /v1/models 拉取）
_oneapi_credential = OneAPIModelCredential()
# 默认占位模型，实际列表由 get_model_list 动态拉取
_default_llm_info = ModelInfo(
    'gpt-3.5-turbo', 'One-API 大语言模型（以 One-API 中配置为准）', ModelTypeConst.LLM,
    _oneapi_credential, OneAPIChatModel
)
_default_embedding_info = ModelInfo(
    'text-embedding-ada-002', 'One-API 向量模型', ModelTypeConst.EMBEDDING,
    _oneapi_credential, OneAPIEmbeddingModel
)
model_info_manage = (
    ModelInfoManage.builder()
    .append_model_info_list([_default_llm_info, _default_embedding_info])
    .append_default_model_info(_default_llm_info)
    .append_default_model_info(_default_embedding_info)
    .build()
)


class FastAPIOneAPIModelProvider(IModelProvider):
    """One-API 统一模型提供者"""

    def get_model_info_manage(self):
        return model_info_manage

    def get_model_provide_info(self):
        icon_content = get_icon_content("openai", "openai_icon_svg")  # 复用 OpenAI 风格图标
        return ModelProvideInfo(
            provider='model_oneapi_provider',
            name='One-API',
            icon=icon_content
        )

    def get_model_list(self, model_type):
        """从 One-API /v1/models 拉取模型列表（可选）"""
        try:
            from apps.common.oneapi_config import get_config as get_oneapi_config, get_default_oneapi_url
            c = get_oneapi_config()
            base_url = (c.get("base_url") or get_default_oneapi_url()).rstrip("/")
            api_key = c.get("api_key") or ""
            if not api_key:
                return self.get_model_info_manage().get_model_list_by_model_type(model_type)
            import httpx
            with httpx.Client(timeout=10.0) as client:
                r = client.get(
                    f"{base_url}/v1/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )
            if r.status_code != 200:
                return self.get_model_info_manage().get_model_list_by_model_type(model_type)
            data = r.json()
            models = data.get("data") or []
            result = []
            for m in models:
                mid = m.get("id") or m.get("model") or ""
                if not mid:
                    continue
                # 简单按类型过滤：embedding 常见命名
                if model_type == ModelTypeConst.EMBEDDING.value:
                    if "embedding" in mid.lower() or "embed" in mid.lower():
                        result.append({"name": mid, "description": m.get("description", "") or mid})
                else:
                    result.append({"name": mid, "description": m.get("description", "") or mid})
            if result:
                return result
            return self.get_model_info_manage().get_model_list_by_model_type(model_type)
        except Exception:
            return self.get_model_info_manage().get_model_list_by_model_type(model_type)

    def get_dialogue_number(self):
        return 3
