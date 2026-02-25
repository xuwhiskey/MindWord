"""
FastAPI兼容的工具函数
"""
import os
from pathlib import Path
from typing import Optional


def get_file_content(file_path: str) -> str:
    """
    读取文件内容
    :param file_path: 文件路径
    :return: 文件内容
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return ""
    except Exception as e:
        print(f"读取文件失败: {e}")
        return ""


def get_project_dir() -> str:
    """
    获取项目根目录
    :return: 项目根目录路径
    """
    # 从当前文件位置向上查找项目根目录
    current_dir = Path(__file__).parent
    while current_dir.parent != current_dir:
        if (current_dir / "apps").exists() and (current_dir / "requirements.txt").exists():
            return str(current_dir)
        current_dir = current_dir.parent
    return str(Path.cwd())


def get_icon_path(provider_name: str, icon_filename: str) -> str:
    """
    获取图标文件路径
    :param provider_name: 提供者名称
    :param icon_filename: 图标文件名
    :return: 图标文件路径
    """
    project_dir = get_project_dir()
    icon_path = os.path.join(
        project_dir, 
        "apps", 
        "models_provider", 
        "impl", 
        f"{provider_name}_model_provider", 
        "icon", 
        icon_filename
    )
    return icon_path


def get_icon_content(provider_name: str, icon_filename: str) -> str:
    """
    获取图标文件内容
    :param provider_name: 提供者名称
    :param icon_filename: 图标文件名
    :return: 图标文件内容
    """
    icon_path = get_icon_path(provider_name, icon_filename)
    return get_file_content(icon_path)


def safe_get(dictionary: dict, key: str, default=None):
    """
    安全获取字典值
    :param dictionary: 字典
    :param key: 键
    :param default: 默认值
    :return: 值
    """
    return dictionary.get(key, default)


def format_model_name(model_name: str) -> str:
    """
    格式化模型名称
    :param model_name: 原始模型名称
    :return: 格式化后的模型名称
    """
    return model_name.replace('-', ' ').replace('_', ' ').title()


def validate_api_key(api_key: str) -> bool:
    """
    验证API密钥格式
    :param api_key: API密钥
    :return: 是否有效
    """
    if not api_key:
        return False
    # 基本的API密钥格式验证
    return len(api_key) >= 10 and not api_key.isspace()


def mask_sensitive_data(data: str, mask_char: str = "*") -> str:
    """
    掩码敏感数据
    :param data: 原始数据
    :param mask_char: 掩码字符
    :return: 掩码后的数据
    """
    if not data or len(data) < 6:
        return data
    return data[:3] + mask_char * (len(data) - 6) + data[-3:] 