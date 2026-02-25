"""飞书 WebSocket 长连接客户端管理器

使用 lark-oapi SDK 的 lark.ws.Client 建立与飞书云的 WebSocket 长连接，
作为消息接收的默认方式（不需要公网 IP / Webhook 配置）。

每个飞书应用 (app_id) 对应一个独立的 WS 客户端线程。
收到消息后通过 asyncio.run_coroutine_threadsafe 桥接到主事件循环触发工作流。
"""

from __future__ import annotations

import asyncio
import json
import logging
import threading
import traceback
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)

try:
    import lark_oapi as lark

    HAS_LARK = True
except ImportError:
    HAS_LARK = False
    lark = None  # type: ignore[assignment]

# ---------------------------------------------------------------------------
# 全局状态
# ---------------------------------------------------------------------------

# app_id → { "thread": Thread, "client": lark.ws.Client, "running": bool }
_ws_clients: Dict[str, Dict[str, Any]] = {}

# 主事件循环引用 — 必须在 async 上下文中通过 set_main_loop() 设置
_main_loop: Optional[asyncio.AbstractEventLoop] = None


def set_main_loop(loop: asyncio.AbstractEventLoop) -> None:
    """由调用方在 async 上下文中显式设置主事件循环。"""
    global _main_loop
    _main_loop = loop
    print(f"🔗 飞书WS: 主事件循环已捕获 loop={loop}")


# ---------------------------------------------------------------------------
# 从 SDK 类型对象中提取 event_data（防御性解析）
# ---------------------------------------------------------------------------

def _extract_mentions(mentions_raw: Any) -> list:
    """从 SDK mentions 对象列表中提取 mention 信息。"""
    if not mentions_raw:
        return []
    result = []
    for m in mentions_raw:
        info: Dict[str, str] = {
            "key": getattr(m, "key", "") or "",
            "name": getattr(m, "name", "") or "",
        }
        # id 可能是 UserId 对象
        m_id = getattr(m, "id", None)
        if m_id:
            info["open_id"] = getattr(m_id, "open_id", "") or ""
            info["user_id"] = getattr(m_id, "user_id", "") or ""
        result.append(info)
    return result


def _extract_event_data_from_p2(data: Any) -> Dict[str, Any]:
    """
    将 lark-oapi 的 P2ImMessageReceiveV1 类型对象转换为 dict。
    先尝试结构化访问，失败则尝试 JSON 序列化。
    """
    try:
        event = data.event
        message = event.message
        sender = event.sender

        # 消息内容
        raw_content = getattr(message, "content", "{}") or "{}"
        try:
            content_obj = json.loads(raw_content)
            text = content_obj.get("text", raw_content)
        except (json.JSONDecodeError, TypeError):
            text = raw_content

        # sender_id 对象
        sender_id_obj = getattr(sender, "sender_id", None)

        # mentions 列表
        mentions = _extract_mentions(getattr(message, "mentions", None))

        return {
            "event_type": "im.message.receive_v1",
            "message_content": text,
            "sender_id": getattr(sender_id_obj, "open_id", "") if sender_id_obj else "",
            "sender_name": getattr(sender_id_obj, "name", "") if sender_id_obj else "",
            "chat_id": getattr(message, "chat_id", ""),
            "message_id": getattr(message, "message_id", ""),
            "chat_type": getattr(message, "chat_type", ""),
            "message_type": getattr(message, "message_type", ""),
            "mentions": mentions,
        }
    except Exception as e:
        print(f"❌ 飞书WS: 解析 P2 事件失败: {e}")
        traceback.print_exc()
        # 兜底：尝试 SDK 的 JSON 序列化
        try:
            raw = lark.JSON.marshal(data)
            print(f"📦 飞书WS: 原始事件数据: {raw[:500]}")
            parsed = json.loads(raw)
            event = parsed.get("event", {})
            message = event.get("message", {})
            sender = event.get("sender", {})
            sender_id_obj = sender.get("sender_id", {})
            raw_content = message.get("content", "{}")
            try:
                text = json.loads(raw_content).get("text", raw_content)
            except Exception:
                text = raw_content
            # mentions (JSON 兜底)
            mentions_raw = message.get("mentions") or []
            mentions = []
            for m in mentions_raw:
                m_info = {"key": m.get("key", ""), "name": m.get("name", "")}
                m_id = m.get("id") or {}
                if isinstance(m_id, dict):
                    m_info["open_id"] = m_id.get("open_id", "")
                    m_info["user_id"] = m_id.get("user_id", "")
                mentions.append(m_info)
            return {
                "event_type": "im.message.receive_v1",
                "message_content": text,
                "sender_id": sender_id_obj.get("open_id", ""),
                "sender_name": sender_id_obj.get("name", ""),
                "chat_id": message.get("chat_id", ""),
                "message_id": message.get("message_id", ""),
                "chat_type": message.get("chat_type", ""),
                "message_type": message.get("message_type", ""),
                "mentions": mentions,
            }
        except Exception as e2:
            print(f"❌ 飞书WS: JSON 兜底解析也失败: {e2}")
            return {}


# ---------------------------------------------------------------------------
# WS 消息处理回调（在 SDK 线程中执行）
# ---------------------------------------------------------------------------

def _make_message_handler(
    app_id: str,
    app_secret: str,
    on_message: Callable[[str, str, Dict[str, Any]], Any],
):
    """
    创建消息回调函数。
    on_message(app_id, app_secret, event_data) 将在主事件循环中异步执行。
    """

    def _handle_p2_message(data: Any) -> None:
        print(f"📨 飞书WS: 收到消息事件! app_id={app_id}")

        event_data = _extract_event_data_from_p2(data)
        if not event_data:
            print("⚠️ 飞书WS: 事件解析结果为空，跳过")
            return

        print(
            f"📨 飞书WS消息: sender={event_data.get('sender_id')} "
            f"chat={event_data.get('chat_id')} "
            f"content={event_data.get('message_content', '')[:100]}"
        )

        # 桥接到主 asyncio 事件循环
        if _main_loop is None or _main_loop.is_closed():
            print("❌ 飞书WS: 主事件循环不可用，无法触发工作流!")
            return

        future = asyncio.run_coroutine_threadsafe(
            _async_on_message(app_id, app_secret, event_data, on_message),
            _main_loop,
        )
        # 非阻塞：使用回调处理异常，避免阻塞 SDK 线程导致消息重投递
        def _on_done(f: Any) -> None:
            try:
                f.result()
            except Exception as e:
                print(f"❌ 飞书WS: 工作流触发异常: {e}")
                traceback.print_exc()

        future.add_done_callback(_on_done)

    return _handle_p2_message


def _make_customized_handler(
    app_id: str,
    app_secret: str,
    on_message: Callable[[str, str, Dict[str, Any]], Any],
):
    """v1.0 事件兜底处理器。"""

    def _handle_custom(data: Any) -> None:
        print(f"📨 飞书WS: 收到 v1.0 自定义事件! app_id={app_id}")
        try:
            raw = lark.JSON.marshal(data)
            print(f"📦 飞书WS v1.0 原始数据: {raw[:500]}")
        except Exception:
            print(f"📦 飞书WS v1.0 data type: {type(data)}")

    return _handle_custom


async def _async_on_message(
    app_id: str,
    app_secret: str,
    event_data: Dict[str, Any],
    on_message: Callable,
):
    """在主事件循环中调用 on_message。"""
    try:
        await on_message(app_id, app_secret, event_data)
    except Exception as e:
        print(f"❌ 飞书WS: on_message 回调异常: {e}")
        traceback.print_exc()


# ---------------------------------------------------------------------------
# 启动 / 停止 WS 客户端
# ---------------------------------------------------------------------------

def start_ws_client(
    app_id: str,
    app_secret: str,
    on_message: Callable[[str, str, Dict[str, Any]], Any],
    encrypt_key: str = "",
    verification_token: str = "",
) -> bool:
    """
    启动一个飞书 WebSocket 长连接客户端。

    参数:
        app_id: 飞书应用 App ID
        app_secret: 飞书应用 App Secret
        on_message: 异步回调 async def (app_id, app_secret, event_data) -> None
        encrypt_key: 可选的加密密钥
        verification_token: 可选的验证 token

    返回 True 表示线程启动成功。
    """
    if not HAS_LARK:
        print("❌ 飞书WS: lark-oapi SDK 未安装")
        return False

    # 检查 lark.ws 模块是否存在
    if not hasattr(lark, "ws"):
        print("❌ 飞书WS: lark-oapi 版本不支持 WebSocket (缺少 lark.ws 模块)")
        print("   请升级: pip install --upgrade lark-oapi")
        return False

    if app_id in _ws_clients and _ws_clients[app_id].get("running"):
        thread = _ws_clients[app_id].get("thread")
        if thread and thread.is_alive():
            print(f"ℹ️  飞书WS: app_id={app_id} 已在运行")
            return True

    if _main_loop is None:
        print("⚠️  飞书WS: 主事件循环未设置，尝试获取...")
        try:
            set_main_loop(asyncio.get_running_loop())
        except RuntimeError:
            try:
                set_main_loop(asyncio.get_event_loop())
            except Exception:
                print("❌ 飞书WS: 无法获取事件循环")
                return False

    handler = _make_message_handler(app_id, app_secret, on_message)
    custom_handler = _make_customized_handler(app_id, app_secret, on_message)

    # 同时注册 v2.0 和 v1.0 事件处理器
    event_handler = (
        lark.EventDispatcherHandler.builder(encrypt_key, verification_token)
        .register_p2_im_message_receive_v1(handler)
        .register_p1_customized_event("message", custom_handler)
        .build()
    )

    ws_client = lark.ws.Client(
        app_id,
        app_secret,
        event_handler=event_handler,
        log_level=lark.LogLevel.DEBUG,  # DEBUG 级别：看到连接/心跳/消息的全部日志
    )

    def _run():
        try:
            print(f"🔌 飞书WS: 正在连接飞书云... app_id={app_id}")
            ws_client.start()
        except Exception as e:
            print(f"❌ 飞书WS: 客户端异常退出 app_id={app_id} error={e}")
            traceback.print_exc()
        finally:
            if app_id in _ws_clients:
                _ws_clients[app_id]["running"] = False
            print(f"🔌 飞书WS: 线程结束 app_id={app_id}")

    thread = threading.Thread(
        target=_run,
        name=f"feishu-ws-{app_id}",
        daemon=True,
    )
    thread.start()

    _ws_clients[app_id] = {
        "thread": thread,
        "client": ws_client,
        "running": True,
    }

    print(f"✅ 飞书WS: 客户端线程已启动 app_id={app_id}")
    return True


def stop_ws_client(app_id: str) -> bool:
    """停止指定 app_id 的 WS 客户端。"""
    info = _ws_clients.pop(app_id, None)
    if not info:
        return False

    info["running"] = False
    print(f"🔌 飞书WS: 客户端已停止 app_id={app_id}")
    return True


def stop_all_ws_clients():
    """停止所有 WS 客户端（用于应用关闭时清理）。"""
    for app_id in list(_ws_clients.keys()):
        stop_ws_client(app_id)
    print("🔌 飞书WS: 已停止全部客户端")


def get_ws_status() -> Dict[str, Any]:
    """获取所有 WS 客户端的运行状态。"""
    return {
        app_id: {
            "running": info.get("running", False),
            "thread_alive": info.get("thread", None) is not None
            and info["thread"].is_alive(),
        }
        for app_id, info in _ws_clients.items()
    }


def is_ws_running(app_id: str) -> bool:
    """检查指定 app_id 的 WS 客户端是否在运行。"""
    info = _ws_clients.get(app_id)
    if not info:
        return False
    return info.get("running", False) and info.get("thread", None) is not None and info["thread"].is_alive()
