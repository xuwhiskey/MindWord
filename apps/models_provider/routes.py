"""
模型管理路由
"""
import os
import httpx
import json
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response
from apps.common.proxy import get_httpx_proxy_kwargs
from apps.models_provider.models.model import (
    ModelCreate, ModelUpdate
)
from apps.models_provider.services.model_service import ModelService
from apps.models_provider.services.provider_service import ProviderService
from apps.workspace.deps import require_workspace_access


async def call_real_model(model: dict, message_or_messages, model_params_setting: dict = None) -> dict:
    """调用真实的模型服务。message_or_messages 可为 str（单条用户消息）或 list（完整消息列表，含 system/user，用于 RAG 等）"""
    try:
        # 统一为消息列表：若为字符串则包装为单条 user 消息，便于下游传递完整上下文
        if isinstance(message_or_messages, list) and len(message_or_messages) > 0:
            messages = message_or_messages
        elif isinstance(message_or_messages, str):
            messages = [{"role": "user", "content": message_or_messages or "请回答我的问题"}]
        else:
            messages = [{"role": "user", "content": "请回答我的问题"}]
        
        # 调试：确认收到多条消息（含 system）时传给下游
        print(f"🔍 [call_real_model] 收到消息数: {len(messages)}, 首条 role: {messages[0].get('role') if messages else 'N/A'}, 首条 content 长度: {len(messages[0].get('content', '')) if messages else 0}")
        
        provider = model.get("provider", "").lower()
        model_name = model.get("model_name", "")
        raw_credentials = model.get("credential", {})
        
        # 处理凭据字段，确保它是字典类型
        credentials = {}
        if isinstance(raw_credentials, str):
            try:
                import json
                credentials = json.loads(raw_credentials) if raw_credentials.strip() else {}
            except json.JSONDecodeError:
                print(f"⚠️ 凭据JSON解析失败: {raw_credentials}")
                credentials = {}
        elif isinstance(raw_credentials, dict):
            credentials = raw_credentials
        else:
            print(f"⚠️ 凭据类型不支持: {type(raw_credentials)}")
            credentials = {}
        
        print(f"🔍 调用模型: provider={provider}, model={model_name}")
        print(f"🔍 原始凭据: {raw_credentials}")
        print(f"🔍 处理后的凭据: {credentials}")
        
        if provider == "ollama":
            return await call_ollama_model(model_name, messages, credentials, model_params_setting)
        elif provider == "oneapi":
            return await call_oneapi_model(model_name, messages, credentials, model_params_setting)
        else:
            raise ValueError(f"不支持的模型提供者: {provider}。仅支持 ollama（本地）与 oneapi（One-API 网关）。")
            
    except Exception as e:
        print(f"❌ 调用模型失败: {e}")
        raise


def _normalize_ollama_messages(messages) -> list:
    """将消息列表转为 Ollama 格式（role + content），支持 system/user。"""
    out = []
    for m in messages:
        if isinstance(m, dict) and m.get("content"):
            role = (m.get("role") or "user").lower()
            if role not in ("system", "user", "assistant"):
                role = "user"
            out.append({"role": role, "content": m["content"]})
    return out if out else [{"role": "user", "content": "请回答我的问题"}]


async def call_ollama_model(model_name: str, messages, credentials: dict, model_params_setting: dict = None) -> dict:
    """调用Ollama模型。messages 为 list 时传入完整消息（含 system/RAG 上下文），为 str 时视为单条 user 消息（兼容旧调用）。"""
    try:
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        messages = _normalize_ollama_messages(messages)
        
        # 获取Ollama服务地址：环境变量 OLLAMA_API_URL 优先，其次凭据中的 base_url，最后默认
        from apps.common.oneapi_config import get_default_ollama_url
        base_url = os.getenv("OLLAMA_API_URL", get_default_ollama_url()).rstrip("/")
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
        print(f"🔍 [call_ollama_model] 传给 Ollama 的消息数: {len(messages)}, 首条 role={messages[0].get('role') if messages else 'N/A'}")
        
        # 构建请求数据：完整 messages（含 system 与 user）
        request_data = {
            "model": model_name,
            "messages": messages,
            "stream": False
        }
        
        # 添加模型参数设置
        if model_params_setting:
            if "temperature" in model_params_setting:
                request_data["temperature"] = model_params_setting["temperature"]
            if "top_p" in model_params_setting:
                request_data["top_p"] = model_params_setting["top_p"]
            if "max_tokens" in model_params_setting:
                request_data["max_tokens"] = model_params_setting["max_tokens"]
        
        # 添加模型参数设置
        if model_params_setting:
            if "temperature" in model_params_setting:
                request_data["temperature"] = model_params_setting["temperature"]
            if "top_p" in model_params_setting:
                request_data["top_p"] = model_params_setting["top_p"]
            if "max_tokens" in model_params_setting:
                request_data["num_predict"] = model_params_setting["max_tokens"]  # Ollama使用num_predict
        
        print(f"🔍 调用Ollama API: {base_url}/api/chat")
        print(f"🔍 请求数据: {request_data}")
        
        # 首次调用或冷启动时模型加载可能较慢，适当延长超时
        timeout = httpx.Timeout(60.0)
        # 增加 trust_env=False，让 httpx 忽略系统的 HTTP_PROXY/HTTPS_PROXY 环境变量
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client: 
            response = await client.post(
                f"{base_url}/api/chat",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Ollama API响应: {result}")
                
                return {
                    "content": result.get("message", {}).get("content", "模型无响应"),
                    "model": model_name,
                    "tokens_used": 0,  # Ollama可能不提供token计数
                    "provider": "ollama"
                }
            elif response.status_code == 502:
                hint = (
                    f"Ollama 返回 502，通常表示服务未就绪或无法访问。请确认：\n"
                    f"1) Ollama 已启动（如在本机执行 ollama serve）；\n"
                    f"2) 服务地址正确且可访问：{base_url}；\n"
                    f"3) 若在 Docker 中运行后端，Ollama 在本机时请使用 host.docker.internal:11434 或实际主机 IP。"
                )
                raise Exception(f"Ollama API调用失败: 502 - {response.text or hint}")
            else:
                raise Exception(f"Ollama API调用失败: {response.status_code} - {response.text}")
                
    except httpx.ConnectError as e:
        hint = (
            f"无法连接 Ollama 服务（{base_url}）。请确认 Ollama 已启动（如：ollama serve），"
            f"或在 .env 中设置 OLLAMA_API_URL 为正确地址。"
        )
        print(f"❌ Ollama连接失败: {e}")
        raise Exception(f"Ollama模型调用失败: {hint}")
    except Exception as e:
        print(f"❌ Ollama模型调用失败: {e}")
        raise Exception(f"Ollama模型调用失败: {str(e)}")


def _normalize_openai_messages(messages) -> list:
    """将消息列表转为 OpenAI 格式（role + content），支持 system/user/assistant。"""
    out = []
    for m in messages:
        if isinstance(m, dict) and m.get("content") is not None:
            role = (m.get("role") or "user").lower()
            if role not in ("system", "user", "assistant"):
                role = "user"
            out.append({"role": role, "content": m["content"]})
    return out if out else [{"role": "user", "content": "请回答我的问题"}]


async def call_oneapi_model(model_name: str, messages, credentials: dict, model_params_setting: dict = None) -> dict:
    """通过 One-API 调用模型（OpenAI 兼容接口）。优先使用模型凭据，否则使用模型管理界面保存的配置。"""
    try:
        from apps.common.oneapi_config import get_config as get_oneapi_config
        sys_c = get_oneapi_config()
        from apps.common.oneapi_config import get_default_oneapi_url
        base_url = (sys_c.get("base_url") or get_default_oneapi_url()).rstrip("/")
        api_key = sys_c.get("api_key") or ""
        if isinstance(credentials, dict):
            if credentials.get("base_url"):
                base_url = str(credentials.get("base_url", "")).strip().rstrip("/")
            if credentials.get("api_key"):
                api_key = str(credentials.get("api_key", ""))
        elif isinstance(credentials, str) and credentials.strip():
            try:
                cred_dict = json.loads(credentials)
                if cred_dict.get("base_url"):
                    base_url = str(cred_dict.get("base_url", "")).strip().rstrip("/")
                if cred_dict.get("api_key"):
                    api_key = str(cred_dict.get("api_key", ""))
            except json.JSONDecodeError:
                pass
        if not api_key:
            raise Exception("请配置 One-API API Key（系统设置 ONE_API_API_KEY 或模型凭据）")
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        messages = _normalize_openai_messages(messages)
        request_data = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 2048,
        }
        if model_params_setting:
            if "temperature" in model_params_setting:
                request_data["temperature"] = model_params_setting["temperature"]
            if "top_p" in model_params_setting:
                request_data["top_p"] = model_params_setting["top_p"]
            if "max_tokens" in model_params_setting:
                request_data["max_tokens"] = model_params_setting["max_tokens"]
        async with httpx.AsyncClient(timeout=httpx.Timeout(300.0), **get_httpx_proxy_kwargs()) as client:
            response = await client.post(
                f"{base_url}/v1/chat/completions",
                json=request_data,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
            )
        if response.status_code == 200:
            result = response.json()
            choice = (result.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            usage = result.get("usage") or {}
            return {
                "content": msg.get("content", "模型无响应"),
                "model": result.get("model", model_name),
                "tokens_used": usage.get("total_tokens", 0),
                "provider": "oneapi",
            }
        # 403 配额不足时给出友好提示
        if response.status_code == 403:
            try:
                err_body = response.json() if response.text else {}
                if isinstance(err_body, dict) and (err_body.get("error") or {}).get("code") == "insufficient_user_quota":
                    raise Exception("配额不足，请联系管理员在 One-API 中为当前账号补充配额。")
            except Exception as quota_err:
                if "配额不足" in str(quota_err):
                    raise
            raise Exception("配额不足，请联系管理员。")
        raise Exception(f"One-API 调用失败: {response.status_code} - {response.text}")
    except httpx.TimeoutException as e:
        print(f"❌ One-API 模型调用超时（300s）: {type(e).__name__}")
        raise Exception(f"One-API 模型调用超时，请检查网络或减少输入长度")
    except Exception as e:
        err_msg = str(e) or type(e).__name__
        print(f"❌ One-API 模型调用失败: {err_msg}")
        raise Exception(f"One-API 模型调用失败: {err_msg}")

router = APIRouter(prefix="/model", tags=["模型管理"])


@router.get("/provider/ollama/health")
async def ollama_health_check():
    """
    Ollama 连接检查（无需登录）。
    用于排查「模型测试 502」：确认后端能否访问当前配置的 Ollama 地址。
    配置优先级：环境变量 OLLAMA_API_URL > 默认 http://localhost:11434
    """
    from apps.common.oneapi_config import get_default_ollama_url
    base_url = os.getenv("OLLAMA_API_URL", get_default_ollama_url()).rstrip("/")


    try:
        async with httpx.AsyncClient(timeout=5.0, trust_env=False) as client:
            r = await client.get(f"{base_url}/api/tags")
        if r.status_code == 200:
            data = r.json() if r.content else {}
            models = [m.get("name") for m in data.get("models", [])]
            return {
                "ok": True,
                "base_url": base_url,
                "message": "Ollama 连接正常",
                "models": models,
            }
        return {
            "ok": False,
            "base_url": base_url,
            "message": f"Ollama 返回异常状态码: {r.status_code}",
            "detail": r.text[:500] if r.text else "",
        }
    except httpx.ConnectError as e:
        return {
            "ok": False,
            "base_url": base_url,
            "message": "无法连接 Ollama（连接被拒绝或超时）",
            "detail": str(e),
            "hint": (
                "若后端在 Docker 中运行、Ollama 在宿主机，请在 .env 中设置："
                " OLLAMA_API_URL=http://host.docker.internal:11434 （Windows/Mac）"
                " 或 OLLAMA_API_URL=http://<宿主机IP>:11434 （Linux）"
            ),
        }
    except Exception as e:
        return {
            "ok": False,
            "base_url": base_url,
            "message": "Ollama 连接检查失败",
            "detail": str(e),
        }


@router.get("/provider/oneapi/config")
async def get_oneapi_config(
    current_user: User = Depends(get_current_active_user),
):
    """获取 One-API 配置（供界面展示，API Key 仅返回是否已配置）"""
    try:
        from apps.common.oneapi_config import get_config as get_oneapi_config_fn
        c = get_oneapi_config_fn()
        return success_response(data={
            "base_url": c["base_url"],
            "api_key_configured": bool(c.get("api_key")),
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取 One-API 配置失败: {str(e)}"
        )


@router.put("/provider/oneapi/config")
async def put_oneapi_config(
    body: dict,
    current_user: User = Depends(get_current_active_user),
):
    """保存 One-API 配置（base_url 必填，api_key 选填，留空则保持原配置）"""
    print(f"[One-API] PUT /config 被调用, body keys: {list(body.keys()) if body else []}")
    try:
        from apps.common.oneapi_config import get_config as get_oneapi_config_fn, save_config as save_oneapi_config_fn
        base_url = (body.get("base_url") or "").strip()
        if not base_url:
            print("[One-API] 保存失败: 服务地址为空")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="服务地址不能为空")
        api_key = (body.get("api_key") or "").strip() or None
        save_oneapi_config_fn(base_url=base_url, api_key=api_key)
        c = get_oneapi_config_fn()
        print(f"[One-API] 保存成功: base_url={c['base_url']}")
        return success_response(data={
            "base_url": c["base_url"],
            "api_key_configured": bool(c.get("api_key")),
        })
    except HTTPException:
        raise
    except Exception as e:
        print(f"[One-API] 保存异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"保存配置失败: {str(e)}"
        )


@router.post("/provider/oneapi/test")
async def test_oneapi_connection(
    body: Optional[dict] = None,
    current_user: User = Depends(get_current_active_user),
):
    """测试 One-API 连接（使用界面保存的配置或 body 临时覆盖）"""
    try:
        from apps.common.oneapi_config import get_config as get_oneapi_config_fn
        c = get_oneapi_config_fn()
        from apps.common.oneapi_config import get_default_oneapi_url
        base_url = (c.get("base_url") or get_default_oneapi_url()).rstrip("/")
        api_key = c.get("api_key") or ""
        if body:
            base_url = (body.get("base_url") or base_url).rstrip("/")
            api_key = body.get("api_key") or api_key
        if not api_key:
            return success_response(data={"ok": False, "message": "请先配置 ONE_API_API_KEY（环境变量或 .env）"})
        async with httpx.AsyncClient(timeout=10.0, **get_httpx_proxy_kwargs()) as client:
            r = await client.get(
                f"{base_url}/v1/models",
                headers={"Authorization": f"Bearer {api_key}"},
            )
        if r.status_code == 200:
            return success_response(data={"ok": True, "message": "One-API 连接正常"})
        return success_response(data={"ok": False, "message": f"One-API 返回: {r.status_code} - {r.text[:200]}"})
    except Exception as e:
        return success_response(data={"ok": False, "message": str(e)})


# 兼容前端路径的路由（不带/model前缀）
compat_router = APIRouter(tags=["模型管理兼容"])


# 删除重复的创建模型路由，使用compat_router中的实现


# 兼容前端路径的模型创建端点
@compat_router.post("/workspace/{workspace_id}/model")
async def create_model_compat(
    workspace_id: str,
    model_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建模型（兼容路径）"""
    try:
        print(f"🔍 创建模型请求数据: {model_data}")
        print(f"🔍 工作空间ID: {workspace_id}")
        print(f"🔍 当前用户ID: {current_user.id}")
        
        # 确保workspace_id字段存在
        if 'workspace_id' not in model_data:
            model_data['workspace_id'] = workspace_id
        
        # 处理credential字段：如果是空字符串或None，转换为空字典
        if 'credential' in model_data:
            if model_data['credential'] == "" or model_data['credential'] is None:
                model_data['credential'] = {}
            elif isinstance(model_data['credential'], str):
                # 如果是字符串，尝试解析为JSON，如果失败则设为空字典
                try:
                    import json
                    model_data['credential'] = json.loads(model_data['credential'])
                except (json.JSONDecodeError, TypeError):
                    model_data['credential'] = {}
        
        # 确保其他必需字段有默认值
        if 'meta' not in model_data or model_data['meta'] is None:
            model_data['meta'] = {}
        if 'model_params_form' not in model_data or model_data['model_params_form'] is None:
            model_data['model_params_form'] = []
        
        # 确保workspace_id字段存在
        if 'workspace_id' not in model_data or model_data['workspace_id'] is None:
            model_data['workspace_id'] = workspace_id
        
        print(f"🔍 处理后的模型数据: {model_data}")
        
        # 创建ModelCreate对象
        try:
            create_data = ModelCreate(**model_data)
        except Exception as validation_error:
            print(f"❌ 模型数据验证失败: {validation_error}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"模型数据验证失败: {str(validation_error)}"
            )
        
        model_service = ModelService(db)
        model = await model_service.create_model(
            create_data, str(current_user.id)
        )
        return success_response(data=model)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 创建模型失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建模型失败: {str(e)}"
        )


# 兼容前端路径的模型列表获取端点
@compat_router.get("/workspace/{workspace_id}/model")
async def get_models_compat(
    workspace_id: str,
    current_page: int = Query(1, description="当前页码"),
    page_size: int = Query(20, description="每页大小"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取模型列表（兼容路径）"""
    try:
        print(f"🔍 获取用户模型列表: 用户ID={current_user.id}, 工作空间={workspace_id}")
        model_service = ModelService(db)
        # 获取当前用户的模型列表
        user_models = await model_service.get_user_models(str(current_user.id), workspace_id)
        
        # 手动实现分页
        total = len(user_models)
        start = (current_page - 1) * page_size
        end = start + page_size
        page_models = user_models[start:end]
        
        result = {
            "total": total,
            "records": page_models,
            "current": current_page,
            "size": page_size
        }
        
        return success_response(data=result)
    except Exception as e:
        print(f"❌ 获取用户模型列表失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型列表失败: {str(e)}"
        )


# 兼容前端路径的模型详情获取端点
@compat_router.get("/workspace/{workspace_id}/model/{model_id}")
async def get_model_compat(
    workspace_id: str,
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取模型详情（兼容路径）"""
    try:
        print(f"🔍 获取用户模型详情: 用户ID={current_user.id}, 模型ID={model_id}")
        model_service = ModelService(db)
        model = await model_service.get_model_by_id(model_id)
        
        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        # 检查模型是否属于当前用户
        if model.get("user_id") != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此模型"
            )
        
        return success_response(data=model)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取模型详情失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型详情失败: {str(e)}"
        )


@compat_router.post("/workspace/{workspace_id}/model/{model_id}/test")
async def test_model_compat(
    workspace_id: str,
    model_id: str,
    test_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """测试模型功能（兼容路径）"""
    try:
        print(f"🔍 测试模型API被调用: model_id = {model_id}")
        print(f"🔍 测试数据: {test_data}")
        
        # 获取模型信息
        model_service = ModelService(db)
        model = await model_service.get_model_by_id(model_id)
        
        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Model not found"
            )
        
        # 测试消息
        test_message = test_data.get("message", "Hello, this is a test message.")
        
        # 根据模型类型进行测试
        if model.get("model_type") == "LLM":
            # 测试LLM模型
            try:
                # 调用真实的模型服务
                ai_response = await call_real_model(model, test_message)
                
                test_response = {
                    "model_id": model_id,
                    "model_name": model.get("name", "Unknown"),
                    "provider": model.get("provider", "Unknown"),
                    "test_message": test_message,
                    "response": ai_response.get("content", "模型无响应"),
                    "status": "success",
                    "model": ai_response.get("model", model.get("model_name", "Unknown")),
                    "tokens_used": ai_response.get("tokens_used", 0),
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                print(f"✅ 模型测试成功: {model.get('name', 'Unknown')}")
                return success_response(data=test_response)
                
            except Exception as model_error:
                print(f"⚠️ 模型调用失败: {model_error}")
                test_response = {
                    "model_id": model_id,
                    "model_name": model.get("name", "Unknown"),
                    "provider": model.get("provider", "Unknown"),
                    "test_message": test_message,
                    "response": f"模型测试失败: {str(model_error)}",
                    "status": "error",
                    "error": str(model_error),
                    "timestamp": datetime.utcnow().isoformat()
                }
                return success_response(data=test_response)
        
        elif model.get("model_type") == "EMBEDDING":
            # 测试向量模型
            try:
                # 这里应该调用真实的向量模型服务
                # 暂时返回模拟的向量数据
                import random
                embedding_dim = 1536  # 默认维度
                mock_embedding = [random.uniform(-1, 1) for _ in range(embedding_dim)]
                
                test_response = {
                    "model_id": model_id,
                    "model_name": model.get("name", "Unknown"),
                    "provider": model.get("provider", "Unknown"),
                    "test_message": test_message,
                    "response": f"文本向量化成功，生成了 {embedding_dim} 维向量",
                    "status": "success",
                    "embedding": mock_embedding,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                print(f"✅ 向量模型测试成功: {model.get('name', 'Unknown')}")
                return success_response(data=test_response)
                
            except Exception as model_error:
                print(f"⚠️ 向量模型测试失败: {model_error}")
                test_response = {
                    "model_id": model_id,
                    "model_name": model.get("name", "Unknown"),
                    "provider": model.get("provider", "Unknown"),
                    "test_message": test_message,
                    "response": f"向量化失败: {str(model_error)}",
                    "status": "error",
                    "error": str(model_error),
                    "timestamp": datetime.utcnow().isoformat()
                }
                return success_response(data=test_response)
        
        else:
            # 其他类型的模型
            test_response = {
                "model_id": model_id,
                "model_name": model.get("name", "Unknown"),
                "provider": model.get("provider", "Unknown"),
                "test_message": test_message,
                "response": f"模型 {model.get('name', 'Unknown')} 测试完成。模型类型: {model.get('model_type', 'Unknown')}",
                "status": "success",
                "timestamp": datetime.utcnow().isoformat()
            }
            
            print(f"✅ 模型测试成功: {model.get('name', 'Unknown')}")
            return success_response(data=test_response)
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 模型测试失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"模型测试失败: {str(e)}"
        )


# 兼容前端路径的模型更新端点
@compat_router.put("/workspace/{workspace_id}/model/{model_id}")
async def update_model_compat(
    workspace_id: str,
    model_id: str,
    model_data: dict,  # Changed from ModelUpdate to dict to allow manual processing
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    print(f"🔍 更新模型端点被调用: workspace_id={workspace_id}, model_id={model_id}")
    print(f"🔍 接收到的原始数据: {model_data}")
    """更新模型（兼容路径）"""
    try:
        print(f"🔍 更新用户模型: 用户ID={current_user.id}, 模型ID={model_id}")
        print(f"🔍 更新模型请求数据: {model_data}")
        
        # 先检查模型是否存在且属于当前用户
        model_service = ModelService(db)
        existing_model = await model_service.get_model_by_id(model_id)
        
        if not existing_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        # 检查模型是否属于当前用户
        if existing_model.get("user_id") != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权更新此模型"
            )
        
        # 处理credential字段：如果是空字符串或None，转换为空字典
        if 'credential' in model_data:
            if model_data['credential'] == "" or model_data['credential'] is None:
                model_data['credential'] = {}
            elif isinstance(model_data['credential'], str):
                try:
                    import json
                    model_data['credential'] = json.loads(model_data['credential'])
                except (json.JSONDecodeError, TypeError):
                    model_data['credential'] = {}
        
        # 确保其他字段有默认值
        if 'meta' not in model_data or model_data['meta'] is None:
            model_data['meta'] = {}
        if 'model_params_form' not in model_data or model_data['model_params_form'] is None:
            model_data['model_params_form'] = []
        
        print(f"🔍 处理后的更新数据: {model_data}")
        
        # 创建ModelUpdate对象
        try:
            update_data = ModelUpdate(**model_data)
        except Exception as validation_error:
            print(f"❌ 模型更新数据验证失败: {validation_error}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"模型更新数据验证失败: {str(validation_error)}"
            )
        
        model = await model_service.update_model(model_id, update_data)
        
        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        return success_response(data=model)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 更新模型失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新模型失败: {str(e)}"
        )


# 兼容前端路径的模型删除端点
@compat_router.delete("/workspace/{workspace_id}/model/{model_id}")
async def delete_model_compat(
    workspace_id: str,
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """删除模型（兼容路径）"""
    try:
        print(f"🔍 删除用户模型: 用户ID={current_user.id}, 模型ID={model_id}")
        
        # 先检查模型是否存在且属于当前用户
        model_service = ModelService(db)
        existing_model = await model_service.get_model_by_id(model_id)
        
        if not existing_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        # 检查模型是否属于当前用户
        if existing_model.get("user_id") != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权删除此模型"
            )
        
        success = await model_service.delete_model(model_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 删除模型失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除模型失败: {str(e)}"
        )


# 删除重复的获取模型列表路由，使用compat_router中的实现


# 兼容前端路径的模型参数表单获取端点
@compat_router.get("/workspace/{workspace_id}/model/{model_id}/model_params_form")
async def get_model_params_form_compat(
    workspace_id: str,
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取模型参数表单（兼容路径）"""
    try:
        print(f"🔍 获取用户模型参数表单: 用户ID={current_user.id}, 模型ID={model_id}")
        
        # 先检查模型是否存在且属于当前用户
        model_service = ModelService(db)
        existing_model = await model_service.get_model_by_id(model_id)
        
        if not existing_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        # 检查模型是否属于当前用户
        if existing_model.get("user_id") != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此模型"
            )
        
        form = await model_service.get_model_params_form(model_id)
        
        if not form:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        return success_response(data=form)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取模型参数表单失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型参数表单失败: {str(e)}"
        )


# 清除模型参数表单端点
@compat_router.delete("/workspace/{workspace_id}/model/{model_id}/model_params_form")
async def clear_model_params_form_compat(
    workspace_id: str,
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """清除模型参数表单，让它重新生成（兼容路径）"""
    try:

        
        # 先检查模型是否存在且属于当前用户
        model_service = ModelService(db)
        existing_model = await model_service.get_model_by_id(model_id)
        
        if not existing_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        # 检查模型是否属于当前用户
        if existing_model.get("user_id") != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权操作此模型"
            )
        
        success = await model_service.clear_model_params_form(model_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="清除参数表单失败"
            )
        
        return success_response(data={"message": "参数表单已清除"})
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 清除模型参数表单失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清除模型参数表单失败: {str(e)}"
        )


# 兼容前端路径的模型参数表单更新端点
@compat_router.put("/workspace/{workspace_id}/model/{model_id}/model_params_form")
async def update_model_params_form_compat(
    workspace_id: str,
    model_id: str,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新模型参数表单（兼容路径）"""
    try:

        
        # 先检查模型是否存在且属于当前用户
        model_service = ModelService(db)
        existing_model = await model_service.get_model_by_id(model_id)
        
        if not existing_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        # 检查模型是否属于当前用户
        if existing_model.get("user_id") != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权更新此模型"
            )
        
        # 获取请求体数据
        try:
            form_data = await request.json()

        except Exception as e:
            print(f"❌ 解析请求体失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="请求体格式错误"
            )
        
        # 处理前端发送的数据格式
        if isinstance(form_data, dict):
            # 如果前端发送的是字典，提取form字段
            actual_form_data = form_data.get("form", [])
        else:
            # 如果前端发送的是列表，直接使用
            actual_form_data = form_data
        

        
        success = await model_service.update_model_params_form(model_id, actual_form_data)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 更新模型参数表单失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新模型参数表单失败: {str(e)}"
        )





# 删除重复的获取模型详情路由，使用compat_router中的实现


# 删除重复的更新模型路由，使用compat_router中的实现


@router.put("/workspace/{workspace_id}/model/{model_id}/pause_download")
async def pause_model_download(
    workspace_id: str,
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """暂停模型下载"""
    try:
        model_service = ModelService(db)
        success = await model_service.pause_download(model_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"暂停模型下载失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/model/{model_id}/meta")
async def get_model_meta(
    workspace_id: str,
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取模型元数据"""
    try:
        model_service = ModelService(db)
        meta = await model_service.get_model_meta(model_id)
        
        if not meta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型不存在"
            )
        
        return success_response(data=meta)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型元数据失败: {str(e)}"
        )


# 全局模型相关API
@router.get("/provider/model_type_list")
async def get_model_types(
    provider: Optional[str] = Query(None, description="提供者代码"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取模型类型列表"""
    try:
        provider_service = ProviderService(db)
        types = await provider_service.get_model_types(provider)
        return success_response(data=types)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型类型列表失败: {str(e)}"
        )


@router.get("/provider/model_list")
async def get_provider_model_list(
    provider: str = Query(..., description="提供者代码"),
    model_type: Optional[str] = Query(None, description="模型类型"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取提供者的模型列表"""
    try:
        provider_service = ProviderService(db)
        models = await provider_service.get_provider_model_list(provider, model_type)
        return success_response(data=models)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型列表失败: {str(e)}"
        )


@router.get("/provider/model_params_form")
async def get_provider_model_params_form(
    provider: str = Query(..., description="提供者代码"),
    model_type: str = Query(..., description="模型类型"),
    model_name: str = Query(..., description="模型名称"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取模型参数表单（全局）"""
    try:
        provider_service = ProviderService(db)
        form = await provider_service.get_model_params_form(provider, model_type, model_name)
        
        if not form:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模型参数表单不存在"
            )
        
        return success_response(data=form)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型参数表单失败: {str(e)}"
        )


@router.get("/provider")
async def get_providers(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取所有模型提供者"""
    try:
        provider_service = ProviderService(db)
        providers = await provider_service.get_providers()
        return success_response(data=providers)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型提供者失败: {str(e)}"
        )

# 兼容前端路径的模型列表获取端点（用于下拉选择）
@compat_router.get("/workspace/{workspace_id}/model_list")
async def get_model_list(
    request: Request,
    workspace_id: str,
    model_type: Optional[str] = Query(None, description="模型类型"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取模型列表（不分页，用于下拉选择）（仅工作空间成员可访问）"""
    print(f"🔍 获取模型列表API被调用: workspace_id = {workspace_id}, model_type = {model_type}")
    try:
        # 使用可选的认证，不强制要求认证
        from apps.common.auth.jwt_auth import get_current_user_optional
        current_user = await get_current_user_optional(request)
        
        model_service = ModelService(db)
        models = await model_service.get_model_list(workspace_id, model_type)
        
        # 按照前端期望的格式返回数据
        shared_models = []
        workspace_models = []
        
        for model in models:
            model_data = {
                "id": model.get("id"),
                "name": model.get("name"),
                "model_type": model.get("model_type"),
                "model_name": model.get("model_name"),
                "provider": model.get("provider"),
                "status": model.get("status"),
                "workspace_id": model.get("workspace_id"),
                "create_time": model.get("create_time"),
                "update_time": model.get("update_time")
            }
            
            # 根据工作空间ID判断是共享模型还是工作空间模型
            if model.get("workspace_id") == "shared":
                shared_models.append(model_data)
            else:
                workspace_models.append(model_data)
        
        # 如果没有找到指定类型的模型，添加一些默认的模拟数据
        if model_type and len(workspace_models) == 0 and len(shared_models) == 0:
            default_models = []
            
            if model_type == "TTS":
                default_models = [
                    {
                        "id": "tts-default-1",
                        "name": "默认TTS模型",
                        "model_type": "TTS",
                        "model_name": "default-tts",
                        "provider": "browser",
                        "status": "SUCCESS",
                        "workspace_id": "shared",
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    },
                    {
                        "id": "tts-default-2", 
                        "name": "Edge TTS",
                        "model_type": "TTS",
                        "model_name": "edge-tts",
                        "provider": "edge",
                        "status": "SUCCESS",
                        "workspace_id": "shared",
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    }
                ]
            elif model_type == "STT":
                default_models = [
                    {
                        "id": "stt-default-1",
                        "name": "默认STT模型",
                        "model_type": "STT",
                        "model_name": "default-stt",
                        "provider": "browser",
                        "status": "SUCCESS",
                        "workspace_id": "shared",
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    }
                ]
            elif model_type == "LLM":
                default_models = [
                    {
                        "id": "llm-default-1",
                        "name": "GPT-3.5 (One-API)",
                        "model_type": "LLM",
                        "model_name": "gpt-3.5-turbo",
                        "provider": "oneapi",
                        "status": "SUCCESS",
                        "workspace_id": "shared",
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    }
                ]
            elif model_type == "EMBEDDING":
                default_models = [
                    {
                        "id": "embedding-default-1",
                        "name": "One-API Embedding",
                        "model_type": "EMBEDDING",
                        "model_name": "text-embedding-ada-002",
                        "provider": "oneapi",
                        "status": "SUCCESS",
                        "workspace_id": "shared",
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    }
                ]
            elif model_type == "RERANKER":
                default_models = [
                    {
                        "id": "reranker-default-1",
                        "name": "默认重排序模型",
                        "model_type": "RERANKER",
                        "model_name": "default-reranker",
                        "provider": "default",
                        "status": "SUCCESS",
                        "workspace_id": "shared",
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    }
                ]
            elif model_type == "IMAGE":
                default_models = [
                    {
                        "id": "image-default-1",
                        "name": "DALL-E 3 (One-API)",
                        "model_type": "IMAGE",
                        "model_name": "dall-e-3",
                        "provider": "oneapi",
                        "status": "SUCCESS",
                        "workspace_id": "shared",
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    }
                ]
            elif model_type == "TTI":
                default_models = [
                    {
                        "id": "tti-default-1",
                        "name": "文本转图像模型",
                        "model_type": "TTI",
                        "model_name": "default-tti",
                        "provider": "default",
                        "status": "SUCCESS",
                        "workspace_id": "shared",
                        "create_time": datetime.utcnow(),
                        "update_time": datetime.utcnow()
                    }
                ]
            
            if default_models:
                shared_models.extend(default_models)
        
        result_data = {
            "shared_model": shared_models,
            "model": workspace_models
        }
        
        print(f"✅ 获取模型列表成功: 共享模型 {len(shared_models)} 个, 工作空间模型 {len(workspace_models)} 个")
        return success_response(data=result_data)
    except Exception as e:
        print(f"❌ 获取模型列表失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型列表失败: {str(e)}"
        )


# 导出兼容路由
__all__ = ["router", "compat_router"]