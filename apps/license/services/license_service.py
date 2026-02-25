"""
授权码验证与激活（仅验证，不含生成能力）

安全设计：
  - 使用 Ed25519 非对称签名
  - 产品中仅嵌入公钥，只能验证授权码，无法生成
  - 私钥由管理员单独保管，用独立工具签发授权码
  - 授权码绑定设备指纹，一码一机

设备指纹：
  - Windows: 读取注册表 MachineGuid
  - Linux:   读取 /etc/machine-id
  - macOS:   读取 IOPlatformUUID
  - 取 SHA-256 前16位十六进制作为指纹

部署流程：
  1. 管理员运行: python generate_license.py --init → 得到密钥对
  2. 服务端配置环境变量: LICENSE_PUBLIC_KEY=<base64公钥>
  3. 客户部署产品后，在"升级Pro企业版"弹窗中查看设备指纹，发给管理员
  4. 管理员签发: python generate_license.py --licensee "客户" --days 365 --device-id <指纹>
  5. 客户输入授权码激活
"""
import os
import sys
import json
import time
import base64
import hashlib
import logging
import platform
import subprocess
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("MindWord")

# ── 公钥配置 ──────────────────────────────────────────────────
LICENSE_PUBLIC_KEY_B64 = os.getenv("LICENSE_PUBLIC_KEY", "qbaExfqZIwI2vDJh54X2y45U9JRcRuQTyq7oox5IWUc=")


def _get_public_key():
    """加载 Ed25519 公钥对象"""
    if not LICENSE_PUBLIC_KEY_B64:
        raise ValueError("未配置授权验证公钥 (LICENSE_PUBLIC_KEY)")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    raw_bytes = base64.b64decode(LICENSE_PUBLIC_KEY_B64)
    return Ed25519PublicKey.from_public_bytes(raw_bytes)


def _pad_b64(s: str) -> str:
    """补齐 Base64URL padding"""
    return s + "=" * (4 - len(s) % 4) if len(s) % 4 else s


# ── 设备指纹 ──────────────────────────────────────────────────
def get_device_fingerprint() -> str:
    """
    获取当前设备的唯一指纹（SHA-256 前16位十六进制）。
    基于操作系统级 Machine ID，重装系统才会变化。
    """
    raw_id = ""
    system = platform.system()

    try:
        if system == "Windows":
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography"
            ) as key:
                raw_id, _ = winreg.QueryValueEx(key, "MachineGuid")
        elif system == "Linux":
            # /etc/machine-id 是 systemd 生成的，稳定且唯一
            if os.path.exists("/etc/machine-id"):
                with open("/etc/machine-id", "r") as f:
                    raw_id = f.read().strip()
            elif os.path.exists("/var/lib/dbus/machine-id"):
                with open("/var/lib/dbus/machine-id", "r") as f:
                    raw_id = f.read().strip()
        elif system == "Darwin":
            result = subprocess.run(
                ["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"],
                capture_output=True, text=True, timeout=5
            )
            for line in result.stdout.splitlines():
                if "IOPlatformUUID" in line:
                    raw_id = line.split('"')[-2]
                    break
    except Exception as e:
        logger.warning(f"获取设备 ID 失败: {e}")

    if not raw_id:
        # 最终回退：hostname + platform
        raw_id = f"{platform.node()}-{platform.machine()}-{sys.platform}"

    # SHA-256 → 取前16位十六进制
    return hashlib.sha256(raw_id.encode("utf-8")).hexdigest()[:16]


# ── 验证 ──────────────────────────────────────────────────────
def verify_license_key(key: str) -> dict:
    """
    验证授权码：
      1. 解码 Base64URL 载荷与签名
      2. 用 Ed25519 公钥验证签名
      3. 检查过期时间、主体
      4. 检查设备指纹是否匹配
    成功返回 payload dict，失败抛 ValueError
    """
    public_key = _get_public_key()

    parts = key.strip().split(".")
    if len(parts) != 2:
        raise ValueError("授权码格式无效")

    payload_b64, sig_b64 = parts

    try:
        payload_bytes = base64.urlsafe_b64decode(_pad_b64(payload_b64))
    except Exception:
        raise ValueError("授权码载荷解码失败")

    try:
        sig_bytes = base64.urlsafe_b64decode(_pad_b64(sig_b64))
    except Exception:
        raise ValueError("授权码签名解码失败")

    # Ed25519 验签
    try:
        public_key.verify(sig_bytes, payload_bytes)
    except Exception:
        raise ValueError("授权码签名无效")

    try:
        payload = json.loads(payload_bytes)
    except Exception:
        raise ValueError("授权码载荷解析失败")

    if payload.get("exp", 0) < time.time():
        raise ValueError("授权码已过期")

    if payload.get("sub") != "MindWord":
        raise ValueError("授权码主体不匹配")

    # 设备指纹校验
    expected_device = payload.get("did")
    if expected_device:
        local_device = get_device_fingerprint()
        if expected_device != local_device:
            raise ValueError("授权码与当前设备不匹配")

    return payload


# ── 激活 ──────────────────────────────────────────────────────
async def activate_license(db: AsyncSession, license_key: str, user_id: str = None) -> dict:
    """
    激活授权码：验证 → 写入/覆盖数据库 license 行
    返回激活后的信息 dict
    """
    payload = verify_license_key(license_key)

    issued_at = datetime.utcfromtimestamp(payload["iat"]) if payload.get("iat") else None
    expires_at = datetime.utcfromtimestamp(payload["exp"]) if payload.get("exp") else None
    licensee = payload.get("licensee", "")
    edition = payload.get("edition", "EE")

    # 单行设计：先删后插
    await db.execute(text("DELETE FROM license"))
    await db.execute(text("""
        INSERT INTO license (id, license_key, edition, licensee, issued_at, expires_at, is_valid, activated_at, activated_by)
        VALUES (gen_random_uuid(), :license_key, :edition, :licensee, :issued_at, :expires_at, TRUE, CURRENT_TIMESTAMP, :activated_by)
    """), {
        "license_key": license_key,
        "edition": edition,
        "licensee": licensee,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "activated_by": user_id,
    })
    await db.commit()

    logger.info(f"License activated: edition={edition}, licensee={licensee}, expires_at={expires_at}")

    return {
        "edition": edition,
        "licensee": licensee,
        "issued_at": issued_at.isoformat() if issued_at else None,
        "expires_at": expires_at.isoformat() if expires_at else None,
        "is_valid": True,
    }


# ── 查询状态 ──────────────────────────────────────────────────
async def get_license_status(db: AsyncSession) -> dict:
    """
    获取当前授权状态：读取数据库 license 表
    无记录返回 CE 免费版
    """
    result = await db.execute(text(
        "SELECT edition, licensee, issued_at, expires_at, is_valid, activated_at FROM license ORDER BY activated_at DESC LIMIT 1"
    ))
    row = result.fetchone()

    if not row:
        return {
            "edition": "CE",
            "licensee": "",
            "issued_at": None,
            "expires_at": None,
            "is_valid": False,
        }

    edition, licensee, issued_at, expires_at, is_valid, activated_at = row

    # 运行时检查是否已过期
    if is_valid and expires_at and expires_at < datetime.utcnow():
        await db.execute(text("UPDATE license SET is_valid = FALSE WHERE is_valid = TRUE"))
        await db.commit()
        is_valid = False

    return {
        "edition": edition if is_valid else "CE",
        "licensee": licensee or "",
        "issued_at": issued_at.isoformat() if issued_at else None,
        "expires_at": expires_at.isoformat() if expires_at else None,
        "is_valid": is_valid,
    }
