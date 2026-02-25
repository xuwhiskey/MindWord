"""
代理配置工具 — 统一管理 HTTP/HTTPS 代理设置。

用法:
    from apps.common.proxy import get_proxy_url, get_httpx_proxy_kwargs

    # httpx.AsyncClient
    async with httpx.AsyncClient(**get_httpx_proxy_kwargs(), timeout=60.0) as client:
        ...

    # urllib
    proxy_url = get_proxy_url()
    if proxy_url:
        handler = urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url})
        opener = urllib.request.build_opener(handler)
        ...
"""

import os
from typing import Optional, Dict, Any


def get_proxy_url() -> Optional[str]:
    """返回代理 URL，未配置则返回 None。"""
    return (
        os.getenv("HTTPS_PROXY")
        or os.getenv("HTTP_PROXY")
        or os.getenv("https_proxy")
        or os.getenv("http_proxy")
        or None
    )


def get_httpx_proxy_kwargs() -> Dict[str, Any]:
    """
    返回传给 httpx.AsyncClient / httpx.Client 的代理关键字参数。
    未配置代理时返回空 dict（不影响调用方）。
    """
    proxy = get_proxy_url()
    if proxy:
        return {"proxy": proxy, "trust_env": False}
    return {}
