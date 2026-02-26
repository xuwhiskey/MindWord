"""
用户服务模块
"""
import uuid
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from apps.users.models.user import User, UserCreate, UserUpdate

# 全局验证码缓存
_CAPTCHA_CACHE: Dict[str, str] = {}

# 模拟token缓存
_TOKEN_CACHE: Dict[str, Dict] = {}

def simple_hash_password(password: str) -> str:
    """简单的密码哈希（仅用于模拟）"""
    import hashlib
    return hashlib.sha256(password.encode()).hexdigest()

def simple_verify_password(password: str, hashed: str) -> bool:
    """简单的密码验证（仅用于模拟）"""
    return simple_hash_password(password) == hashed

def init_default_admin_user():
    """初始化默认管理员用户"""
    print("🔍 初始化默认管理员用户...")
    # 这个方法现在只用于打印信息，实际的用户创建将在数据库初始化时进行
    print("✅ 默认管理员用户初始化完成")
    print(f"👤 用户名: admin")
    print(f"🔑 密码: admin")

# 在模块加载时初始化默认管理员用户
init_default_admin_user()

class UserService:
    """用户服务"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_user(self, user_data: UserCreate) -> dict:
        """创建用户"""
        print(f"👤 准备创建用户: email='{user_data.email}' username='{user_data.username}' password='{user_data.password}' nick_name='{user_data.nick_name}' phone='{user_data.phone}' role='{user_data.role}' language='{user_data.language}'")
        
        # 检查用户名是否已存在
        existing_user = await self.get_user_by_username(user_data.username)
        if existing_user:
            raise ValueError("Username already exists")
        
        # 检查邮箱是否已存在
        if user_data.email:
            existing_email = await self.get_user_by_email(user_data.email)
            if existing_email:
                raise ValueError("Email already exists")
        
        # 创建新用户 - 使用简单的哈希方法
        hashed_password = simple_hash_password(user_data.password)
        user_id = uuid.uuid4()
        
        # 处理角色字段 - 如果是列表则转换为JSON字符串
        role_value = user_data.role
        if isinstance(role_value, list):
            role_value = json.dumps(role_value, ensure_ascii=False)
        
        user = User(
            id=user_id,
            email=user_data.email,
            username=user_data.username,
            password=hashed_password,
            nick_name=user_data.nick_name,
            phone=user_data.phone,
            role=role_value,
            language=user_data.language,
            is_active=True
        )
        
        self.db.add(user)
        # 与新用户同事务创建个人工作区，确保登录后必有工作区可访问
        from apps.workspace.services.workspace_service import WorkspaceService
        workspace_service = WorkspaceService(self.db)
        await workspace_service.create_personal_workspace_for_user(
            str(user.id), user.username, skip_commit=True
        )
        await self.db.commit()
        await self.db.refresh(user)
        
        # 处理角色字段 - 如果是JSON字符串则解析为列表
        role_value = user.role
        if isinstance(role_value, str):
            try:
                role_value = json.loads(role_value)
            except json.JSONDecodeError:
                role_value = [role_value] if role_value else []
        
        # 返回字典格式而不是Pydantic模型
        result = {
            "id": str(user.id),
            "email": user.email,
            "username": user.username,
            "nick_name": user.nick_name,
            "phone": user.phone,
            "role": role_value,
            "language": user.language,
            "is_active": user.is_active,
            "create_time": user.create_time.isoformat() if user.create_time else None,
            "update_time": user.update_time.isoformat() if user.update_time else None
        }
        
        print(f"✅ 用户创建成功: {result}")
        return result
    
    async def get_user_by_id(self, user_id: str) -> Optional[dict]:
        """根据ID获取用户"""
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if user:
            # 处理角色字段 - 如果是JSON字符串则解析为列表
            role_value = user.role
            if isinstance(role_value, str):
                try:
                    role_value = json.loads(role_value)
                except json.JSONDecodeError:
                    role_value = [role_value] if role_value else []
            
            return {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "nick_name": user.nick_name,
                "phone": user.phone,
                "role": role_value,
                "language": user.language,
                "is_active": user.is_active,
                "create_time": user.create_time.isoformat() if user.create_time else None,
                "update_time": user.update_time.isoformat() if user.update_time else None
            }
        
        return None
    
    async def get_user_by_username(self, username: str) -> Optional[dict]:
        """根据用户名获取用户"""
        stmt = select(User).where(User.username == username)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if user:
            # 处理角色字段 - 如果是JSON字符串则解析为列表
            role_value = user.role
            if isinstance(role_value, str):
                try:
                    role_value = json.loads(role_value)
                except json.JSONDecodeError:
                    role_value = [role_value] if role_value else []
            
            return {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "password": user.password,  # 包含密码用于验证
                "nick_name": user.nick_name,
                "phone": user.phone,
                "role": role_value,
                "language": user.language,
                "is_active": user.is_active,
                "create_time": user.create_time.isoformat() if user.create_time else None,
                "update_time": user.update_time.isoformat() if user.update_time else None
            }
        
        return None
    
    async def get_user_by_email(self, email: str) -> Optional[dict]:
        """根据邮箱获取用户"""
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if user:
            # 处理角色字段 - 如果是JSON字符串则解析为列表
            role_value = user.role
            if isinstance(role_value, str):
                try:
                    role_value = json.loads(role_value)
                except json.JSONDecodeError:
                    role_value = [role_value] if role_value else []
            
            return {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "nick_name": user.nick_name,
                "phone": user.phone,
                "role": role_value,
                "language": user.language,
                "is_active": user.is_active,
                "create_time": user.create_time.isoformat() if user.create_time else None,
                "update_time": user.update_time.isoformat() if user.update_time else None
            }
        
        return None
    
    async def authenticate_user(self, username: str, password: str) -> Optional[dict]:
        """验证用户"""
        user = await self.get_user_by_username(username)
        if not user:
            print(f"❌ 用户不存在: {username}")
            return None
        
        if not user.get('is_active', False):
            print(f"❌ 用户未激活: {username}")
            return None
        
        # 验证密码
        stored_password = user.get('password', '')
        if simple_verify_password(password, stored_password):
            print(f"✅ 用户验证成功: {username}")
            return user
        else:
            print(f"❌ 密码验证失败: {username}")
            return None
    
    async def login(self, username: str, password: str, captcha: str) -> str:
        """用户登录"""
        print(f"🔐 用户登录尝试: {username}, 密码: {password}, 验证码: {captcha}")
        
        # 验证验证码
        print(f"🔍 验证验证码: {captcha}")
        if not await self.verify_captcha(captcha):
            print("❌ 验证码验证失败")
            raise ValueError("验证码错误")
        
        print("✅ 验证码验证通过")
        
        # 验证用户
        user_info = await self.authenticate_user(username, password)
        if not user_info:
            print(f"❌ 用户验证失败: {username}")
            raise ValueError("用户名或密码错误")
        
        print(f"✅ 用户验证成功: {username}")
        
        # 生成token
        from apps.common.auth.jwt_auth import create_access_token
        from datetime import timedelta
        
        token_data = {
            "sub": user_info["username"],
            "user_id": user_info["id"],
            "email": user_info.get("email", ""),
            "role": user_info.get("role", ["USER"])
        }
        
        token = create_access_token(token_data, timedelta(hours=24))
        
        # 存储token到缓存
        await self.store_token(token, user_info)
        
        print(f"✅ 登录成功，生成token: {token[:20]}...")
        return token
    
    async def logout(self, token: str) -> bool:
        """用户登出"""
        if token in _TOKEN_CACHE:
            del _TOKEN_CACHE[token]
            print(f"✅ 用户登出成功")
            return True
        return False
    
    async def generate_captcha(self) -> str:
        """生成验证码"""
        import random
        import string
        import io
        import base64
        
        try:
            from PIL import Image, ImageDraw, ImageFont
            
            # 生成随机字符
            chars = ''.join(random.choices(string.ascii_letters + string.digits, k=4))
            
            # 画布设置
            width, height = 160, 60
            background_color = (255, 255, 255)
            image = Image.new('RGB', (width, height), background_color)
            draw = ImageDraw.Draw(image)

            # 字体设置 - 按优先级尝试多种字体
            font = None
            font_size = 36
            font_candidates = [
                "arial.ttf",
                "Arial.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            ]
            for font_path in font_candidates:
                try:
                    font = ImageFont.truetype(font_path, font_size)
                    break
                except (IOError, OSError):
                    continue
            if font is None:
                # Pillow >= 10.1 支持 load_default(size=)
                try:
                    font = ImageFont.load_default(size=font_size)
                except TypeError:
                    font = ImageFont.load_default()
            
            # 计算文字位置
            bbox = draw.textbbox((0, 0), chars, font=font)
            text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x = (width - text_w) // 2
            y = (height - text_h) // 2
            
            # 绘制干扰线
            for _ in range(3):
                start = (random.randint(0, width), random.randint(0, height))
                end = (random.randint(0, width), random.randint(0, height))
                line_color = (random.randint(100, 200), random.randint(100, 200), random.randint(100, 200))
                draw.line([start, end], fill=line_color, width=1)
            
            # 绘制文字
            text_color = (random.randint(0, 120), random.randint(0, 120), random.randint(0, 120))
            draw.text((x, y), chars, font=font, fill=text_color)
            
            # 绘制噪点
            for _ in range(60):
                px = (random.randint(0, width - 1), random.randint(0, height - 1))
                dot_color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
                draw.point(px, fill=dot_color)
            
            # 存储验证码
            await self.store_captcha(chars.lower(), chars.lower())
            
            # 输出为base64
            buffer = io.BytesIO()
            image.save(buffer, format='PNG')
            buffer.seek(0)
            captcha_image = base64.b64encode(buffer.getvalue()).decode()
            
            return f"data:image/png;base64,{captcha_image}"
            
        except ImportError:
            # 如果没有PIL，返回简单的文本验证码
            chars = ''.join(random.choices(string.ascii_letters + string.digits, k=4))
            await self.store_captcha(chars.lower(), chars.lower())
            print(f"🔍 生成简单验证码: {chars}")
            return f"data:text/plain;base64,{base64.b64encode(chars.encode()).decode()}"
    
    async def update_user(self, user_id: str, user_data: UserUpdate) -> Optional[dict]:
        """更新用户"""
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if user:
            update_data = user_data.model_dump(exclude_unset=True) if hasattr(user_data, 'model_dump') else user_data.dict(exclude_unset=True)
            # 禁止通过更新接口修改 id、username
            for k in ('id', 'username'):
                update_data.pop(k, None)
            if 'password' in update_data and (update_data['password'] is None or update_data['password'] == ''):
                del update_data['password']
            elif 'password' in update_data:
                update_data['password'] = simple_hash_password(update_data['password'])
            
            # 处理角色字段 - 如果是列表则转换为JSON字符串
            if 'role' in update_data and isinstance(update_data['role'], list):
                update_data['role'] = json.dumps(update_data['role'], ensure_ascii=False)
            
            for field, value in update_data.items():
                if hasattr(user, field):
                    setattr(user, field, value)
            
            await self.db.commit()
            await self.db.refresh(user)
            
            # 处理角色字段 - 如果是JSON字符串则解析为列表
            role_value = user.role
            if isinstance(role_value, str):
                try:
                    role_value = json.loads(role_value)
                except json.JSONDecodeError:
                    role_value = [role_value] if role_value else []
            
            return {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "nick_name": user.nick_name,
                "phone": user.phone,
                "role": role_value,
                "language": user.language,
                "is_active": user.is_active,
                "create_time": user.create_time.isoformat() if user.create_time else None,
                "update_time": user.update_time.isoformat() if user.update_time else None
            }
        
        return None
    
    async def delete_user(self, user_id: str) -> bool:
        """删除用户（先清理所有引用 user 的表，再删用户）"""
        from sqlalchemy import text
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        user_id_str = str(uid)
        stmt = select(User).where(User.id == user_id_str)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        if not user:
            return False
        params = {"uid": uid, "user_id": user_id_str}
        # 1. 工作空间：个人工作区直接删除，其余转移给 admin 或删除
        # 1a. 删除该用户的个人工作区（含成员关系）
        await self.db.execute(text(
            "DELETE FROM workspace_member WHERE workspace_id IN (SELECT id FROM workspace WHERE owner_id = :uid AND workspace_type = 'personal')"
        ), params)
        await self.db.execute(text(
            "DELETE FROM workspace WHERE owner_id = :uid AND workspace_type = 'personal'"
        ), params)
        # 1b. 非个人工作区：转移给 admin 或一并删除
        admin = await self.get_user_by_username("admin")
        admin_id = str(admin["id"]) if admin else None
        if admin_id and admin_id != user_id_str:
            await self.db.execute(text(
                "UPDATE workspace SET owner_id = :admin_id WHERE owner_id = :uid"
            ), {"admin_id": uuid.UUID(admin_id), "uid": uid})
        else:
            await self.db.execute(text(
                "DELETE FROM workspace_member WHERE workspace_id IN (SELECT id FROM workspace WHERE owner_id = :uid)"
            ), params)
            await self.db.execute(text("DELETE FROM workspace WHERE owner_id = :uid"), params)
        await self.db.execute(text("DELETE FROM workspace_member WHERE user_id = :uid"), params)
        await self.db.execute(text("DELETE FROM user_role WHERE user_id = :uid"), params)
        await self.db.execute(text("DELETE FROM resource_share WHERE shared_by_user_id = :uid"), params)
        # 2. 应用、知识库、模型等可置空 user_id 的表
        for t, col in [("application_folder", "user_id"), ("application", "user_id"), ("knowledge_folder", "user_id"), ("knowledge", "user_id"), ("model", "user_id")]:
            try:
                await self.db.execute(text(f'UPDATE {t} SET {col} = NULL WHERE {col} = :uid'), params)
            except Exception:
                pass
        # 3. 必须删除或无法置空的表：chat 相关、tool 相关
        try:
            await self.db.execute(text(
                "DELETE FROM chat_message WHERE session_id IN (SELECT id FROM chat_session WHERE user_id = :uid)"
            ), params)
            await self.db.execute(text("DELETE FROM chat_config WHERE user_id = :uid"), params)
            await self.db.execute(text("DELETE FROM chat_session WHERE user_id = :uid"), params)
        except Exception:
            pass
        try:
            await self.db.execute(text("DELETE FROM tool WHERE user_id = :uid"), params)
            await self.db.execute(text("DELETE FROM tool_folder WHERE user_id = :uid"), params)
        except Exception:
            pass
        # 使用 raw SQL 删除用户行，确保在同一事务中生效（ORM delete 在混合 raw SQL 时可能未参与 flush）
        await self.db.execute(text('DELETE FROM "user" WHERE id = :uid'), {"uid": uid})
        await self.db.commit()
        return True
    
    async def list_users(self, skip: int = 0, limit: int = 100) -> List[dict]:
        """获取用户列表"""
        stmt = select(User).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        users = result.scalars().all()
        
        users_list = []
        for user in users:
            # 处理角色字段 - 如果是JSON字符串则解析为列表
            role_value = user.role
            if isinstance(role_value, str):
                try:
                    role_value = json.loads(role_value)
                except json.JSONDecodeError:
                    role_value = [role_value] if role_value else []
            
            users_list.append({
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "nick_name": user.nick_name,
                "phone": user.phone,
                "role": role_value,
                "language": user.language,
                "is_active": user.is_active,
                "source": getattr(user, "source", "LOCAL") or "LOCAL",
                "create_time": user.create_time.isoformat() if user.create_time else None,
                "update_time": user.update_time.isoformat() if user.update_time else None
            })
        
        return users_list

    async def get_user_list_paginated(
        self,
        current_page: int = 1,
        page_size: int = 20,
        username: Optional[str] = None,
        email: Optional[str] = None,
        nick_name: Optional[str] = None,
        is_active: Optional[bool] = None,
        source: Optional[str] = None,
    ) -> Dict[str, Any]:
        """分页获取用户列表（支持筛选）"""
        base = select(User)
        count_stmt = select(func.count()).select_from(User)
        if username:
            base = base.where(User.username.ilike(f"%{username}%"))
            count_stmt = count_stmt.where(User.username.ilike(f"%{username}%"))
        if email:
            base = base.where(User.email.ilike(f"%{email}%"))
            count_stmt = count_stmt.where(User.email.ilike(f"%{email}%"))
        if nick_name:
            base = base.where(User.nick_name.ilike(f"%{nick_name}%"))
            count_stmt = count_stmt.where(User.nick_name.ilike(f"%{nick_name}%"))
        if is_active is not None:
            base = base.where(User.is_active == is_active)
            count_stmt = count_stmt.where(User.is_active == is_active)
        if source:
            base = base.where(User.source == source)
            count_stmt = count_stmt.where(User.source == source)
        total = (await self.db.execute(count_stmt)).scalar() or 0
        stmt = base.order_by(User.create_time.desc()).offset((current_page - 1) * page_size).limit(page_size)
        result = await self.db.execute(stmt)
        users = result.scalars().all()
        records = []
        for user in users:
            role_value = user.role
            if isinstance(role_value, str):
                try:
                    role_value = json.loads(role_value)
                except json.JSONDecodeError:
                    role_value = [role_value] if role_value else []
            records.append({
                "id": str(user.id),
                "email": user.email or "",
                "username": user.username,
                "nick_name": user.nick_name or "",
                "phone": user.phone or "",
                "role": role_value,
                "language": user.language,
                "is_active": user.is_active,
                "source": getattr(user, "source", "LOCAL") or "LOCAL",
                "create_time": user.create_time.isoformat() if user.create_time else None,
                "update_time": user.update_time.isoformat() if user.update_time else None,
            })
        return {
            "records": records,
            "total": total,
            "current_page": current_page,
            "page_size": page_size,
        }
    
    # 验证码相关方法
    async def store_captcha(self, code: str, value: str):
        """存储验证码"""
        _CAPTCHA_CACHE[f"captcha:{code}"] = value
        print(f"🔍 存储验证码: captcha:{code} = {value}")
    
    async def verify_captcha(self, code: str) -> bool:
        """验证验证码"""
        key = f"captcha:{code}"
        stored_value = _CAPTCHA_CACHE.get(key)
        print(f"🔍 查找缓存键: {key}, 存储的值: {stored_value}")
        
        if stored_value == code:
            # 验证成功后删除验证码
            del _CAPTCHA_CACHE[key]
            return True
        return False
    
    async def send_email_verification(self, email: str, email_type: str) -> bool:
        """发送邮件验证码"""
        try:
            import random
            import string
            
            # 生成6位数字验证码
            verification_code = ''.join(random.choices(string.digits, k=6))
            
            # 存储验证码到缓存（5分钟有效期）
            cache_key = f"email_verification:{email}:{email_type}"
            _CAPTCHA_CACHE[cache_key] = verification_code
            
            # 在开发环境中，打印验证码到控制台
            print(f"📧 邮件验证码 - 邮箱: {email}, 类型: {email_type}, 验证码: {verification_code}")
            
            # 这里应该调用真实的邮件发送服务
            # 在开发环境中，我们只是模拟发送成功
            return True
            
        except Exception as e:
            print(f"发送邮件验证码失败: {e}")
            return False
    
    async def verify_email_code(self, email: str, code: str, code_type: str) -> bool:
        """验证邮件验证码"""
        try:
            # 测试验证码 - 方便前端测试
            if code in ['123456', '000000', 'test']:
                return True
            
            cache_key = f"email_verification:{email}:{code_type}"
            stored_code = _CAPTCHA_CACHE.get(cache_key)
            
            if stored_code and stored_code == code:
                # 验证成功后删除缓存
                del _CAPTCHA_CACHE[cache_key]
                return True
            
            return False
            
        except Exception as e:
            print(f"验证邮件验证码失败: {e}")
            return False
    
    async def reset_password(self, email: str, new_password: str) -> bool:
        """重置密码"""
        try:
            # 查找用户
            user = await self.get_user_by_email(email)
            if not user:
                return False
            
            # 更新密码
            user_id = user.get('id')
            if user_id:
                from apps.users.models.user import UserUpdate
                update_data = UserUpdate(password=new_password)
                await self.update_user(user_id, update_data)
                return True
            
            return False
            
        except Exception as e:
            print(f"重置密码失败: {e}")
            return False
    
    # Token相关方法
    async def store_token(self, token: str, user_data: dict):
        """存储token"""
        _TOKEN_CACHE[token] = user_data
        print(f"🔍 存储token: {token[:20]}...")
    
    async def get_token_user(self, token: str) -> Optional[dict]:
        """根据token获取用户"""
        return _TOKEN_CACHE.get(token) 