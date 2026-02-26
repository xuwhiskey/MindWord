"""
One-API 配置持久化：从配置文件读取/写入，供模型管理界面配置。
优先级：配置文件 > 环境变量。
"""
import json
import os
from pathlib import Path
from typing import Dict, Any


def is_running_in_docker() -> bool:
    """检测当前是否在 Docker 容器内运行"""
    return os.path.exists("/.dockerenv") or os.environ.get("RUNNING_IN_DOCKER") == "1"


def get_default_oneapi_url() -> str:
    """根据运行环境返回 One-API 默认地址"""
    if is_running_in_docker():
        return "http://one-api:3000"
    return "http://localhost:3005"


def get_default_ollama_url() -> str:
    """根据运行环境返回 Ollama 默认地址"""
    if is_running_in_docker():
        return "http://host.docker.internal:11434"
    return "http://localhost:11434"


def get_default_milvus_host() -> str:
    """根据运行环境返回 Milvus 默认主机名"""
    if is_running_in_docker():
        return "milvus"
    return "localhost"


# 配置文件路径：项目根目录下的 config/oneapi_config.json
def _config_path() -> Path:
    base = Path(__file__).resolve().parent.parent.parent  # apps/common -> 项目根
    return base / "config" / "oneapi_config.json"


def get_config() -> Dict[str, str]:
    """获取 One-API 配置。先读配置文件，再以环境变量补全。"""
    default_url = get_default_oneapi_url()
    result = {
        "base_url": os.getenv("ONE_API_BASE_URL", "").strip() or default_url,
        "api_key": os.getenv("ONE_API_API_KEY", "").strip(),
    }
    path = _config_path()
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data.get("base_url"), str) and data["base_url"].strip():
                result["base_url"] = data["base_url"].strip().rstrip("/")
            if isinstance(data.get("api_key"), str):
                result["api_key"] = data["api_key"].strip()
        except Exception:
            pass
    return result


def save_config(base_url: str = None, api_key: str = None) -> Dict[str, str]:
    """
    保存 One-API 配置到文件。若 api_key 为空或未传则保留原值。
    返回当前完整配置。
    """
    path = _config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    current = get_config()
    if base_url is not None and isinstance(base_url, str) and base_url.strip():
        current["base_url"] = base_url.strip().rstrip("/")
    if api_key is not None and isinstance(api_key, str) and api_key.strip():
        current["api_key"] = api_key.strip()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {"base_url": current["base_url"], "api_key": current["api_key"]},
                f,
                ensure_ascii=False,
                indent=2,
            )
    except Exception as e:
        raise RuntimeError(f"保存 One-API 配置失败: {e}")
    return current
