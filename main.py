#!/usr/bin/env python
"""
MindWord FastAPI主应用文件
整合apps文件夹中的所有模块
"""
import os
import asyncio
import logging
from logging.handlers import TimedRotatingFileHandler
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.routing import APIRoute

# 导入路由
from apps.users.routes import router as users_router
from apps.application.routes import router as application_router
from apps.knowledge.routes import router as knowledge_router
from apps.tools.routes import router as tools_router
from apps.models_provider.routes import router as models_provider_router, compat_router as models_provider_compat_router
from apps.folders.routes import router as folders_router
from apps.chat.routes import router as chat_router
from apps.chat.user_routes import router as chat_user_router
from apps.oss.routes import router as oss_router
from apps.system_manage.routes import router as system_manage_router
from apps.workspace.routes import router as workspace_router
from apps.dashboard.routes import router as dashboard_router
from apps.feishu.routes import router as feishu_router
from apps.skills.routes import router as skills_router
from apps.license.routes import router as license_router
from apps.workflow_template.routes import router as workflow_template_router

# 导入中间件
from apps.common.middleware.auth_middleware import AuthMiddleware

# 导入异常处理器
from apps.common.exception.handlers import init_exception_handlers

# ==================== 日志配置区域 ====================
def setup_logging():
    """配置日志：按天轮转，保留3天"""
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_file_path = os.path.join(log_dir, "mindword.log")

    # 创建日志格式器
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(name)s - %(message)s'
    )

    # 1. 文件处理器：每天午夜轮转，保留3天
    file_handler = TimedRotatingFileHandler(
        filename=log_file_path,
        when="midnight",
        interval=1,
        backupCount=3,  # 仅保留3个备份文件
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.suffix = "%Y-%m-%d"  # 轮转后的文件名后缀

    # 2. 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # 配置根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # 清除旧的处理器（避免重复日志）
    if root_logger.handlers:
        root_logger.handlers.clear()
        
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # 获取当前模块的 logger
    return logging.getLogger("MindWord")

# 初始化日志
logger = setup_logging()
# 抑制 watchfiles 的 change detected 日志
logging.getLogger("watchfiles.main").setLevel(logging.WARNING)
# ====================================================

# 设置环境变量默认值（不会覆盖 docker-compose 等外部传入的环境变量）
os.environ.setdefault("DEBUG", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:postgrespwd@127.0.0.1:5433/db-default")
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "5433")
os.environ.setdefault("DB_USER", "postgres")
os.environ.setdefault("DB_PASSWORD", "postgrespwd")
os.environ.setdefault("DB_NAME", "db-default")
os.environ.setdefault("USE_MOCK_DATABASE", "false")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("API_HOST", "0.0.0.0")
os.environ.setdefault("API_PORT", "8000")

# 确保数据库连接可用
logger.info("🔍 检查数据库连接配置...")
logger.info(f"📊 数据库URL: {os.environ['DATABASE_URL']}")
logger.info(f"🔧 使用模拟数据库: {os.environ['USE_MOCK_DATABASE']}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("Starting up MindWord API...")
    
    # 打印所有注册的路由，帮助调试 404 问题
    # logger.info("=" * 30 + " 注册路由列表 " + "=" * 30)
    # for route in app.routes:
    #     if isinstance(route, APIRoute):
    #         logger.info(f"🛣️  Path: {route.path:<50} | Method: {route.methods}")
    # logger.info("=" * 80)

    # 初始化应用组件（Redis、认证等）
    try:
        from apps.knowledge.services.app_initializer import app_initializer
        await app_initializer.initialize()
        logger.info("✅ 应用组件初始化完成")
    except Exception as e:
        logger.error(f"❌ 应用组件初始化失败: {e}")
    
    # 初始化数据库
    try:
        from apps.common.database.database import init_db
        await init_db()
        logger.info("✅ 数据库初始化完成")

        # 初始化工作空间模块
        try:
            from apps.workspace.migrations.create_workspace_tables import create_workspace_tables
            await create_workspace_tables()
            logger.info("✅ 工作空间模块初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ 工作空间模块初始化失败: {e}")
            logger.info("🔧 应用将继续启动，但工作空间功能可能不可用")

        # 初始化 RBAC 与资源分享表
        try:
            from apps.system_manage.migrations.create_rbac_and_resource_share_tables import create_rbac_and_resource_share_tables
            await create_rbac_and_resource_share_tables()
            logger.info("✅ RBAC 与资源分享表初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ RBAC 表初始化失败: {e}")
            logger.info("🔧 应用将继续启动，但角色/权限功能可能不可用")
        
        # 初始化应用相关表
        try:
            from apps.application.migrations.create_application_tables import create_application_tables
            await create_application_tables()
            logger.info("✅ 应用相关表初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ 应用相关表初始化失败: {e}")
            logger.info("🔧 应用将继续启动，但应用功能可能不可用")
        
        # 初始化知识库文件夹表
        try:
            from apps.knowledge.migrations.create_knowledge_tables import create_knowledge_tables
            await create_knowledge_tables()
            logger.info("✅ 知识库文件夹表初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ 知识库文件夹表初始化失败: {e}")
            logger.info("🔧 应用将继续启动，但知识库文件夹功能可能不可用")
        
        # 初始化工具文件夹表
        try:
            from apps.tools.migrations.create_tool_tables import create_tool_tables
            await create_tool_tables()
            logger.info("✅ 工具文件夹表初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ 工具文件夹表初始化失败: {e}")
            logger.info("🔧 应用将继续启动，但工具文件夹功能可能不可用")

        # 初始化长期记忆表
        try:
            from apps.application.migrations.create_memory_tables import create_memory_tables
            await create_memory_tables()
            logger.info("✅ 长期记忆表初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ 长期记忆表初始化失败: {e}")
            logger.info("🔧 应用将继续启动，但长期记忆功能可能不可用")

        # 初始化 License 授权表
        try:
            from apps.license.migrations.create_license_table import create_license_table
            await create_license_table()
            logger.info("✅ License 授权表初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ License 表初始化失败: {e}")
            logger.info("🔧 应用将继续启动，但授权功能可能不可用")

        # 初始化工作流模板表
        try:
            from apps.workflow_template.migrations.create_workflow_template_table import create_workflow_template_table
            await create_workflow_template_table()
            logger.info("✅ 工作流模板表初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ 工作流模板表初始化失败: {e}")
            logger.info("🔧 应用将继续启动，但工作流模板功能可能不可用")

        # 清理软删除的聊天会话（is_active=False 的记录及其消息）
        try:
            from apps.common.database.database import AsyncSessionLocal
            from apps.chat.models.chat import ChatSession, ChatMessage
            from sqlalchemy import delete, select
            async with AsyncSessionLocal() as cleanup_db:
                # 1. 找到所有软删除的 session id
                result = await cleanup_db.execute(
                    select(ChatSession.id).where(ChatSession.is_active == False)
                )
                deleted_ids = [row[0] for row in result.fetchall()]
                if deleted_ids:
                    # 2. 删除这些 session 下的所有消息
                    await cleanup_db.execute(
                        delete(ChatMessage).where(ChatMessage.session_id.in_(deleted_ids))
                    )
                    # 3. 删除 session 本身
                    await cleanup_db.execute(
                        delete(ChatSession).where(ChatSession.id.in_(deleted_ids))
                    )
                    await cleanup_db.commit()
                    logger.info(f"🧹 已清理 {len(deleted_ids)} 条软删除的聊天会话")
                else:
                    logger.info("✅ 无需清理软删除数据")
        except Exception as e:
            logger.warning(f"⚠️ 清理软删除数据失败: {e}")

    except Exception as e:
        logger.error(f"❌ 数据库初始化失败: {e}")
        logger.info("🔧 请确保PostgreSQL服务正在运行")
    
    # 启动资源管理器
    resource_manager_task = None
    try:
        from apps.knowledge.services.resource_manager import initialize_resource_manager
        resource_manager_task = asyncio.create_task(initialize_resource_manager())
        logger.info("✅ 资源管理器已启动")
    except Exception as e:
        logger.warning(f"⚠️ 资源管理器启动失败: {e}")

    # 从配置文件启动飞书集成
    try:
        from apps.feishu.routes import startup_from_config as feishu_startup
        await feishu_startup()
    except Exception as e:
        logger.warning(f"⚠️ 飞书集成启动失败: {e}")
    
    yield
    logger.info("Shutting down...")

    # 关闭飞书 WebSocket 长连接
    try:
        from apps.feishu.services.feishu_ws import stop_all_ws_clients
        stop_all_ws_clients()
        logger.info("🔌 飞书WS连接已关闭")
    except Exception as e:
        logger.warning(f"⚠️ 关闭飞书WS连接时出错: {e}")

    # 关闭资源管理器
    try:
        from apps.knowledge.services.resource_manager import shutdown_resource_manager
        shutdown_resource_manager()
        if resource_manager_task:
            resource_manager_task.cancel()
            try:
                await resource_manager_task
            except asyncio.CancelledError:
                pass
        logger.info("🧹 资源管理器已关闭")
    except Exception as e:
        logger.warning(f"⚠️ 关闭资源管理器时出错: {e}")
    
    # 关闭数据库连接
    try:
        from apps.common.database.init_db import close_database
        await close_database()
        logger.info("🔌 数据库连接已关闭")
    except Exception as e:
        logger.warning(f"⚠️ 关闭数据库连接时出错: {e}")
    
    # 关闭Redis连接
    try:
        from apps.knowledge.services.global_redis import get_worker_mixed_redis_manager
        redis_manager = get_worker_mixed_redis_manager()
        await redis_manager.close_connections()
        logger.info("🔌 Redis连接已关闭")
    except Exception as e:
        logger.warning(f"⚠️ 关闭Redis连接时出错: {e}")


def create_app() -> FastAPI:
    """创建FastAPI应用"""
    app = FastAPI(
        title="MindWorld API",
        description="MindWorld API Documentation",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan
    )
    
    # 环境判断
    is_production = os.getenv("ENVIRONMENT") == "production"
    
    # 配置允许的域名列表
    if is_production:
        # 生产环境 - 严格限制
        allow_origins = [
            "https://your-production-domain.com",  # 替换为你的生产域名
            "https://www.your-production-domain.com",  # 替换为你的生产域名
        ]
    else:
        # 开发环境 - 允许本地开发
        allow_origins = [
            "http://localhost:3000",
            "http://localhost:8080", 
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8080",
            "http://127.0.0.1:5173",
            "http://localhost:8000",  # 允许同源访问
            "http://127.0.0.1:8000",  # 允许同源访问
        ]
    
    # 添加CORS中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],  # 明确列出方法
        allow_headers=[
            "Authorization", 
            "Content-Type", 
            "Accept", 
            "Origin",
            "X-Requested-With",
            "X-CSRF-Token",
            "Access-Control-Request-Headers",
            "Access-Control-Request-Method"
        ],
        expose_headers=["*"],  # 允许前端访问所有响应头
        max_age=600  # 预检请求缓存时间（秒）
    )
    
    # GZip压缩中间件
    # app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # 认证中间件：正常模式下一律启用（可通过 DISABLE_AUTH_MIDDLEWARE=1 关闭以便本地调试）
    if os.getenv("DISABLE_AUTH_MIDDLEWARE", "").strip().lower() in ("1", "true", "yes"):
        logger.warning("⚠️  认证中间件已通过 DISABLE_AUTH_MIDDLEWARE 禁用")
    else:
        app.add_middleware(AuthMiddleware)
        logger.info("🔐 认证中间件已启用（正常模式）")
    
    # 初始化异常处理器
    init_exception_handlers(app)
    
    # 添加健康检查端点
    @app.get("/health", tags=["Health"])
    async def health_check():
        return {
            "status": "healthy", 
            "environment": "production" if is_production else "development",
            "cors_enabled": True,
            "allowed_origins": allow_origins
        }
    
    # 添加CORS信息端点（用于调试）
    @app.get("/cors-info", tags=["Debug"])
    async def cors_info(request: Request):
        return {
            "origin": request.headers.get("origin"),
            "user_agent": request.headers.get("user-agent"),
            "allowed_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
            "allowed_headers": [
                "Authorization", "Content-Type", "Accept", "Origin",
                "X-Requested-With", "X-CSRF-Token"
            ]
        }
    
    return app


app = create_app()


# ==================== 开发环境认证绕过（仅当显式禁用认证中间件时生效） ====================

@app.middleware("http")
async def dev_auth_bypass(request: Request, call_next):
    """仅在 DISABLE_AUTH_MIDDLEWARE=1 时注入模拟 Token，正常模式下不生效"""
    try:
        if os.getenv("DISABLE_AUTH_MIDDLEWARE", "").strip().lower() not in ("1", "true", "yes"):
            return await call_next(request)
        bypass_paths = [
            "/admin/api/knowledge/workspace/",
            "/admin/api/tool/workspace/",
            "/admin/api/application/workspace/",
            "/admin/api/workspace/workspace/",
            "/admin/api/workspace/"
        ]
        path = request.url.path
        if any(bypass_path in path for bypass_path in bypass_paths):
            request.headers.__dict__["_list"].append(
                (b"authorization", b"Bearer dev-token")
            )
        return await call_next(request)
    except Exception as e:
        logger.error(f"⚠️ dev_auth_bypass中间件错误: {e}")
        return JSONResponse(status_code=500, content={"detail": "Internal server error in middleware"})


@app.get("/")
async def root():
    """根路径"""
    return {"message": "MindWord API", "version": "2.0.0"}


# ==================== 注册路由 ====================

# 1. 管理后台API路由 (保持不变)
app.include_router(users_router, prefix="/admin/api")
app.include_router(workspace_router, prefix="/admin/api")
app.include_router(folders_router, prefix="/admin/api")
app.include_router(application_router, prefix="/admin/api")
app.include_router(knowledge_router, prefix="/admin/api")
# knowledge_compat_router 已移除：前端仅使用 /admin/api，根路径兼容路由无人使用
app.include_router(tools_router, prefix="/admin/api")
app.include_router(models_provider_router, prefix="/admin/api")
app.include_router(models_provider_compat_router, prefix="/admin/api")

# One-API 配置接口已统一放在 models_provider.routes（GET/PUT/POST /model/provider/oneapi/config|test），此处不再重复注册
app.include_router(chat_router, prefix="/admin/api")
app.include_router(oss_router, prefix="/admin/api")
app.include_router(system_manage_router, prefix="/admin/api")
app.include_router(dashboard_router, prefix="/admin/api")
app.include_router(feishu_router, prefix="/admin/api")
app.include_router(skills_router, prefix="/admin/api")
app.include_router(license_router, prefix="/admin/api")
app.include_router(workflow_template_router, prefix="/admin/api")

# 2. SSE路由
from apps.knowledge.routes import router as sse_router
app.include_router(sse_router, prefix="", tags=["SSE实时通信"])

# 3. 聊天 API：仅保留管理端 /admin/api 与聊天端 /chat/api，避免重复注册
app.include_router(chat_router, prefix="/chat/api", tags=["聊天管理"])

# 聊天端文件上传
app.include_router(oss_router, prefix="/chat/api", tags=["聊天文件存储"])

# 公开的文件下载端点（无需认证，用于AI生成的文档下载链接）
from fastapi.responses import FileResponse as _FileResponse
from pathlib import Path as _Path
_PUBLIC_UPLOAD_DIR = _Path(__file__).resolve().parent / "apps" / "oss" / "uploads"

@app.get("/oss/file/{file_id}")
async def public_file_download(file_id: str):
    """公开文件下载（用于AI回答中的文档下载链接）"""
    path = _PUBLIC_UPLOAD_DIR / file_id
    if not path.is_file():
        from fastapi import HTTPException as _HTTPException
        raise _HTTPException(status_code=404, detail="文件不存在")
    ct_path = _PUBLIC_UPLOAD_DIR / f"{file_id.rsplit('.', 1)[0] if '.' in file_id else file_id}.content_type"
    media_type = "application/octet-stream"
    if ct_path.is_file():
        media_type = ct_path.read_text(encoding="utf-8").strip() or media_type
    base_file_id = file_id.rsplit(".", 1)[0] if "." in file_id else file_id
    meta_path = _PUBLIC_UPLOAD_DIR / f"{base_file_id}.meta"
    original_name = file_id
    if meta_path.is_file():
        meta_lines = meta_path.read_text(encoding="utf-8").strip().splitlines()
        if meta_lines:
            original_name = meta_lines[0]
    return _FileResponse(path, media_type=media_type, filename=original_name)

# 聊天端用户认证
app.include_router(chat_user_router, prefix="/chat/api", tags=["聊天用户"])

# ==================== 前端静态文件（SPA 路由回退） ====================
import os as _os


class SPAStaticFiles(StaticFiles):
    """支持 SPA 路由回退的静态文件服务：未匹配到文件时返回 index.html"""

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except Exception:
            # SPA fallback: 所有未匹配的路径都返回 index.html，由前端路由处理
            return await super().get_response("index.html", scope)


if _os.path.isdir("ui/dist/admin"):
    app.mount("/admin", SPAStaticFiles(directory="ui/dist/admin", html=True), name="admin-static")
if _os.path.isdir("ui/dist/chat"):
    app.mount("/chat", SPAStaticFiles(directory="ui/dist/chat", html=True), name="chat-static")


# ==================== 启动代码 ====================
if __name__ == "__main__":
    import uvicorn
    import os
    
    # 获取环境变量
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    debug = os.getenv("DEBUG", "true").lower() == "true"
    
    logger.info(f"🚀 启动MindWord API服务器...")
    logger.info(f"📍 地址: http://{host}:{port}")
    print("=" * 50)  # 保留分隔线用于控制台视觉区分
    
    try:

        #  setup_logging 已经配置了 root logger，uvicorn 的日志也会被重定向到我们的日志文件
        uvicorn.run(
            "main:app",
            host=host,
            port=port,
            reload=debug,
            reload_excludes=["logs/*", "*.log", "*.db", "*.pyc", "__pycache__/*"] if debug else None,
            log_level="info" if debug else "warning"
        )
    except KeyboardInterrupt:
        logger.info("\n🛑 服务器已停止")
    except Exception as e:
        logger.error(f"❌ 启动失败: {e}")
        import traceback
        traceback.print_exc()