"""
JWT认证管理
"""
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Union
from jose import JWTError, jwt
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from apps.common.config.settings import get_settings

settings = get_settings()

# HTTP Bearer认证
security = HTTPBearer()


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None
    user_id: Optional[str] = None
    access_token: Optional[str] = None


class User(BaseModel):
    id: str
    username: str
    email: Optional[str] = None
    role: str
    is_active: bool = True
    access_token: Optional[str] = None  # 聊天匿名用户的 access_token


def init_jwt():
    """初始化JWT配置"""
    # 这里可以添加JWT初始化逻辑
    pass


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码 - 使用简单哈希（开发环境）"""
    return hashlib.sha256(plain_password.encode()).hexdigest() == hashed_password


def get_password_hash(password: str) -> str:
    """获取密码哈希 - 使用简单哈希（开发环境）"""
    return hashlib.sha256(password.encode()).hexdigest()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """创建访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


def verify_token(token: str) -> Optional[TokenData]:
    """验证令牌"""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        username: str = payload.get("sub")
        user_id: str = payload.get("user_id")
        access_token: str = payload.get("access_token")
        if username is None:
            return None
        token_data = TokenData(username=username, user_id=user_id, access_token=access_token)
        return token_data
    except JWTError:
        return None


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """获取当前用户"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # 开发环境下的模拟token处理
    if credentials.credentials == "dev-token":
        return User(
            id="default_user",
            username="default_user",
            role="admin",
            is_active=True
        )
    
    token_data = verify_token(credentials.credentials)
    if token_data is None:
        raise credentials_exception

    # 验证 user_id 是否为合法 UUID
    import uuid as _uuid
    _user_id = token_data.user_id or ""
    _access_token = token_data.access_token

    # 兼容旧 token：user_id 字段存的是 "demo-token-xxx" 而非真实 UUID
    if not _access_token and _user_id.startswith("demo-token-"):
        _access_token = _user_id

    try:
        _uuid.UUID(_user_id)
        valid_user_id = _user_id
    except (ValueError, AttributeError):
        valid_user_id = "00000000-0000-0000-0000-000000000001"

    user = User(
        id=valid_user_id,
        username=token_data.username or "admin",
        role="admin",
        access_token=_access_token
    )

    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")

    return user


async def get_current_user_optional(request: Request) -> Optional[User]:
    """获取当前用户（可选）"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None

    token = auth_header[7:]  # 去掉 "Bearer " 前缀

    # 开发环境下的模拟token处理
    if token == "dev-token":
        return User(
            id="default_user",
            username="default_user",
            role="admin",
            is_active=True
        )

    token_data = verify_token(token)
    if token_data is None:
        return None

    # 这里应该从数据库获取用户信息
    # 暂时返回模拟用户
    user = User(
        id=token_data.user_id or "00000000-0000-0000-0000-000000000001",
        username=token_data.username or "admin",
        role="admin"
    )
    
    if not user.is_active:
        return None
    
    return user


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """获取当前活跃用户"""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user 


def get_optional_current_user(
    request: Request,
    token: str = Depends(security)
) -> Optional[User]:
    """获取可选的当前用户（开发环境使用）"""
    try:
        # 检查是否跳过认证
        if hasattr(request, 'state') and hasattr(request.state, 'skip_auth') and request.state.skip_auth:
            # 返回默认用户
            return User(
                id="default_user",
                username="default_user",
                email="default@example.com",
                is_active=True,
                is_superuser=False
            )
        
        # 正常认证流程
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        username: str = payload.get("sub")
        if username is None:
            return None
        
        # 这里应该从数据库获取用户信息
        # 为了简化，返回一个模拟用户
        return User(
            id=username,
            username=username,
            email=f"{username}@example.com",
            is_active=True,
            is_superuser=False
        )
    except JWTError:
        return None 