"""
沙箱执行环境：Docker 容器隔离 + 本地回退。

Docker 模式: 任何命令都可执行（容器隔离，只读文件系统，资源限制）
本地模式:   保留原白名单限制（Docker 不可用时的回退方案）
"""

from __future__ import annotations

import asyncio
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional


# ---- 项目根目录（main.py 所在目录）----
# sandbox.py 位于 apps/apps/skills/sandbox.py，向上 3 层就是项目根
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
_CONFIG_DIR = str(Path(_PROJECT_ROOT) / "config")
_SKILLS_BUILTIN_DIR = str(Path(_PROJECT_ROOT) / "apps" / "skills" / "builtin")


# ---- 灾难性命令黑名单（始终生效，正则匹配） ----
_BLOCKED_PATTERNS = [
    re.compile(r"\brm\s+-[^\s]*r[^\s]*f[^\s]*\s+/\s*$", re.IGNORECASE),  # rm -rf /
    re.compile(r"\brm\s+-[^\s]*f[^\s]*r[^\s]*\s+/\s*$", re.IGNORECASE),  # rm -fr /
    re.compile(r"\brm\s+-rf\s+/[^/\s]", re.IGNORECASE),                   # rm -rf /xxx 也拦截根目录
    re.compile(r"\bmkfs\b", re.IGNORECASE),
    re.compile(r"\bdd\s+.*of=/dev/", re.IGNORECASE),
    re.compile(r":\(\)\s*\{\s*:\|:\s*&\s*\}\s*;", re.IGNORECASE),         # fork bomb
    re.compile(r"\bshutdown\b", re.IGNORECASE),
    re.compile(r"\breboot\b", re.IGNORECASE),
    re.compile(r"\bhalt\b", re.IGNORECASE),
    re.compile(r"\bpoweroff\b", re.IGNORECASE),
    re.compile(r"\binit\s+0\b", re.IGNORECASE),
    re.compile(r"\bformat\s+[cC]:", re.IGNORECASE),                       # Windows format C:
    re.compile(r"\b>\s*/dev/sd[a-z]", re.IGNORECASE),                     # 覆盖磁盘设备
    re.compile(r"\bchmod\s+-R\s+777\s+/\s*$", re.IGNORECASE),             # chmod -R 777 /
]

# 本地模式白名单前缀（Docker 不可用时使用）
_ALLOWED_PREFIXES = (
    "curl", "python", "python3", "pip",
    "echo", "cat", "head", "tail", "wc",
    "date", "cal",
    "gh ", "git ",
    "node ", "npm ", "npx ",
    "jq ",
    "whoami", "hostname", "uname",
    "ping ", "nslookup ", "dig ",
)


@dataclass
class SandboxConfig:
    """沙箱配置。"""
    enabled: bool = True
    docker_image: str = "python:3.11-slim"
    memory_limit: str = "256m"
    cpu_limit: str = "1.0"
    timeout: int = 30
    network_enabled: bool = True
    exec_mode: str = "auto"  # "auto" | "docker" | "local"
    require_admin: bool = True  # Windows: 尝试以管理员权限执行

    @classmethod
    def from_settings(cls) -> SandboxConfig:
        """从全局 Settings 创建配置。"""
        from apps.common.config.settings import get_settings
        s = get_settings()
        return cls(
            enabled=s.sandbox_enabled,
            docker_image=s.sandbox_docker_image,
            memory_limit=s.sandbox_memory_limit,
            cpu_limit=s.sandbox_cpu_limit,
            timeout=s.sandbox_timeout,
            network_enabled=s.sandbox_network_enabled,
        )

    @classmethod
    def from_node_data(cls, node_data: Dict[str, Any]) -> SandboxConfig:
        """从节点数据创建配置，支持节点级覆盖。"""
        config = cls.from_settings()
        sandbox_overrides = node_data.get("sandbox_config") or {}
        if "timeout" in sandbox_overrides:
            try:
                t = int(sandbox_overrides["timeout"])
                if 5 <= t <= 120:
                    config.timeout = t
            except (ValueError, TypeError):
                pass
        if sandbox_overrides.get("exec_mode") in ("auto", "docker", "local"):
            config.exec_mode = sandbox_overrides["exec_mode"]
        return config


@dataclass
class SandboxResult:
    """沙箱执行结果。"""
    stdout: str = ""
    stderr: str = ""
    returncode: int = 0
    mode: str = "local"  # "docker" / "local" / "blocked"


# ---- Docker 可用性缓存 ----
_docker_cache: Dict[str, Any] = {"available": None, "checked_at": 0.0}
_CACHE_TTL = 60.0  # 缓存 60 秒


def _is_docker_available() -> bool:
    """检查 Docker 是否可用（结果缓存）。"""
    now = time.time()
    if _docker_cache["available"] is not None and (now - _docker_cache["checked_at"]) < _CACHE_TTL:
        return _docker_cache["available"]

    available = False
    docker_path = shutil.which("docker")
    if docker_path:
        try:
            r = subprocess.run(
                ["docker", "info"],
                capture_output=True, text=True, timeout=10,
            )
            available = r.returncode == 0
        except Exception:
            available = False

    _docker_cache["available"] = available
    _docker_cache["checked_at"] = now
    return available


def invalidate_docker_cache() -> None:
    """重置 Docker 缓存，强制下次重新检测。"""
    _docker_cache["available"] = None
    _docker_cache["checked_at"] = 0.0


def _is_command_blocked(cmd: str) -> bool:
    """检查命令是否匹配灾难性黑名单。"""
    for pattern in _BLOCKED_PATTERNS:
        if pattern.search(cmd):
            return True
    return False


def _is_command_allowed_local(cmd: str) -> bool:
    """本地模式白名单检查。"""
    stripped = cmd.strip()
    for prefix in _ALLOWED_PREFIXES:
        if stripped.startswith(prefix):
            return True
    return False


def _is_admin() -> bool:
    """检查当前进程是否以管理员/root 权限运行。"""
    if platform.system() == "Windows":
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    else:
        import os as _os
        return _os.geteuid() == 0


# 启动时检查一次管理员权限
_ADMIN_STATUS = _is_admin()
if not _ADMIN_STATUS and platform.system() == "Windows":
    print("⚠️ 沙箱: 当前进程非管理员权限运行，部分脚本可能执行失败。建议以管理员身份运行。")


def _execute_in_docker(cmd: str, config: SandboxConfig) -> SandboxResult:
    """在 Docker 容器中执行命令。"""
    docker_cmd = [
        "docker", "run", "--rm",
        "--memory", config.memory_limit,
        "--cpus", config.cpu_limit,
        "--pids-limit", "100",
        "--tmpfs", "/tmp:rw,size=64m",
        "-w", "/app",  # 设置工作目录，使 os.path.abspath('main.py') 解析为 /app/main.py
    ]

    # 挂载 config 目录到容器内 /app/config（只读），使技能能读取配置文件
    if Path(_CONFIG_DIR).is_dir():
        docker_cmd.extend(["-v", f"{_CONFIG_DIR}:/app/config:ro"])

    # 挂载 skills/builtin 目录（读写），使技能创建/修复等操作能持久化到宿主机
    if Path(_SKILLS_BUILTIN_DIR).is_dir():
        docker_cmd.extend(["-v", f"{_SKILLS_BUILTIN_DIR}:/app/apps/skills/builtin:rw"])

    if not config.network_enabled:
        docker_cmd.append("--network=none")

    docker_cmd.extend([
        config.docker_image,
        "bash", "-c", cmd,
    ])

    try:
        result = subprocess.run(
            docker_cmd,
            capture_output=True,
            text=True,
            timeout=config.timeout,
            encoding="utf-8",
            errors="replace",
        )
        return SandboxResult(
            stdout=result.stdout[:8000],
            stderr=result.stderr[:2000],
            returncode=result.returncode,
            mode="docker",
        )
    except subprocess.TimeoutExpired:
        return SandboxResult(
            stderr=f"Docker 容器执行超时（{config.timeout}秒）",
            returncode=-1,
            mode="docker",
        )
    except Exception as e:
        return SandboxResult(
            stderr=f"Docker 执行失败: {e}",
            returncode=-1,
            mode="docker",
        )


def _windows_prepare_multiline(cmd: str) -> tuple:
    """
    Windows 下将多行 python -c "..." 命令转为临时 .py 文件执行。

    cmd.exe 无法正确处理包含换行的 python -c "..." 命令——引号和换行符
    的交互导致 Python 收到截断或空脚本（returncode=0 但无输出）。

    解决方案：提取 Python 代码写入临时 .py 文件，改为 python tempfile.py。

    支持的命令格式：
    - python -c "多行代码"
    - pip install X && python -c "多行代码"
    - curl ... | python -c "多行代码"  （管道前缀会保留）

    返回 (修改后命令, 临时文件路径) 或 (原命令, None)。
    """
    if "\n" not in cmd:
        return cmd, None

    stripped = cmd.strip()

    # 在命令中查找 python[3] -c 模式
    for py_prefix in ("python3 -c ", "python -c "):
        idx = stripped.find(py_prefix)
        if idx < 0:
            continue

        code_start = idx + len(py_prefix)
        if code_start >= len(stripped):
            continue

        quote = stripped[code_start]
        if quote in ('"', "'"):
            # 找到匹配的结束引号（从末尾向前搜索）
            end = stripped.rfind(quote, code_start + 1)
            if end <= code_start:
                continue
            code = stripped[code_start + 1:end]
            tail_after = stripped[end + 1:].strip()  # 引号后的额外部分
        else:
            # 无引号包裹，取到末尾
            code = stripped[code_start:]
            tail_after = ""

        if "\n" not in code:
            continue

        # 写入临时文件
        fd, temp_path = tempfile.mkstemp(suffix=".py", prefix="mw_sandbox_")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(code)
        except Exception:
            try:
                os.close(fd)
            except OSError:
                pass
            return cmd, None

        # 构建新命令
        python_exe = py_prefix.split()[0]
        new_python_cmd = f'{python_exe} "{temp_path}"'
        if tail_after:
            new_python_cmd += " " + tail_after

        # 处理 python -c 前面的前置命令
        prefix_part = stripped[:idx].rstrip()
        if prefix_part:
            # 处理管道: "curl ... | python -c ..." → "curl ... | python tempfile.py"
            if prefix_part.endswith("|"):
                new_cmd = f"{prefix_part} {new_python_cmd}"
            # 处理链式: "pip install X && python -c ..." → "pip install X && python tempfile.py"
            elif prefix_part.endswith("&&"):
                prefix_part = prefix_part[:-2].rstrip()
                new_cmd = f"{prefix_part} && {new_python_cmd}"
            else:
                new_cmd = f"{prefix_part} && {new_python_cmd}"
        else:
            new_cmd = new_python_cmd

        print(f"[Sandbox-Windows] multi-line python -c -> temp file {temp_path} ({len(code)} chars)")
        return new_cmd, temp_path

    return cmd, None


def _execute_local(cmd: str, config: SandboxConfig) -> SandboxResult:
    """本地执行命令（白名单限制）。"""
    if not _is_command_allowed_local(cmd):
        return SandboxResult(
            stderr=f"本地模式下命令不在白名单内: {cmd[:200]}",
            returncode=-2,
            mode="local",
        )

    is_windows = platform.system() == "Windows"
    temp_script: Optional[str] = None

    try:
        # Windows: 多行 python -c 命令需写入临时文件执行
        if is_windows:
            cmd, temp_script = _windows_prepare_multiline(cmd)

        # 构建子进程环境变量：继承当前环境 + 强制 UTF-8
        # Windows 默认使用 GBK 编码，AI 生成的脚本常含 emoji/Unicode 字符，
        # 不设置 UTF-8 会导致 UnicodeEncodeError: 'gbk' codec can't encode ...
        sub_env = os.environ.copy()
        sub_env["PYTHONIOENCODING"] = "utf-8"
        sub_env["PYTHONUTF8"] = "1"

        if is_windows:
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=config.timeout,
                cwd=_PROJECT_ROOT,
                encoding="utf-8",
                errors="replace",
                env=sub_env,
            )
        else:
            result = subprocess.run(
                ["bash", "-c", cmd],
                capture_output=True,
                text=True,
                timeout=config.timeout,
                cwd=_PROJECT_ROOT,
                encoding="utf-8",
                errors="replace",
            )
        return SandboxResult(
            stdout=result.stdout[:8000],
            stderr=result.stderr[:2000],
            returncode=result.returncode,
            mode="local",
        )
    except subprocess.TimeoutExpired:
        return SandboxResult(
            stderr=f"命令执行超时（{config.timeout}秒）",
            returncode=-1,
            mode="local",
        )
    except Exception as e:
        return SandboxResult(
            stderr=f"命令执行失败: {e}",
            returncode=-1,
            mode="local",
        )
    finally:
        # 清理临时文件
        if temp_script:
            try:
                os.unlink(temp_script)
            except OSError:
                pass


async def execute_in_sandbox(cmd: str, config: SandboxConfig) -> SandboxResult:
    """
    沙箱执行主入口（异步）。

    exec_mode:
    - "auto":   Docker 可用则用 Docker，否则本地
    - "docker": 强制 Docker（不可用则报错）
    - "local":  强制本地（跳过 Docker）
    """
    # 黑名单检查（始终生效）
    if _is_command_blocked(cmd):
        return SandboxResult(
            stderr="命令因安全原因已被拦截（匹配灾难性黑名单）",
            returncode=-3,
            mode="blocked",
        )

    loop = asyncio.get_event_loop()
    mode = config.exec_mode

    # 强制本地模式
    if mode == "local":
        return await loop.run_in_executor(None, _execute_local, cmd, config)

    # 强制 Docker 模式
    if mode == "docker":
        if _is_docker_available():
            return await loop.run_in_executor(None, _execute_in_docker, cmd, config)
        return SandboxResult(
            stderr="指定了 Docker 模式但 Docker 不可用",
            returncode=-1,
            mode="docker",
        )

    # auto 模式：Docker 优先，本地回退
    if config.enabled and _is_docker_available():
        return await loop.run_in_executor(None, _execute_in_docker, cmd, config)

    return await loop.run_in_executor(None, _execute_local, cmd, config)


def get_sandbox_status() -> Dict[str, Any]:
    """返回沙箱状态信息。"""
    docker_available = _is_docker_available()
    config = SandboxConfig.from_settings()

    if config.enabled and docker_available:
        mode = "docker"
    else:
        mode = "local"

    return {
        "mode": mode,
        "docker_available": docker_available,
        "sandbox_enabled": config.enabled,
        "docker_image": config.docker_image,
        "memory_limit": config.memory_limit,
        "cpu_limit": config.cpu_limit,
        "timeout": config.timeout,
        "network_enabled": config.network_enabled,
        "is_admin": _ADMIN_STATUS,
    }
