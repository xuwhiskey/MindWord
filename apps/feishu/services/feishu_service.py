"""飞书核心业务 — 消息发送、事件处理、Webhook 验证"""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any, Dict, Optional

from apps.feishu.models import FeishuAppConfig

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 机器人 open_id 缓存（用于 @机器人 判断）
# ---------------------------------------------------------------------------
_bot_open_id_cache: Dict[str, str] = {}


def get_bot_open_id(config: FeishuAppConfig) -> str:
    """
    获取飞书机器人的 open_id（带缓存）。
    用于判断群聊中消息是否 @了机器人。
    """
    app_id = config.app_id
    if app_id in _bot_open_id_cache:
        return _bot_open_id_cache[app_id]

    try:
        import urllib.request as _urllib_request
        from apps.common.proxy import get_proxy_url

        _proxy_url = get_proxy_url()
        if _proxy_url:
            _proxy_handler = _urllib_request.ProxyHandler({"http": _proxy_url, "https": _proxy_url})
            _opener = _urllib_request.build_opener(_proxy_handler)
        else:
            _opener = _urllib_request.build_opener()

        # Step 1: 获取 tenant_access_token
        token_url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
        token_body = json.dumps({"app_id": config.app_id, "app_secret": config.app_secret}).encode("utf-8")
        token_req = _urllib_request.Request(
            token_url,
            data=token_body,
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        with _opener.open(token_req, timeout=10) as resp:
            token_data = json.loads(resp.read().decode("utf-8"))

        access_token = token_data.get("tenant_access_token", "")
        if not access_token:
            print(f"⚠️ 获取 tenant_access_token 失败: code={token_data.get('code')}")
            return ""

        # Step 2: 获取机器人信息
        bot_url = "https://open.feishu.cn/open-apis/bot/v3/info/"
        bot_req = _urllib_request.Request(
            bot_url,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        with _opener.open(bot_req, timeout=10) as resp:
            bot_data = json.loads(resp.read().decode("utf-8"))

        bot = bot_data.get("bot", {})
        bot_open_id = bot.get("open_id", "")

        if bot_open_id:
            _bot_open_id_cache[app_id] = bot_open_id
            print(f"🤖 获取机器人 open_id: {bot_open_id} (app_id={app_id})")

        return bot_open_id
    except Exception as e:
        print(f"⚠️ 获取机器人 open_id 失败: {e}")
        return ""


def clean_mention_text(text: str, mentions: list) -> str:
    """
    清理消息文本中的 @_user_N 占位符。
    飞书消息中 @用户 会变成 @_user_1、@_user_2 等占位符，
    将其替换为空以得到干净的用户输入文本。
    """
    if not mentions or not text:
        return text
    import re as _re
    # 移除 @_user_N 和 @_all 占位符
    cleaned = _re.sub(r"@_user_\d+\s*", "", text)
    cleaned = _re.sub(r"@_all\s*", "", cleaned)
    return cleaned.strip() or text

# ---------------------------------------------------------------------------
# SDK 动态导入（缺少 lark-oapi 时不影响其余模块加载）
# ---------------------------------------------------------------------------
try:
    import lark_oapi as lark
    from lark_oapi.api.im.v1 import (
        CreateMessageRequest,
        CreateMessageRequestBody,
        ReplyMessageRequest,
        ReplyMessageRequestBody,
    )
    HAS_LARK = True
except ImportError:
    HAS_LARK = False

# ---------------------------------------------------------------------------
# 消息发送
# ---------------------------------------------------------------------------

async def send_message(
    config: FeishuAppConfig,
    receive_id: str,
    receive_id_type: str = "chat_id",
    msg_type: str = "text",
    content: str = "",
) -> Dict[str, Any]:
    """发送消息到飞书。"""
    if not HAS_LARK:
        return {"status": "error", "message": "lark-oapi SDK 未安装"}

    import asyncio
    from apps.feishu.services.feishu_client import get_client
    client = get_client(config.app_id, config.app_secret)

    request = (
        CreateMessageRequest.builder()
        .receive_id_type(receive_id_type)
        .request_body(
            CreateMessageRequestBody.builder()
            .receive_id(receive_id)
            .msg_type(msg_type)
            .content(content)
            .build()
        )
        .build()
    )

    response = await asyncio.to_thread(client.im.v1.message.create, request)
    if not response.success():
        print(f"❌ 飞书发送消息失败: code={response.code} msg={response.msg}")
        return {
            "status": "error",
            "code": response.code,
            "message": response.msg,
        }

    data = response.data
    return {
        "status": "success",
        "message_id": getattr(data, "message_id", ""),
    }


async def send_text_message(
    config: FeishuAppConfig,
    receive_id: str,
    text: str,
    receive_id_type: str = "chat_id",
) -> Dict[str, Any]:
    """快捷发送文本消息。"""
    content = json.dumps({"text": text})
    return await send_message(config, receive_id, receive_id_type, "text", content)


async def send_card_message(
    config: FeishuAppConfig,
    receive_id: str,
    card_content: dict,
    receive_id_type: str = "chat_id",
) -> Dict[str, Any]:
    """快捷发送卡片消息。"""
    content = json.dumps(card_content) if isinstance(card_content, dict) else card_content
    return await send_message(config, receive_id, receive_id_type, "interactive", content)


async def reply_message(
    config: FeishuAppConfig,
    message_id: str,
    msg_type: str = "text",
    content: str = "",
) -> Dict[str, Any]:
    """回复指定消息。"""
    if not HAS_LARK:
        return {"status": "error", "message": "lark-oapi SDK 未安装"}

    import asyncio
    from apps.feishu.services.feishu_client import get_client
    client = get_client(config.app_id, config.app_secret)

    request = (
        ReplyMessageRequest.builder()
        .message_id(message_id)
        .request_body(
            ReplyMessageRequestBody.builder()
            .msg_type(msg_type)
            .content(content)
            .build()
        )
        .build()
    )

    response = await asyncio.to_thread(client.im.v1.message.reply, request)
    if not response.success():
        print(f"❌ 飞书回复消息失败: code={response.code} msg={response.msg}")
        return {
            "status": "error",
            "code": response.code,
            "message": response.msg,
        }

    data = response.data
    return {
        "status": "success",
        "message_id": getattr(data, "message_id", ""),
    }


# ---------------------------------------------------------------------------
# 获取聊天历史消息（用于上下文对话）
# ---------------------------------------------------------------------------

async def get_chat_history(
    config: FeishuAppConfig,
    chat_id: str,
    count: int = 10,
    exclude_message_id: str = "",
) -> str:
    """
    从飞书拉取最近 count 条消息，拼接为对话历史文本。
    返回格式: "用户: xxx\n助手: yyy\n..."

    exclude_message_id: 排除指定消息ID（通常是当前触发消息，避免重复）
    """
    if not HAS_LARK:
        print("⚠️ 飞书历史消息: lark-oapi 未安装，跳过")
        return ""

    # 确保 count 为 int（注意 0 是 falsy 但合法值，这里 0 表示不需要历史）
    try:
        count = int(count)
        if count <= 0:
            print(f"📜 飞书历史消息: count={count}，不拉取历史")
            return ""
        count = min(count, 50)
    except (ValueError, TypeError):
        count = 10

    print(f"📜 飞书历史消息: 开始拉取 chat_id={chat_id}, count={count}, exclude={exclude_message_id or '无'}")

    try:
        import asyncio
        from apps.feishu.services.feishu_client import get_client
        client = get_client(config.app_id, config.app_secret)

        from lark_oapi.api.im.v1 import ListMessageRequest

        request = (
            ListMessageRequest.builder()
            .container_id_type("chat")
            .container_id(chat_id)
            .page_size(count)
            .build()
        )

        # 使用 asyncio.to_thread 包装同步 SDK 调用，避免阻塞事件循环
        response = await asyncio.to_thread(client.im.v1.message.list, request)
        if not response.success():
            print(f"⚠️ 飞书历史消息: API失败 code={response.code} msg={response.msg}")
            print(f"   ℹ️ 请确认飞书应用已开启 im:message 或 im:message:readonly 权限")
            return ""

        items = getattr(response.data, "items", None) or []
        print(f"📜 飞书历史消息: API返回 {len(items)} 条消息")
        if not items:
            return ""

        lines = []
        skipped_count = 0
        for msg in reversed(items):  # API 返回最新在前，反转为时间顺序
            msg_id = getattr(msg, "message_id", "")

            # 排除当前触发消息（避免与 question 重复）
            if exclude_message_id and msg_id == exclude_message_id:
                print(f"📜 飞书历史消息: 跳过当前触发消息 msg_id={msg_id}")
                continue

            sender_type = getattr(msg, "sender", None)
            msg_type = getattr(msg, "msg_type", "text")
            body_raw = getattr(msg, "body", None)
            content_str = getattr(body_raw, "content", "{}") if body_raw else "{}"

            # 解析消息内容（支持 text / interactive / post 等多种消息类型）
            text = _extract_message_text(msg_type, content_str)

            # 过滤撤回消息
            if _is_recalled_message(msg_type, text):
                print(f"📜 飞书历史消息: 跳过撤回消息 msg_id={msg_id}")
                skipped_count += 1
                continue

            # 清理 @mention 占位符
            if text:
                text = _clean_history_text(text)

            if not text or not text.strip():
                # 调试：记录被过滤的空消息
                sender_t = getattr(sender_type, "sender_type", "") if sender_type else ""
                print(f"📜 飞书历史消息: 跳过空消息 msg_type={msg_type}, sender_type={sender_t}, msg_id={msg_id}, content_len={len(content_str)}")
                skipped_count += 1
                continue

            # 判断是用户还是机器人发送
            sender_t = getattr(sender_type, "sender_type", "") if sender_type else ""
            role = "助手" if sender_t == "app" else "用户"
            lines.append(f"{role}: {text.strip()}")

        result = "\n".join(lines)
        print(f"📜 飞书历史消息: 解析出 {len(lines)} 条有效消息 (跳过 {skipped_count} 条), 总长度={len(result)}")
        if lines:
            # 输出前两条和最后一条，方便调试
            preview = lines[:2] + (["..."] if len(lines) > 3 else []) + lines[-1:]
            print(f"📜 飞书历史消息(预览): {' | '.join(preview)}")
        return result

    except Exception as e:
        print(f"⚠️ 飞书历史消息: 获取异常: {e}")
        import traceback
        traceback.print_exc()
        return ""


def _is_recalled_message(msg_type: str, text: str) -> bool:
    """检查是否为撤回消息或系统消息。"""
    if msg_type == "system":
        return True
    if not text:
        return False
    recall_patterns = [
        "This message was recalled",
        "此消息已被撤回",
        "该消息已被撤回",
        "消息已撤回",
    ]
    return any(p in text for p in recall_patterns)


def _clean_history_text(text: str) -> str:
    """清理历史消息中的 @mention 占位符和其他噪音。"""
    import re as _re
    # 移除 @_user_N 和 @_all 占位符
    cleaned = _re.sub(r"@_user_\d+\s*", "", text)
    cleaned = _re.sub(r"@_all\s*", "", cleaned)
    return cleaned.strip()


def _extract_message_text(msg_type: str, content_str: str) -> str:
    """
    从飞书消息内容中提取纯文本。
    支持 text、interactive（卡片）、post（富文本）等类型。
    """
    try:
        content_obj = json.loads(content_str) if isinstance(content_str, str) else {}
    except (json.JSONDecodeError, TypeError):
        return str(content_str) if content_str else ""

    if msg_type == "text":
        return content_obj.get("text", "")

    if msg_type == "interactive":
        # 卡片消息：提取 elements 中的文本内容
        return _extract_card_text(content_obj)

    if msg_type == "post":
        # 富文本消息：提取所有 text tag 的内容
        return _extract_post_text(content_obj)

    if msg_type == "image":
        return "[图片]"

    if msg_type == "file":
        return "[文件]"

    if msg_type == "audio":
        return "[语音]"

    # 其他类型尝试提取 text 字段
    return content_obj.get("text", "")


def _extract_card_text(card: dict) -> str:
    """从飞书卡片消息中递归提取文本内容。"""
    texts = []

    # 卡片标题
    header = card.get("header", {})
    title = header.get("title", {})
    if isinstance(title, dict):
        texts.append(title.get("content", ""))
    elif isinstance(title, str):
        texts.append(title)

    # 递归提取 elements 中的文本
    def _walk(elements):
        if not isinstance(elements, list):
            return
        for elem in elements:
            if not isinstance(elem, dict):
                continue
            tag = elem.get("tag", "")
            if tag in ("div", "markdown"):
                # div 元素中的 text
                text_obj = elem.get("text", {})
                if isinstance(text_obj, dict):
                    texts.append(text_obj.get("content", ""))
                elif isinstance(text_obj, str):
                    texts.append(text_obj)
                # markdown 内容
                content = elem.get("content", "")
                if content:
                    texts.append(content)
            elif tag == "plain_text" or tag == "lark_md":
                texts.append(elem.get("content", ""))
            # 递归子元素
            if "elements" in elem:
                _walk(elem["elements"])
            if "fields" in elem:
                for field in elem["fields"]:
                    if isinstance(field, dict):
                        field_text = field.get("text", {})
                        if isinstance(field_text, dict):
                            texts.append(field_text.get("content", ""))
                        elif isinstance(field_text, str):
                            texts.append(field_text)

    _walk(card.get("elements", []))

    # 过滤空字符串并拼接
    result = " ".join(t.strip() for t in texts if t and t.strip())
    return result


def _extract_post_text(post: dict) -> str:
    """从飞书富文本消息中提取纯文本。"""
    texts = []
    # post 格式: {"zh_cn": {"title": "...", "content": [[{"tag": "text", "text": "..."}]]}}
    for lang_key in ("zh_cn", "en_us", "ja_jp"):
        lang_content = post.get(lang_key, {})
        if not lang_content:
            continue
        title = lang_content.get("title", "")
        if title:
            texts.append(title)
        content_lines = lang_content.get("content", [])
        for line in content_lines:
            if not isinstance(line, list):
                continue
            for elem in line:
                if not isinstance(elem, dict):
                    continue
                if elem.get("tag") == "text":
                    texts.append(elem.get("text", ""))
                elif elem.get("tag") == "a":
                    texts.append(elem.get("text", ""))
        if texts:
            break  # 只取第一个有内容的语言版本
    return " ".join(t.strip() for t in texts if t and t.strip())


# ---------------------------------------------------------------------------
# Webhook 验证 & 事件解析
# ---------------------------------------------------------------------------

def verify_webhook(encrypt_key: Optional[str], timestamp: str, nonce: str, body: str, signature: str) -> bool:
    """验证飞书 Webhook 签名。"""
    if not encrypt_key:
        return True
    content = timestamp + nonce + encrypt_key + body
    calculated = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return calculated == signature


def parse_event(body: dict) -> Dict[str, Any]:
    """
    解析飞书事件 body，提取常用字段。
    返回: { event_type, message_content, sender_id, chat_id, message_id, chat_type, sender_name }
    """
    header = body.get("header") or {}
    event = body.get("event") or {}
    event_type = header.get("event_type", "")

    message = event.get("message") or {}
    sender = event.get("sender") or {}
    sender_id_obj = sender.get("sender_id") or {}

    # 消息内容：飞书以 JSON 字符串传递
    raw_content = message.get("content", "{}")
    try:
        content_obj = json.loads(raw_content)
        text = content_obj.get("text", raw_content)
    except (json.JSONDecodeError, TypeError):
        text = raw_content

    return {
        "event_type": event_type,
        "message_content": text,
        "sender_id": sender_id_obj.get("open_id", ""),
        "sender_name": sender.get("sender_id", {}).get("name", ""),
        "chat_id": message.get("chat_id", ""),
        "message_id": message.get("message_id", ""),
        "chat_type": message.get("chat_type", ""),
        "message_type": message.get("message_type", ""),
    }


# ---------------------------------------------------------------------------
# 工作流节点专用：从 node_data + context 发送消息
# ---------------------------------------------------------------------------

def _resolve_template(template: str, context: Dict[str, Any]) -> str:
    """将 {{xxx.yyy}} 模板变量替换为 context 中的值。"""
    import re
    def _replacer(m: "re.Match[str]") -> str:
        key = m.group(1).strip()
        val = context.get(key, m.group(0))
        return str(val) if val is not None else ""
    return re.sub(r"\{\{(.+?)\}\}", _replacer, template)


async def send_feishu_message_from_node(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    node_id: str,
) -> Dict[str, Any]:
    """
    工作流 feishu-send-node 调用入口。
    node_data 中期望的字段：
      - app_id, app_secret
      - receive_id / receive_id_ref (引用变量)
      - receive_id_type
      - msg_type (text / interactive)
      - content (模板字符串)
      - reply_message_id (可选, 若需回复原消息)
      - reply_type: "none" | "custom" | "referencing"
    """
    app_id = node_data.get("app_id", "")
    app_secret = node_data.get("app_secret", "")
    if not app_id or not app_secret:
        print(f"❌ 飞书发送节点: 未配置飞书应用凭据")
        return {"status": "error", "message": "未配置飞书应用凭据", "content": ""}

    config = FeishuAppConfig(app_id=app_id, app_secret=app_secret)

    # ---------- 目标 ID 解析 ----------
    target_type = node_data.get("target_type", "referencing")
    receive_id = node_data.get("receive_id", "")
    receive_id_ref = node_data.get("receive_id_ref")
    if target_type == "referencing" and receive_id_ref and isinstance(receive_id_ref, list) and len(receive_id_ref) >= 2:
        ref_key = ".".join(str(v) for v in receive_id_ref)
        receive_id = str(context.get(ref_key, receive_id))

    receive_id_type = node_data.get("receive_id_type", "chat_id")

    # 智能 ID 修正：如果 receive_id_type 是 chat_id 但值不像 chat_id，尝试从 context 获取 chat_id
    if receive_id_type == "chat_id" and receive_id and not receive_id.startswith("oc_"):
        # 尝试从飞书事件上下文中获取 chat_id
        chat_id_from_ctx = context.get("_feishu_chat_id", "")
        if chat_id_from_ctx:
            print(f"⚠️ 飞书发送节点: receive_id='{receive_id}' 不像 chat_id，自动替换为 _feishu_chat_id='{chat_id_from_ctx}'")
            receive_id = chat_id_from_ctx

    if not receive_id:
        print(f"❌ 飞书发送节点: 未指定消息接收者")
        return {"status": "error", "message": "未指定消息接收者", "content": ""}

    msg_type = node_data.get("msg_type", "text")

    # ---------- 消息内容模板替换 ----------
    raw_content = node_data.get("content", "")
    content = _resolve_template(raw_content, context)
    resolved_content = content  # 保留原始解析内容（JSON 包装前）
    print(f"📝 飞书发送节点: 模板='{raw_content[:80]}' → 解析='{content[:200]}'")

    # 若为纯文本，包装成飞书要求的 JSON
    if msg_type == "text":
        content = json.dumps({"text": content})

    # ---------- 回复原消息 ----------
    reply_type = node_data.get("reply_type", "none")
    reply_msg_id = ""

    if reply_type == "referencing":
        reply_msg_id_ref = node_data.get("reply_message_id_ref")
        if reply_msg_id_ref and isinstance(reply_msg_id_ref, list) and len(reply_msg_id_ref) >= 2:
            ref_key = ".".join(str(v) for v in reply_msg_id_ref)
            reply_msg_id = str(context.get(ref_key, ""))
    elif reply_type == "custom":
        reply_msg_id = node_data.get("reply_message_id", "")

    # 验证 reply_msg_id 是否是有效的消息 ID（飞书消息 ID 以 om_ 开头）
    if reply_msg_id and not reply_msg_id.startswith("om_"):
        # 不是有效的消息 ID，尝试从飞书事件上下文中获取
        msg_id_from_ctx = context.get("_feishu_message_id", "")
        if msg_id_from_ctx and msg_id_from_ctx.startswith("om_"):
            print(f"⚠️ 飞书发送节点: reply_msg_id='{reply_msg_id}' 不是有效消息ID，自动替换为 _feishu_message_id='{msg_id_from_ctx}'")
            reply_msg_id = msg_id_from_ctx
        else:
            print(f"⚠️ 飞书发送节点: reply_msg_id='{reply_msg_id}' 不是有效消息ID，忽略回复，改为直接发送")
            reply_msg_id = ""

    print(f"📤 飞书发送节点: receive_id={receive_id}, receive_id_type={receive_id_type}, reply_msg_id={reply_msg_id or '(无)'}")

    if reply_msg_id:
        result = await reply_message(config, reply_msg_id, msg_type, content)
    else:
        result = await send_message(config, receive_id, receive_id_type, msg_type, content)

    print(f"📤 飞书发送节点: 结果={result.get('status')}, message_id={result.get('message_id', '')}")
    result["content"] = content
    result["resolved_content"] = resolved_content
    return result


# ---------------------------------------------------------------------------
# 工作流保存时同步飞书配置到 config/feishu_config.json
# ---------------------------------------------------------------------------

def sync_feishu_config_from_workflow(
    application_id: str,
    workflow: Dict[str, Any],
) -> None:
    """
    从工作流节点中提取飞书配置，写入 config/feishu_config.json。

    扫描 feishu-receive-node 和 feishu-send-node，收集：
    - app_id, app_secret, mode（来自接收节点）
    - chat_id 列表（来自发送节点的静态 receive_id）
    """
    import os
    from pathlib import Path

    print(f"🔄 sync_feishu_config: 开始扫描工作流 (application_id={application_id})")

    nodes = workflow.get("nodes", [])
    if not nodes:
        print(f"🔄 sync_feishu_config: workflow 中无 nodes，跳过")
        return

    print(f"🔄 sync_feishu_config: 发现 {len(nodes)} 个节点")

    # 收集飞书节点信息
    app_id = ""
    app_secret = ""
    mode = "ws"
    chat_ids: list[str] = []

    for node in nodes:
        node_type = node.get("type", "")
        node_data = (node.get("properties") or {}).get("node_data") or {}

        if node_type == "feishu-receive-node":
            print(f"🔄 sync_feishu_config: 找到飞书接收节点, app_id={node_data.get('app_id', '(空)')}")
            if node_data.get("app_id"):
                app_id = node_data["app_id"]
            if node_data.get("app_secret"):
                app_secret = node_data["app_secret"]
            if node_data.get("mode"):
                mode = node_data["mode"]

        elif node_type == "feishu-send-node":
            print(f"🔄 sync_feishu_config: 找到飞书发送节点, target_type={node_data.get('target_type', '(空)')}, receive_id={node_data.get('receive_id', '(空)')}")
            # 优先从接收节点取凭证，发送节点作为备选
            if not app_id and node_data.get("app_id"):
                app_id = node_data["app_id"]
            if not app_secret and node_data.get("app_secret"):
                app_secret = node_data["app_secret"]
            # 收集静态 chat_id
            if node_data.get("target_type") == "custom" and node_data.get("receive_id"):
                rid = node_data["receive_id"].strip()
                if rid and rid not in chat_ids:
                    chat_ids.append(rid)

    # 没有找到飞书节点，不做任何修改
    if not app_id:
        print(f"🔄 sync_feishu_config: 未找到飞书节点或 app_id 为空，跳过")
        return

    print(f"🔄 sync_feishu_config: 收集到 app_id={app_id}, mode={mode}, chat_ids={chat_ids}")

    # 读取现有配置
    config_dir = Path(__file__).resolve().parent.parent.parent.parent / "config"
    config_path = config_dir / "feishu_config.json"

    existing: Dict[str, Any] = {"enabled": True, "apps": []}
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except (json.JSONDecodeError, OSError):
            pass

    # 查找是否已有同 app_id 的条目
    apps_list: list = existing.get("apps", [])
    found = False
    for entry in apps_list:
        if entry.get("app_id") == app_id:
            entry["app_secret"] = app_secret
            entry["application_id"] = application_id
            entry["mode"] = mode
            entry["chat_ids"] = chat_ids
            found = True
            break

    if not found:
        apps_list.append({
            "app_id": app_id,
            "app_secret": app_secret,
            "application_id": application_id,
            "mode": mode,
            "encrypt_key": "",
            "verification_token": "",
            "chat_ids": chat_ids,
        })

    existing["enabled"] = True
    existing["apps"] = apps_list

    # 写入配置
    config_dir.mkdir(parents=True, exist_ok=True)
    try:
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
        print(f"✅ 飞书配置已同步到 {config_path} (app_id={app_id}, chat_ids={chat_ids})")
    except OSError as e:
        print(f"⚠️ 写入飞书配置失败: {e}")


def append_chat_id_to_config(app_id: str, chat_id: str) -> None:
    """
    运行时将飞书消息来源的 chat_id 追加到 feishu_config.json。

    去重处理，最多保留 20 个 chat_id。
    """
    from pathlib import Path

    if not app_id or not chat_id:
        return

    config_path = Path(__file__).resolve().parent.parent.parent.parent / "config" / "feishu_config.json"
    if not config_path.exists():
        return

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (json.JSONDecodeError, OSError):
        return

    apps_list = cfg.get("apps", [])
    updated = False

    for entry in apps_list:
        if entry.get("app_id") == app_id:
            ids = entry.get("chat_ids", [])
            if chat_id not in ids:
                ids.insert(0, chat_id)  # 最新的放前面
                entry["chat_ids"] = ids[:20]  # 最多保留 20 个
                updated = True
            break

    if updated:
        try:
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
            print(f"📝 chat_id {chat_id} 已追加到飞书配置")
        except OSError:
            pass
