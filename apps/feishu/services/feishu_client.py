"""飞书 API 客户端封装 — 基于 lark-oapi SDK"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

try:
    import lark_oapi as lark
    HAS_LARK = True
except ImportError:
    HAS_LARK = False
    lark = None  # type: ignore[assignment]


@lru_cache(maxsize=32)
def get_client(app_id: str, app_secret: str) -> "lark.Client":
    """获取（或缓存）一个飞书 Client 实例。"""
    if not HAS_LARK:
        raise RuntimeError(
            "lark-oapi 未安装，请执行: pip install lark-oapi"
        )
    return (
        lark.Client.builder()
        .app_id(app_id)
        .app_secret(app_secret)
        .log_level(lark.LogLevel.WARNING)
        .build()
    )


def check_sdk_available() -> bool:
    """检查 lark-oapi SDK 是否已安装。"""
    return HAS_LARK
