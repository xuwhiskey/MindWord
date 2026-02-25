"""飞书集成 — WebSocket(默认) / Webhook 双模式 + 配置管理 + 绑定管理 API"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.feishu.models import FeishuAppConfig, FeishuSendRequest
from apps.feishu.services.feishu_service import (
    parse_event,
    reply_message,
    send_message,
    send_text_message,
    verify_webhook,
    get_bot_open_id,
    clean_mention_text,
)
from apps.feishu.services.feishu_client import check_sdk_available

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/feishu", tags=["飞书集成"])

# ---------------------------------------------------------------------------
# 内存级存储（可扩展为数据库持久化）
# ---------------------------------------------------------------------------
# 飞书应用凭据: app_id -> FeishuAppConfig
_configs: Dict[str, FeishuAppConfig] = {}

# 绑定关系: feishu_app_id -> { "application_id": str, "mode": "ws"|"webhook" }
_bindings: Dict[str, Dict[str, str]] = {}

# 消息去重缓存（LRU，最多 1024 条）
_seen_messages: OrderedDict[str, bool] = OrderedDict()
_SEEN_MAX = 1024


def _dedup(message_id: str) -> bool:
    """返回 True 表示是重复消息。"""
    if message_id in _seen_messages:
        return True
    _seen_messages[message_id] = True
    if len(_seen_messages) > _SEEN_MAX:
        _seen_messages.popitem(last=False)
    return False


# 按 chat_id 串行化消息处理（防止同一聊天的并发工作流导致重复/乱序回复）
_chat_locks: Dict[str, asyncio.Lock] = {}


def _get_chat_lock(chat_id: str) -> asyncio.Lock:
    """获取指定 chat_id 的异步锁（按需创建），确保同一聊天内消息串行处理。"""
    if chat_id not in _chat_locks:
        _chat_locks[chat_id] = asyncio.Lock()
    # 避免内存泄漏：锁数量过多时清理未锁定的过期锁
    if len(_chat_locks) > 500:
        stale = [k for k, v in _chat_locks.items() if not v.locked()]
        for k in stale[:len(stale) // 2]:
            del _chat_locks[k]
    return _chat_locks[chat_id]


# ---------------------------------------------------------------------------
# 数据库依赖
# ---------------------------------------------------------------------------

async def _get_db() -> AsyncSession:
    from apps.common.database.database import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        yield session


# ---------------------------------------------------------------------------
# 工作流触发核心逻辑（Webhook 和 WS 共用）
# ---------------------------------------------------------------------------

async def _trigger_workflow_with_new_session(
    application_id: str,
    event_data: Dict[str, Any],
    config: FeishuAppConfig,
) -> None:
    """创建独立的数据库会话后触发工作流，按 chat_id 串行化处理。"""
    chat_id = event_data.get("chat_id", "")

    async def _run():
        from apps.common.database.database import AsyncSessionLocal
        print(f"🔄 飞书触发: 创建数据库会话, application_id={application_id}, chat_id={chat_id}")
        async with AsyncSessionLocal() as db:
            await _trigger_workflow(db, application_id, event_data, config)

    try:
        if chat_id:
            lock = _get_chat_lock(chat_id)
            async with lock:
                await _run()
        else:
            await _run()
    except Exception as e:
        print(f"❌ 飞书触发: 工作流执行失败: {e}")
        import traceback
        traceback.print_exc()


async def _record_answer_to_memory(
    db: AsyncSession,
    work_flow: Dict[str, Any],
    chat_id: str,
    answer: str,
) -> None:
    """将 AI 的最终回答记录到长期记忆缓冲区（如果工作流包含 memory-node）。"""
    if not chat_id or not answer:
        return

    memory_nodes = [
        n for n in (work_flow or {}).get("nodes", [])
        if n.get("type") == "memory-node"
    ]
    if not memory_nodes:
        return

    memory_node_id = memory_nodes[0].get("id", "")
    if not memory_node_id:
        return

    try:
        from apps.application.services.long_term_memory_service import record_answer_to_buffer
        await record_answer_to_buffer(db, chat_id, memory_node_id, answer)
    except Exception as e:
        print(f"⚠️ 飞书触发: 记录AI回答到长期记忆失败: {e}")


async def _trigger_workflow(
    db: AsyncSession,
    application_id: str,
    event_data: Dict[str, Any],
    config: FeishuAppConfig,
) -> None:
    """执行工作流并将结果回复到飞书。"""
    from apps.application.models.application import Application
    from apps.application.services.workflow_runtime import (
        WorkflowGraphResult,
        execute_workflow_graph,
        build_tool_mapping_for_workflow,
    )

    try:
        app_uuid = uuid.UUID(application_id)
    except Exception:
        print(f"❌ 飞书触发: application_id 格式无效: {application_id}")
        return

    result = await db.execute(select(Application).where(Application.id == app_uuid))
    application = result.scalar_one_or_none()
    if not application:
        print(f"❌ 飞书触发: 未找到应用 {application_id}")
        return

    app_dict = application.__dict__ if hasattr(application, "__dict__") else dict(application)
    app_type = app_dict.get("type")
    print(f"📋 飞书触发: 应用类型={app_type}, application_id={application_id}")

    if app_type != "WORK_FLOW":
        print(f"⚠️ 飞书触发: 应用 {application_id} 不是工作流类型({app_type}), 跳过")
        return

    work_flow = app_dict.get("work_flow") or {}
    if not work_flow.get("nodes"):
        print(f"⚠️ 飞书触发: 应用 {application_id} 工作流无节点")
        return

    # 检查工作流是否包含 feishu-send-node（如果有，则由该节点自行发送，不需要自动回复）
    has_feishu_send = any(
        n.get("type") == "feishu-send-node"
        for n in work_flow.get("nodes", [])
    )

    message_content = event_data.get("message_content", "")
    workspace_id = str(app_dict.get("workspace_id", "default"))

    # 清理消息中的 @_user_N 占位符，得到干净的用户输入
    mentions = event_data.get("mentions", [])
    if mentions:
        message_content = clean_mention_text(message_content, mentions)

    # 从 feishu-receive-node 的配置中检查过滤条件
    feishu_receive_nodes = [
        n for n in work_flow.get("nodes", [])
        if n.get("type") == "feishu-receive-node"
    ]
    if feishu_receive_nodes:
        receive_nd = (feishu_receive_nodes[0].get("properties") or {}).get("node_data") or {}

        # require_at 过滤：如果要求 @机器人，则检查 mentions 中是否包含本机器人
        require_at = receive_nd.get("require_at", False)
        if require_at:
            mentions = event_data.get("mentions", [])
            bot_open_id = get_bot_open_id(config)
            if bot_open_id:
                # 精确匹配：检查 mentions 中是否有机器人的 open_id
                bot_mentioned = any(
                    m.get("open_id") == bot_open_id
                    for m in mentions
                )
                if not bot_mentioned:
                    print(f"ℹ️ 飞书触发: 消息未@机器人(bot_open_id={bot_open_id}), mentions={[m.get('name') for m in mentions]}，跳过处理")
                    return
            else:
                # 无法获取机器人 open_id，降级为检查 mentions 是否非空
                if not mentions:
                    print(f"ℹ️ 飞书触发: 消息无@mention(require_at=True, 无法获取bot_open_id)，跳过处理")
                    return

        # chat_type_filter 过滤
        chat_type_filter = receive_nd.get("chat_type_filter", "all")
        msg_chat_type = event_data.get("chat_type", "")
        if chat_type_filter != "all" and msg_chat_type and msg_chat_type != chat_type_filter:
            print(f"ℹ️ 飞书触发: 聊天类型不匹配(filter={chat_type_filter}, actual={msg_chat_type})，跳过处理")
            return

    # 构建 base_context，注入飞书事件数据
    base_ctx: Dict[str, Any] = {
        "workspace_id": workspace_id,
        "_user_id": event_data.get("sender_id", ""),
        "_feishu_message_content": message_content,
        "_feishu_sender_id": event_data.get("sender_id", ""),
        "_feishu_sender_name": event_data.get("sender_name", ""),
        "_feishu_chat_id": event_data.get("chat_id", ""),
        "_feishu_message_id": event_data.get("message_id", ""),
        "_feishu_chat_type": event_data.get("chat_type", ""),
    }

    # 拉取飞书聊天历史作为对话上下文
    history_context = None
    chat_id_for_history = event_data.get("chat_id", "")
    if chat_id_for_history:
        try:
            from apps.feishu.services.feishu_service import get_chat_history
            # 从 feishu-receive-node 配置读取历史条数，默认 10
            history_count = 10
            if feishu_receive_nodes:
                receive_nd_cfg = (feishu_receive_nodes[0].get("properties") or {}).get("node_data") or {}
                # 注意：不能用 or 链，因为 0 是合法值（表示不拉历史）但 0 是 falsy
                raw_count = receive_nd_cfg.get("history_count")
                if raw_count is None:
                    raw_count = receive_nd_cfg.get("historyCount")
                if raw_count is None:
                    raw_count = receive_nd_cfg.get("history_message_count")
                if raw_count is None:
                    raw_count = 10
                try:
                    history_count = int(raw_count)
                    history_count = max(0, min(history_count, 50))
                except (ValueError, TypeError):
                    history_count = 10
            print(f"📜 飞书触发: 历史消息条数配置 history_count={history_count}")
            if history_count > 0:
                history_context = await get_chat_history(
                    config, chat_id_for_history, count=history_count,
                    exclude_message_id=event_data.get("message_id", ""),
                )
                if history_context:
                    print(f"📜 飞书触发: 获取到 {len(history_context.splitlines())} 条历史消息, 总长度={len(history_context)}")
                else:
                    print(f"⚠️ 飞书触发: get_chat_history 返回空字符串，请检查飞书应用 im:message 权限")
            else:
                print(f"📜 飞书触发: history_count=0，跳过历史消息拉取")
        except Exception as e:
            print(f"⚠️ 飞书触发: 获取聊天历史失败: {e}")

    # 构建工具映射
    tool_mapping = build_tool_mapping_for_workflow(db, work_flow, workspace_id)

    # 知识库服务
    knowledge_service = None
    try:
        from apps.knowledge.services.knowledge_service import KnowledgeService
        knowledge_service = KnowledgeService(db)
    except Exception:
        pass

    # 执行工作流图
    try:
        print(f"▶️ 飞书触发: 开始执行工作流, question={message_content[:100]}")
        print(f"▶️ 飞书触发: history_context={'有(' + str(len(history_context)) + '字符)' if history_context else '无'}, chat_id={event_data.get('chat_id')}")
        graph_result = await execute_workflow_graph(
            db,
            work_flow,
            question=message_content,
            chat_id=event_data.get("chat_id"),
            history_context=history_context,
            base_context=base_ctx,
            knowledge_service=knowledge_service,
            tool_mapping=tool_mapping,
        )
    except Exception as e:
        print(f"❌ 飞书触发: 工作流执行异常: {e}")
        import traceback
        traceback.print_exc()
        await send_text_message(
            config,
            event_data.get("chat_id", ""),
            f"工作流执行异常: {e}",
        )
        return

    if not graph_result:
        print("⚠️ 飞书触发: 工作流返回 None")
        return

    # 处理结果
    print(f"✅ 飞书触发: 工作流完成, finished={graph_result.finished}, has_reply={bool(graph_result.reply_content)}, error={graph_result.orchestration_error}, has_feishu_send={has_feishu_send}")

    # 将 AI 的最终回答记录到长期记忆（在任何 return 之前执行）
    # 多来源获取回答：1) reply_content  2) context 中最后一个 .answer
    final_answer = ""
    if graph_result.reply_content and not graph_result.orchestration_error:
        final_answer = graph_result.reply_content
    if not final_answer and graph_result.context:
        # 从 context 中查找最后一个有内容的 .answer（通常是 AI对话节点的输出）
        for key in graph_result.context:
            if key.endswith(".answer") and graph_result.context[key]:
                val = str(graph_result.context[key])
                if not val.startswith("AI 调用失败"):
                    final_answer = val
    if final_answer:
        print(f"📝 飞书触发: 记录回答到长期记忆, 来源={'reply_content' if graph_result.reply_content else 'context'}, 长度={len(final_answer)}")
        await _record_answer_to_memory(
            db, work_flow, event_data.get("chat_id", ""), final_answer,
        )
    else:
        print(f"⚠️ 飞书触发: 无法获取最终回答，跳过记忆记录 (reply_content={bool(graph_result.reply_content)}, error={bool(graph_result.orchestration_error)})")

    if graph_result.orchestration_error:
        await send_text_message(
            config,
            event_data.get("chat_id", ""),
            f"工作流错误: {graph_result.orchestration_error}",
        )
        return

    # 工作流包含 feishu-send-node 时，由该节点自行发送，不再自动回复
    if has_feishu_send:
        print("ℹ️ 飞书触发: 工作流包含飞书发送节点，跳过自动回复")
        return

    if graph_result.finished and graph_result.reply_content:
        feishu_message_id = event_data.get("message_id", "")
        if feishu_message_id:
            await reply_message(
                config,
                feishu_message_id,
                "text",
                json.dumps({"text": graph_result.reply_content}),
            )
        else:
            await send_text_message(
                config,
                event_data.get("chat_id", ""),
                graph_result.reply_content,
            )
        return

    print("ℹ️ 飞书触发: 工作流执行完毕但未产生回复")


# ---------------------------------------------------------------------------
# WebSocket 消息回调（从 feishu_ws 的 SDK 线程桥接过来）
# ---------------------------------------------------------------------------

async def _on_ws_message(app_id: str, app_secret: str, event_data: Dict[str, Any]) -> None:
    """WS 收到消息后的处理入口。"""
    print(f"📬 飞书WS回调: 进入 _on_ws_message, app_id={app_id}, event_data keys={list(event_data.keys())}")

    message_id = event_data.get("message_id", "")
    if _dedup(message_id):
        print(f"⚠️ 飞书WS回调: 重复消息, message_id={message_id}, 跳过")
        return

    binding = _bindings.get(app_id)
    if not binding:
        print(f"⚠️ 飞书WS回调: app_id={app_id} 未绑定应用, 当前绑定={list(_bindings.keys())}")
        return

    application_id = binding.get("application_id", "")
    config = _configs.get(app_id)
    if not config:
        # 从绑定时缓存的 secret 创建临时 config
        config = FeishuAppConfig(app_id=app_id, app_secret=app_secret)

    print(f"🚀 飞书WS回调: 触发工作流, application_id={application_id}, content={event_data.get('message_content', '')[:100]}")
    await _trigger_workflow_with_new_session(application_id, event_data, config)


# ---------------------------------------------------------------------------
# WebSocket 管理辅助
# ---------------------------------------------------------------------------

def _start_ws_for_binding(app_id: str, config: FeishuAppConfig) -> bool:
    """为指定绑定启动 WS 客户端。"""
    from apps.feishu.services.feishu_ws import start_ws_client

    return start_ws_client(
        app_id=config.app_id,
        app_secret=config.app_secret,
        on_message=_on_ws_message,
        encrypt_key=config.encrypt_key or "",
        verification_token=config.verification_token or "",
    )


def _stop_ws_for_binding(app_id: str) -> bool:
    """停止指定绑定的 WS 客户端。"""
    from apps.feishu.services.feishu_ws import stop_ws_client
    return stop_ws_client(app_id)


# ---------------------------------------------------------------------------
# Webhook 回调入口
# ---------------------------------------------------------------------------

@router.post("/webhook/{app_id}")
async def feishu_webhook(
    app_id: str,
    request: Request,
    db: AsyncSession = Depends(_get_db),
):
    """接收飞书推送的事件回调（Webhook 模式）。"""
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "Invalid JSON"})

    # 1. URL Verification
    if body.get("type") == "url_verification":
        return {"challenge": body.get("challenge", "")}

    # 2. 签名验证
    config = _configs.get(app_id)
    if config and config.encrypt_key:
        timestamp = request.headers.get("X-Lark-Request-Timestamp", "")
        nonce = request.headers.get("X-Lark-Request-Nonce", "")
        signature = request.headers.get("X-Lark-Signature", "")
        raw_body = (await request.body()).decode("utf-8")
        if not verify_webhook(config.encrypt_key, timestamp, nonce, raw_body, signature):
            return JSONResponse(status_code=403, content={"error": "Signature mismatch"})

    # 3. 解析事件
    event_data = parse_event(body)
    event_type = event_data.get("event_type", "")
    if event_type != "im.message.receive_v1":
        return {"code": 0, "msg": "ignored"}

    # 4. 消息去重
    message_id = event_data.get("message_id", "")
    if _dedup(message_id):
        return {"code": 0, "msg": "duplicate"}

    logger.info(
        "飞书Webhook消息: app_id=%s sender=%s chat=%s content=%s",
        app_id,
        event_data.get("sender_id"),
        event_data.get("chat_id"),
        event_data.get("message_content", "")[:100],
    )

    # 5. 查找绑定
    binding = _bindings.get(app_id)
    if not binding:
        return {"code": 0, "msg": "no_binding"}

    application_id = binding.get("application_id", "")
    if not config:
        return {"code": 0, "msg": "no_config"}

    asyncio.create_task(
        _trigger_workflow_with_new_session(application_id, event_data, config)
    )

    return {"code": 0, "msg": "ok"}


# ---------------------------------------------------------------------------
# 配置管理
# ---------------------------------------------------------------------------

@router.get("/config")
async def list_configs():
    """获取已保存的飞书配置列表。"""
    result = []
    for aid, cfg in _configs.items():
        binding = _bindings.get(aid)
        result.append({
            "app_id": cfg.app_id,
            "has_secret": bool(cfg.app_secret),
            "has_encrypt_key": bool(cfg.encrypt_key),
            "has_verification_token": bool(cfg.verification_token),
            "bound_application_id": binding.get("application_id") if binding else None,
            "mode": binding.get("mode", "ws") if binding else None,
        })
    return {"code": 0, "data": result}


@router.post("/config")
async def save_config(config: FeishuAppConfig):
    """保存飞书应用配置。"""
    _configs[config.app_id] = config
    return {"code": 0, "msg": "ok"}


@router.delete("/config/{app_id}")
async def delete_config(app_id: str):
    """删除配置，同时停止 WS 连接。"""
    removed = _configs.pop(app_id, None)
    if _bindings.get(app_id, {}).get("mode") == "ws":
        _stop_ws_for_binding(app_id)
    _bindings.pop(app_id, None)
    return {"code": 0, "msg": "ok" if removed else "not_found"}


@router.post("/config/test")
async def test_config(config: FeishuAppConfig):
    """测试飞书应用凭据是否有效。"""
    if not check_sdk_available():
        return JSONResponse(
            status_code=500,
            content={"code": 1, "msg": "lark-oapi SDK 未安装，请执行: pip install lark-oapi"},
        )

    try:
        from apps.feishu.services.feishu_client import get_client
        client = get_client(config.app_id, config.app_secret)
        import lark_oapi as lark
        from lark_oapi.api.auth.v3 import (
            InternalTenantAccessTokenRequest,
            InternalTenantAccessTokenRequestBody,
        )
        req = (
            InternalTenantAccessTokenRequest.builder()
            .request_body(
                InternalTenantAccessTokenRequestBody.builder()
                .app_id(config.app_id)
                .app_secret(config.app_secret)
                .build()
            )
            .build()
        )
        resp = client.auth.v3.tenant_access_token.internal(req)
        if resp.success():
            return {"code": 0, "msg": "连接成功"}
        return {"code": 1, "msg": f"连接失败: {resp.msg}"}
    except Exception as e:
        return {"code": 1, "msg": f"连接异常: {e}"}


# ---------------------------------------------------------------------------
# 绑定管理：飞书 app_id ↔ MindWord 应用
# ---------------------------------------------------------------------------

class BindingRequest(BaseModel):
    app_id: str                      # 飞书应用 App ID
    application_id: str              # MindWord 应用 UUID
    mode: str = "ws"                 # "ws" (默认, WebSocket长连接) | "webhook"


@router.post("/bind")
async def bind_application(req: BindingRequest):
    """
    将飞书应用绑定到 MindWord 工作流应用。

    mode:
      - "ws" (默认): 使用 WebSocket 长连接，自动连接飞书云。不需要公网 IP。
      - "webhook": 使用 HTTP 回调，需要配置公网可达的 Webhook URL。
    """
    # 先停止旧的 WS（如果有）
    old_binding = _bindings.get(req.app_id)
    if old_binding and old_binding.get("mode") == "ws":
        _stop_ws_for_binding(req.app_id)

    _bindings[req.app_id] = {
        "application_id": req.application_id,
        "mode": req.mode,
    }

    # 若为 WS 模式，立即启动长连接
    ws_started = False
    if req.mode == "ws":
        config = _configs.get(req.app_id)
        if not config:
            return JSONResponse(
                status_code=400,
                content={
                    "code": 1,
                    "msg": f"请先调用 POST /feishu/config 保存 app_id={req.app_id} 的凭据",
                },
            )
        ws_started = _start_ws_for_binding(req.app_id, config)

    return {
        "code": 0,
        "msg": "ok",
        "binding": {
            "app_id": req.app_id,
            "application_id": req.application_id,
            "mode": req.mode,
            "ws_started": ws_started if req.mode == "ws" else None,
        },
    }


@router.delete("/bind/{app_id}")
async def unbind_application(app_id: str):
    """解除飞书应用绑定，同时停止 WS 连接。"""
    old = _bindings.pop(app_id, None)
    if old and old.get("mode") == "ws":
        _stop_ws_for_binding(app_id)
    return {"code": 0, "msg": "ok" if old else "not_found"}


@router.get("/bindAll")
async def list_bindings():
    """获取所有绑定关系。"""
    from apps.feishu.services.feishu_ws import is_ws_running

    return {
        "code": 0,
        "data": [
            {
                "app_id": aid,
                "application_id": info.get("application_id"),
                "mode": info.get("mode", "ws"),
                "ws_connected": is_ws_running(aid) if info.get("mode") == "ws" else None,
            }
            for aid, info in _bindings.items()
        ],
    }


# ---------------------------------------------------------------------------
# WebSocket 连接管理
# ---------------------------------------------------------------------------

@router.get("/ws/status")
async def ws_status():
    """查看所有 WS 客户端的连接状态。"""
    from apps.feishu.services.feishu_ws import get_ws_status
    return {"code": 0, "data": get_ws_status()}


@router.post("/ws/start/{app_id}")
async def ws_start(app_id: str):
    """手动启动指定 app_id 的 WS 长连接。"""
    config = _configs.get(app_id)
    if not config:
        return JSONResponse(
            status_code=400,
            content={"code": 1, "msg": f"未找到 app_id={app_id} 的配置"},
        )

    from apps.feishu.services.feishu_ws import is_ws_running
    if is_ws_running(app_id):
        return {"code": 0, "msg": "already_running"}

    ok = _start_ws_for_binding(app_id, config)
    return {"code": 0 if ok else 1, "msg": "started" if ok else "start_failed"}


@router.post("/ws/stop/{app_id}")
async def ws_stop(app_id: str):
    """手动停止指定 app_id 的 WS 长连接。"""
    ok = _stop_ws_for_binding(app_id)
    return {"code": 0, "msg": "stopped" if ok else "not_running"}


# ---------------------------------------------------------------------------
# 调试用：直接发送消息
# ---------------------------------------------------------------------------

@router.post("/send")
async def send_msg(req: FeishuSendRequest, app_id: str = ""):
    """直接发送消息（调试用）。"""
    config = _configs.get(app_id or req.receive_id)
    if not config and _configs:
        config = next(iter(_configs.values()))
    if not config:
        return JSONResponse(status_code=400, content={"code": 1, "msg": "未找到飞书配置"})
    result = await send_message(config, req.receive_id, req.receive_id_type, req.msg_type, req.content)
    return result


# ---------------------------------------------------------------------------
# 配置文件加载（启动时自动执行）
# ---------------------------------------------------------------------------

# 配置文件路径: config/feishu_config.json (相对于项目根目录)
_CONFIG_FILE = Path(__file__).resolve().parent.parent.parent / "config" / "feishu_config.json"


def _load_config_file() -> Dict[str, Any]:
    """读取 config/feishu_config.json。"""
    if not _CONFIG_FILE.exists():
        return {}
    try:
        with open(_CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("读取飞书配置文件失败: %s", e)
        return {}


def _save_config_file(data: Dict[str, Any]) -> None:
    """写回 config/feishu_config.json。"""
    try:
        _CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error("写入飞书配置文件失败: %s", e)


async def startup_from_config() -> None:
    """
    从 config/feishu_config.json 加载飞书应用配置并自动启动连接。
    在 main.py lifespan 中调用。
    """
    # 在 async 上下文中显式捕获主事件循环（WS 线程回调需要它来桥接 asyncio）
    try:
        from apps.feishu.services.feishu_ws import set_main_loop
        set_main_loop(asyncio.get_running_loop())
    except Exception as e:
        print(f"⚠️ 飞书启动: 捕获主事件循环失败: {e}")

    file_data = _load_config_file()

    if not file_data.get("enabled", False):
        print("ℹ️ 飞书集成: 配置文件未启用 (enabled=false), 跳过")
        return

    apps = file_data.get("apps") or []
    started_count = 0

    for app_cfg in apps:
        app_id = app_cfg.get("app_id", "").strip()
        app_secret = app_cfg.get("app_secret", "").strip()
        application_id = app_cfg.get("application_id", "").strip()

        if not app_id or not app_secret:
            continue

        mode = app_cfg.get("mode", "ws").strip()
        encrypt_key = app_cfg.get("encrypt_key", "").strip()
        verification_token = app_cfg.get("verification_token", "").strip()

        # 注册凭据
        config = FeishuAppConfig(
            app_id=app_id,
            app_secret=app_secret,
            encrypt_key=encrypt_key or None,
            verification_token=verification_token or None,
        )
        _configs[app_id] = config

        # 注册绑定
        if application_id:
            _bindings[app_id] = {
                "application_id": application_id,
                "mode": mode,
            }

            # WS 模式自动启动长连接
            if mode == "ws":
                ok = _start_ws_for_binding(app_id, config)
                if ok:
                    started_count += 1
                    print(f"  ✅ app_id={app_id} → application={application_id} [WS已连接]")
                else:
                    print(f"  ❌ app_id={app_id} WS连接失败")
            else:
                print(f"  ℹ️ app_id={app_id} → application={application_id} [Webhook模式]")
        else:
            print(f"  ℹ️ app_id={app_id} 凭据已加载（未绑定应用）")

    if started_count > 0:
        print(f"✅ 飞书集成: {started_count} 个应用已通过 WebSocket 连接")
    elif apps:
        print("ℹ️  飞书集成: 配置已加载，但无 WS 连接启动（请检查 application_id 是否已填写）")


@router.get("/config/file")
async def get_config_file():
    """获取配置文件内容（隐藏 secret）。"""
    data = _load_config_file()
    # 脱敏
    for app_cfg in data.get("apps", []):
        if app_cfg.get("app_secret"):
            app_cfg["app_secret"] = "***"
        if app_cfg.get("encrypt_key"):
            app_cfg["encrypt_key"] = "***"
    return {"code": 0, "data": data, "path": str(_CONFIG_FILE)}


@router.put("/config/file")
async def update_config_file(request: Request):
    """
    更新配置文件并重新加载。
    Body: 完整的 feishu_config.json 内容。
    """
    try:
        new_data = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"code": 1, "msg": "Invalid JSON"})

    _save_config_file(new_data)

    # 停止所有现有 WS 连接
    from apps.feishu.services.feishu_ws import stop_all_ws_clients
    stop_all_ws_clients()
    _configs.clear()
    _bindings.clear()

    # 重新加载
    await startup_from_config()

    return {"code": 0, "msg": "配置已更新并重新加载"}

