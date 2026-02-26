"""
AI模型服务
"""
import asyncio
import json
import logging
import os
from typing import Optional, Dict, Any, AsyncGenerator
from openai import AsyncOpenAI
import httpx
from apps.common.proxy import get_proxy_url, get_httpx_proxy_kwargs

logger = logging.getLogger(__name__)


class AIModelService:
    """AI模型服务"""
    
    def __init__(self):
        self.openai_client = None
        self._init_clients()
    
    def _init_clients(self):
        """初始化AI客户端"""
        # 这里应该从配置中获取API密钥
        # 暂时使用环境变量
        import os
        openai_api_key = os.getenv("OPENAI_API_KEY", "")
        if openai_api_key:
            self.openai_client = AsyncOpenAI(api_key=openai_api_key)
    
    async def chat_completion(
        self,
        messages: list,
        model_provider: str = "oneapi",
        model_name: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
        model_id: Optional[str] = None,
        db_session = None
    ) -> Dict[str, Any]:
        """聊天完成"""
        # 如果提供了model_id，优先使用模型提供者系统
        if model_id and db_session:
            try:
                print(f"🔍 使用模型ID调用真实模型服务: {model_id}")
                # 从数据库获取模型信息
                from apps.models_provider.services.model_service import ModelService
                model_service = ModelService(db_session)
                model = await model_service.get_model_by_id(model_id)
                
                if model:
                    print(f"🔍 找到模型: {model.get('name', 'Unknown')}")
                    print(f"🔍 模型提供者: {model.get('provider', 'Unknown')}")
                    
                    # 构建模型参数设置
                    model_params_setting = {}
                    if temperature is not None:
                        model_params_setting["temperature"] = temperature
                    if max_tokens is not None:
                        model_params_setting["max_tokens"] = max_tokens
                    
                    # 调用真实的模型服务（传入完整 messages，含 system/RAG 上下文与用户消息）
                    from apps.models_provider.routes import call_real_model
                    
                    if not messages or len(messages) == 0:
                        messages = [{"role": "user", "content": "请回答我的问题"}]
                    
                    print(f"🔍 调用真实模型服务，消息条数: {len(messages)}（含 system/user）")
                    ai_response = await call_real_model(model, messages, model_params_setting)
                    
                    print(f"✅ 真实模型服务调用成功")
                    return ai_response
                    
                else:
                    print(f"⚠️ 模型不存在: {model_id}")
            except Exception as e:
                print(f"⚠️ 调用真实模型服务失败: {e}")
                # 配额不足等业务错误直接抛出，不回退
                if "配额不足" in str(e):
                    raise
                print(f"🔍 回退到默认模型服务")
        
        # 回退到默认的模型服务
        if model_provider == "oneapi":
            return await self._oneapi_chat_completion(
                messages, model_name, temperature, max_tokens, stream
            )
        elif model_provider == "ollama":
            raise ValueError("请使用模型ID选择 Ollama 模型，或通过 One-API 调用")
        else:
            raise ValueError(f"不支持的模型提供者: {model_provider}，仅支持 oneapi 与 ollama（通过模型ID）")
    
    async def _oneapi_chat_completion(
        self,
        messages: list,
        model_name: str,
        temperature: float,
        max_tokens: int,
        stream: bool
    ) -> Dict[str, Any]:
        """通过 One-API 聊天完成（需配置 ONE_API_BASE_URL / ONE_API_API_KEY 或使用模型ID）"""
        from apps.common.oneapi_config import get_config as get_oneapi_config
        c = get_oneapi_config()
        from apps.common.oneapi_config import get_default_oneapi_url
        base_url = c.get("base_url") or get_default_oneapi_url()
        api_key = c.get("api_key") or ""
        if not api_key:
            raise ValueError("请配置 ONE_API_API_KEY 或使用已配置的模型ID")

        timeout = httpx.Timeout(300.0)
        proxy_url = get_proxy_url()
        http_client = httpx.AsyncClient(
            timeout=timeout,
            **({"proxy": proxy_url} if proxy_url else {}),
        )
        client = AsyncOpenAI(
            base_url=base_url.rstrip("/"),
            api_key=api_key,
            http_client=http_client,
        )
        try:
            response = await client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            if stream:
                return {"stream": response}
            # 防止 One-API 返回错误时 response 非预期类型（如 str）
            if not hasattr(response, "choices") or not response.choices:
                raise ValueError("One-API 返回异常，请检查配置与配额。")
            return {
                "content": response.choices[0].message.content,
                "tokens_used": getattr(response, "usage", None) and response.usage.total_tokens or 0,
                "model": getattr(response, "model", None) or model_name
            }
        except ValueError as e:
            raise
        except Exception as e:
            err_msg = str(e).lower()
            if "403" in err_msg or "quota" in err_msg or "insufficient" in err_msg or "forbidden" in err_msg:
                raise ValueError("配额不足，请联系管理员在 One-API 中为当前账号补充配额。")
            logger.error(f"One-API error: {e}")
            raise
    
    async def stream_chat_completion(
        self,
        messages: list,
        model_provider: str = "oneapi",
        model_name: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        model_id: Optional[str] = None,
        db_session = None
    ) -> AsyncGenerator[str, None]:
        """流式聊天完成"""
        try:
            # 如果提供了model_id，优先使用模型提供者系统
            if model_id and db_session:
                try:
                    print(f"🔍 流式调用使用模型ID: {model_id}")
                    # 从数据库获取模型信息
                    from apps.models_provider.services.model_service import ModelService
                    model_service = ModelService(db_session)
                    model = await model_service.get_model_by_id(model_id)
                    
                    if model:
                        print(f"🔍 找到模型: {model.get('name', 'Unknown')}")
                        
                        # 构建模型参数设置
                        model_params_setting = {}
                        if temperature is not None:
                            model_params_setting["temperature"] = temperature
                        if max_tokens is not None:
                            model_params_setting["max_tokens"] = max_tokens
                        
                        if not messages or len(messages) == 0:
                            messages = [{"role": "user", "content": "请回答我的问题"}]
                        
                        print(f"🔍 流式调用真实模型服务，消息条数: {len(messages)}（含 system/user）")
                        
                        # 尝试实现真正的流式调用
                        provider = model.get("provider", "").lower()
                        
                        if provider == "ollama":
                            try:
                                async for chunk in self._stream_ollama_model(model, messages, model_params_setting):
                                    yield chunk
                                return
                            except Exception as e:
                                print(f"⚠️ Ollama流式调用失败: {e}")
                                print(f"🔍 回退到模拟流式输出")
                        
                        # 对于其他提供者或流式调用失败的情况，使用改进的模拟流式输出
                        from apps.models_provider.routes import call_real_model
                        ai_response = await call_real_model(model, messages, model_params_setting)
                        
                        content = ai_response.get("content", "模型无响应")
                        
                        # 实现真正的打字机效果：按合理的语义单位分割
                        import re
                        
                        # 使用更合理的分割策略，实现打字机效果
                        segments = []
                        
                        # 预处理：移除多余的空白字符
                        content = re.sub(r'\s+', ' ', content.strip())
                        
                        # 按句子分割，这是最自然的分割方式
                        sentences = re.split(r'([。！？\n])', content)
                        
                        for sentence in sentences:
                            if sentence.strip():
                                # 如果句子较短（<=25字符），直接作为一个整体
                                if len(sentence) <= 25:
                                    segments.append(sentence)
                                else:
                                    # 对于较长的句子，按逗号分割，但保持合理的长度
                                    phrases = re.split(r'([，、；])', sentence)
                                    current_phrase = ""
                                    
                                    for phrase in phrases:
                                        if phrase.strip():
                                            current_phrase += phrase
                                            # 分割条件：遇到逗号且当前短语长度>=8，或者长度>=20
                                            if (phrase in "，、；" and len(current_phrase) >= 8) or len(current_phrase) >= 20:
                                                if current_phrase.strip():
                                                    segments.append(current_phrase.strip())
                                                current_phrase = ""
                                    
                                    # 处理剩余的短语
                                    if current_phrase.strip():
                                        segments.append(current_phrase.strip())
                        
                        # 输出分割后的内容，实现打字机效果
                        for segment in segments:
                            if segment.strip() and len(segment.strip()) > 0:
                                yield segment.strip()
                                # 设置合理的延迟，实现打字机效果
                                # 短段延迟短，长段延迟长，但都在合理范围内
                                delay = max(0.08, min(0.15, len(segment) * 0.01))
                                await asyncio.sleep(delay)
                        
                        return
                        
                    else:
                        print(f"⚠️ 模型不存在: {model_id}")
                except Exception as e:
                    print(f"⚠️ 流式调用真实模型服务失败: {e}")
                    print(f"🔍 回退到默认流式模型服务")
            
            # 回退到默认的流式模型服务，但使用改进的分割策略
            print(f"🔍 使用改进的分割策略进行回退流式输出")
            
            # 获取非流式响应，然后使用改进的分割策略
            result = await self.chat_completion(
                messages, model_provider, model_name, temperature, max_tokens, stream=False
            )
            
            content = result.get("content", "模型无响应")
            
            # 使用相同的打字机效果分割策略
            import re
            
            # 使用更合理的分割策略，实现打字机效果
            segments = []
            
            # 预处理：移除多余的空白字符
            content = re.sub(r'\s+', ' ', content.strip())
            
            # 按句子分割，这是最自然的分割方式
            sentences = re.split(r'([。！？\n])', content)
            
            for sentence in sentences:
                if sentence.strip():
                    # 如果句子较短（<=25字符），直接作为一个整体
                    if len(sentence) <= 25:
                        segments.append(sentence)
                    else:
                        # 对于较长的句子，按逗号分割，但保持合理的长度
                        phrases = re.split(r'([，、；])', sentence)
                        current_phrase = ""
                        
                        for phrase in phrases:
                            if phrase.strip():
                                current_phrase += phrase
                                # 分割条件：遇到逗号且当前短语长度>=8，或者长度>=20
                                if (phrase in "，、；" and len(current_phrase) >= 8) or len(current_phrase) >= 20:
                                    if current_phrase.strip():
                                        segments.append(current_phrase.strip())
                                    current_phrase = ""
                        
                        # 处理剩余的短语
                        if current_phrase.strip():
                            segments.append(current_phrase.strip())
            
            # 输出分割后的内容，实现打字机效果
            for segment in segments:
                if segment.strip() and len(segment.strip()) > 0:
                    yield segment.strip()
                    # 设置合理的延迟，实现打字机效果
                    # 短段延迟短，长段延迟长，但都在合理范围内
                    delay = max(0.08, min(0.15, len(segment) * 0.01))
                    await asyncio.sleep(delay)
                
        except Exception as e:
            logger.error(f"Stream chat completion error: {e}")
            yield f"Error: {str(e)}"
    
    def estimate_tokens(self, text: str) -> int:
        """估算文本的token数量"""
        # 简单的token估算，实际应该使用tokenizer
        return len(text.split()) + len(text) // 4
    
    def _normalize_messages_for_ollama(self, messages) -> list:
        """将 messages 转为 Ollama 格式（role + content）。"""
        if isinstance(messages, str):
            return [{"role": "user", "content": messages}]
        out = []
        for m in messages or []:
            if isinstance(m, dict) and m.get("content"):
                role = (m.get("role") or "user").lower()
                if role not in ("system", "user", "assistant"):
                    role = "user"
                out.append({"role": role, "content": m["content"]})
        return out if out else [{"role": "user", "content": "请回答我的问题"}]

    async def _stream_ollama_model(self, model: dict, message_or_messages, model_params_setting: dict = None):
        """Ollama模型的真正流式调用。message_or_messages 可为 str 或 list（含 system/user，用于 RAG）。"""
        try:
            import httpx
            
            messages = self._normalize_messages_for_ollama(message_or_messages)
            
            # 获取Ollama服务地址：环境变量 OLLAMA_API_URL 优先
            from apps.common.oneapi_config import get_default_ollama_url
            base_url = os.getenv("OLLAMA_API_URL", get_default_ollama_url()).rstrip("/")
            credentials = model.get("credential", {})
            if isinstance(credentials, dict) and credentials.get("base_url"):
                base_url = (credentials.get("base_url") or base_url).rstrip("/")
            elif isinstance(credentials, str) and credentials.strip():
                try:
                    cred_dict = json.loads(credentials)
                    if cred_dict.get("base_url"):
                        base_url = cred_dict.get("base_url", base_url).rstrip("/")
                except json.JSONDecodeError:
                    print(f"⚠️ 凭据字符串解析失败，使用: {base_url}")
            
            print(f"🔍 使用Ollama服务地址: {base_url}")
            
            # 构建请求数据：完整 messages（含 system 与 user）
            request_data = {
                "model": model.get("model_name", "llama2"),
                "messages": messages,
                "stream": True  # 启用流式输出
            }
            
            # 添加模型参数设置
            if model_params_setting:
                if "temperature" in model_params_setting:
                    request_data["temperature"] = model_params_setting["temperature"]
                if "top_p" in model_params_setting:
                    request_data["top_p"] = model_params_setting["top_p"]
                if "max_tokens" in model_params_setting:
                    request_data["num_predict"] = model_params_setting["max_tokens"]
            
            print(f"🔍 调用Ollama流式API: {base_url}/api/chat")
            
            timeout = httpx.Timeout(60.0)
            async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
                async with client.stream("POST", f"{base_url}/api/chat", json=request_data) as response:
                    if response.status_code == 200:
                        async for line in response.aiter_lines():
                            if line.strip():
                                try:
                                    data = json.loads(line)
                                    if "message" in data and "content" in data["message"]:
                                        content = data["message"]["content"]
                                        if content:
                                            yield content
                                except json.JSONDecodeError:
                                    continue
                    elif response.status_code == 502:
                        raise Exception(
                            f"Ollama 返回 502，请确认 Ollama 已启动（如：ollama serve）且地址正确：{base_url}；"
                            "若后端在 Docker 中运行，可设置 OLLAMA_API_URL=http://host.docker.internal:11434"
                        )
                    else:
                        raise Exception(f"Ollama API调用失败: {response.status_code}")
                        
        except httpx.ConnectError as e:
            hint = (
                f"无法连接 Ollama（{base_url}）。请确认 Ollama 已启动，或在 .env 中设置 OLLAMA_API_URL。"
            )
            print(f"❌ Ollama流式连接失败: {e}")
            raise Exception(f"Ollama流式调用失败: {hint}")
        except Exception as e:
            print(f"❌ Ollama流式调用失败: {e}")
            raise e
    
    async def get_available_models(self, provider: str = "oneapi") -> list:
        """获取可用的模型列表（One-API 下由工作空间已配置模型决定，此处返回常见占位）"""
        if provider == "oneapi":
            return [
                {"id": "gpt-4", "name": "GPT-4"},
                {"id": "gpt-4-turbo", "name": "GPT-4 Turbo"},
                {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo"},
                {"id": "gpt-3.5-turbo-16k", "name": "GPT-3.5 Turbo 16K"},
            ]
        elif provider == "ollama":
            return []  # Ollama 模型列表由 /api/tags 或工作空间模型提供
        return []


# 全局AI模型服务实例
ai_model_service = AIModelService() 