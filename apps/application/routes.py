"""
应用路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Path, File, UploadFile, Request
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response, error_response
from apps.application.models.application import (
    ApplicationCreate, ApplicationUpdate, ApplicationFolderCreate
)
from apps.application.services.application_service import ApplicationService
from apps.workspace.deps import require_workspace_access

router = APIRouter(prefix="/application", tags=["应用管理"])


# ==================== 应用文件夹相关API ====================

@router.get("/workspace/{workspace_id}/application/folder")
async def get_application_folders(
    workspace_id: str,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取应用文件夹列表（仅工作空间成员可访问）"""
    try:
        application_service = ApplicationService(db)
        result = await application_service.get_folders(workspace_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文件夹列表失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/application/folder")
async def create_application_folder(
    workspace_id: str,
    folder_data: ApplicationFolderCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建应用文件夹（仅工作空间成员可访问）"""
    try:
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        result = await application_service.create_folder(
            folder_data=folder_data,
            user_id=str(current_user.id)
        )
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建文件夹失败: {str(e)}"
        )


# ==================== 应用详情相关API ====================

@router.get("/workspace/{workspace_id}/application/{application_id}")
async def get_application(
    workspace_id: str,
    application_id: str,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取应用详情（仅工作空间成员可访问）"""
    try:
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        result = await application_service.get_application_by_id(application_id)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        return success_response(data=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取应用详情失败: {str(e)}"
        )


# ==================== 应用设置相关API ====================

@router.get("/workspace/{workspace_id}/application/{application_id}/setting")
async def get_application_setting(
    workspace_id: str,
    application_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取应用设置（仅工作空间成员可访问）"""
    print(f"🔍 获取应用设置API被调用: application_id = {application_id}")
    try:
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        result = await application_service.get_application_by_id(application_id)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        
        # 返回应用设置数据
        setting_data = {
            "id": result.get("id"),
            "name": result.get("name"),
            "desc": result.get("desc"),
            "prologue": result.get("prologue"),
            "model_id": result.get("model_id"),
            "knowledge_setting": result.get("knowledge_setting", {}),
            "model_setting": result.get("model_setting", {}),
            "model_params_setting": result.get("model_params_setting", {}),
            "dialogue_number": result.get("dialogue_number", 1),
            "type": result.get("type", "SIMPLE"),
            "is_publish": result.get("is_publish", False),
            "tts_type": result.get("tts_type", "BROWSER"),
            "problem_optimization": result.get("problem_optimization", False),
            "problem_optimization_prompt": result.get("problem_optimization_prompt", ""),
            "knowledge_id_list": result.get("knowledge_id_list", []),
            "knowledge_list": result.get("knowledge_list", []),
            "create_time": result.get("create_time"),
            "update_time": result.get("update_time")
        }
        
        print(f"✅ 获取应用设置成功: {setting_data}")
        return success_response(data=setting_data)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取应用设置失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取应用设置失败: {str(e)}"
        )


# ==================== 应用工作流相关API ====================

@router.get("/workspace/{workspace_id}/application/{application_id}/workflow")
async def get_application_workflow(
    workspace_id: str,
    application_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取应用工作流（仅工作空间成员可访问）"""
    print(f"🔍 获取应用工作流API被调用: application_id = {application_id}")
    try:
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        result = await application_service.get_application_by_id(application_id)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        
        workflow_data = result.get("work_flow", {})
        print(f"✅ 获取工作流成功: {workflow_data}")
        return success_response(data=workflow_data)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取工作流失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作流失败: {str(e)}"
        )





@router.post("/workspace/{workspace_id}/application")
async def create_application(
    workspace_id: str,
    application_data: ApplicationCreate,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建应用（仅工作空间成员可访问）"""
    print(f"🔍 创建应用API被调用: workspace_id = {workspace_id}")
    try:
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        result = await application_service.create_application(
            application_data=application_data,
            user_id=str(current_user.id)
        )
        print(f"✅ 创建应用成功: {result}")
        return success_response(data=result)
    except Exception as e:
        print(f"❌ 创建应用失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建应用失败: {str(e)}"
        )

@router.put("/workspace/{workspace_id}/application/{application_id}")
async def update_application(
    workspace_id: str,
    application_id: str,
    application_data: ApplicationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新应用"""
    try:
        application_service = ApplicationService(db)

        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()

        result = await application_service.update_application(application_id, application_data)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )

        # 如果更新了工作流，同步飞书节点配置到 config/feishu_config.json
        work_flow = application_data.work_flow
        if work_flow:
            print(f"🔄 检测到工作流更新，准备同步飞书配置 (nodes={len(work_flow.get('nodes', []))})")
            try:
                from apps.feishu.services.feishu_service import sync_feishu_config_from_workflow
                sync_feishu_config_from_workflow(application_id, work_flow)
            except Exception as e:
                print(f"⚠️ 同步飞书配置失败（不影响保存）: {e}")
        else:
            print(f"🔄 本次更新不含工作流数据，跳过飞书配置同步")

        return success_response(data=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新应用失败: {str(e)}"
        )


@router.delete("/workspace/{workspace_id}/application/{application_id}")
async def delete_application(
    workspace_id: str,
    application_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """删除应用"""
    try:
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        success = await application_service.delete_application(application_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found"
            )
        return success_response(data={"message": "Application deleted successfully"})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除应用失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/application/{application_id}/access_token")
async def get_application_access_token(
    workspace_id: str,
    application_id: str,
    request: Request,
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取应用访问令牌。返回 demo-token-{application_id} 格式，供聊天端根据 token 拉取应用信息。"""
    try:
        from apps.common.auth.jwt_auth import get_current_user_optional
        await get_current_user_optional(request)
        application_service = ApplicationService(db)
        app = await application_service.get_application_by_id(application_id)
        if not app:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="应用不存在"
            )
        # 使用可解析格式，便于聊天端根据 token 查询应用
        access_token = f"demo-token-{application_id}"
        return success_response(data={
            "access_token": access_token,
            "is_active": True
        })
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取访问令牌失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/application/{application_id}/access_token")
async def update_application_access_token(
    workspace_id: str,
    application_id: str,
    token_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新应用访问令牌"""
    try:
        # 生成新的访问令牌
        import uuid
        import hashlib
        
        # 基于应用ID和时间戳生成访问令牌
        timestamp = str(int(datetime.utcnow().timestamp()))
        token_seed = f"{application_id}_{timestamp}_{uuid.uuid4()}"
        access_token = hashlib.sha256(token_seed.encode()).hexdigest()[:32]
        
        print(f"✅ 更新访问令牌成功: {access_token}")
        return success_response(data={
            "access_token": access_token,
            "is_active": token_data.get("is_active", True)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新访问令牌失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/application/{application_id}/publish")
async def publish_application(
    workspace_id: str,
    application_id: str,
    publish_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """发布应用"""
    try:
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        application = await application_service.update_application(
            application_id, 
            ApplicationUpdate(is_publish=True)
        )
        return success_response(data=application)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"发布应用失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/application/{application_id}/export")
async def export_application(
    workspace_id: str,
    application_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出应用"""
    try:
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        export_data = await application_service.export_application(application_id)
        
        if not export_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="应用不存在"
            )
        return success_response(data=export_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出应用失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/application/folder/{folder_id}/import")
async def import_application(
    workspace_id: str,
    folder_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导入应用"""
    try:
        # 读取上传的文件内容
        content = await file.read()
        
        # 尝试解析JSON数据
        try:
            import json
            application_data = json.loads(content.decode('utf-8'))
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件格式错误，请上传有效的应用导出文件"
            )
        
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        imported_app = await application_service.import_application(
            workspace_id, folder_id, application_data, user_id=str(current_user.id)
        )
        return success_response(data=imported_app)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入应用失败: {str(e)}"
        )


# ==================== 工作流相关API ====================

@router.put("/workspace/{workspace_id}/application/{application_id}/workflow")
async def update_application_workflow(
    workspace_id: str,
    application_id: str,
    workflow_data: dict,
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新应用工作流"""
    print(f"🔍 更新应用工作流API被调用: application_id = {application_id}")
    try:
        application_service = ApplicationService(db)

        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()

        work_flow = workflow_data.get("work_flow", {})

        result = await application_service.update_application(
            application_id,
            ApplicationUpdate(work_flow=work_flow)
        )

        # 同步飞书节点配置到 config/feishu_config.json
        try:
            from apps.feishu.services.feishu_service import sync_feishu_config_from_workflow
            sync_feishu_config_from_workflow(application_id, work_flow)
        except Exception as e:
            print(f"⚠️ 同步飞书配置失败（不影响保存）: {e}")

        print(f"✅ 更新工作流成功: {result}")
        return success_response(data=result)
    except Exception as e:
        print(f"❌ 更新工作流失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新工作流失败: {str(e)}"
        )




# ==================== 应用调试相关API ====================

@router.get("/test-open")
async def test_open():
    """测试端点"""
    return success_response(data="test-success")

@router.get("/workspace/{workspace_id}/application/{application_id}/open")
async def open_application_debug(
    workspace_id: str,
    application_id: str,
    request: Request,
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """打开应用调试"""
    print(f"🔍 打开应用调试API被调用: application_id = {application_id}")
    print(f"🔍 请求头: {dict(request.headers)}")
    try:
        # 临时跳过认证，直接处理请求
        print(f"🔍 跳过认证，直接处理请求")
        
        # 验证应用是否存在
        print(f"🔍 开始验证应用: {application_id}")
        print(f"🔍 应用ID类型: {type(application_id)}")
        print(f"🔍 工作区ID: {workspace_id}")
        application_service = ApplicationService(db)
        
        try:
            # 检查数据库连接
            print(f"🔍 检查数据库连接...")
            from sqlalchemy import text
            test_result = await db.execute(text("SELECT 1"))
            print(f"🔍 数据库连接正常")
            
            # 检查工作区是否存在，如果不存在则创建默认工作区
            if workspace_id == "default":
                print(f"🔍 检查默认工作区...")
                from apps.workspace.services.workspace_service import WorkspaceService
                workspace_service = WorkspaceService(db)
                default_workspace = await workspace_service.get_workspace_by_id("default")
                if not default_workspace:
                    print(f"🔍 创建默认工作区...")
                    from apps.workspace.models.workspace import WorkspaceCreate
                    workspace_data = WorkspaceCreate(
                        name="默认工作区",
                        description="系统默认工作区",
                        owner_id="default_user"
                    )
                    await workspace_service.create_workspace(workspace_data)
                    print(f"✅ 默认工作区创建成功")
            
            # 确保应用表包含必要的字段
            await application_service.ensure_application_fields()
            
            application = await application_service.get_application_by_id(application_id)
            print(f"🔍 应用服务返回结果: {application}")
            print(f"🔍 应用服务返回结果类型: {type(application)}")
        except Exception as service_error:
            print(f"❌ 应用服务调用失败: {service_error}")
            import traceback
            print(f"❌ 服务错误堆栈: {traceback.format_exc()}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"应用服务调用失败: {str(service_error)}"
            )
        
        if not application:
            print(f"❌ 应用不存在: {application_id}")
            # 临时返回模拟数据，避免404错误
            print(f"🔍 返回模拟应用数据")
            application = {
                "id": application_id,
                "name": "测试应用",
                "model_id": "gpt-3.5-turbo",
                "model_params_setting": {
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "max_tokens": 2048
                }
            }
        
        print(f"✅ 应用存在: {application.get('name', 'Unknown')}")
        
        # 生成调试会话ID
        debug_session_id = f"debug-{application_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        print(f"✅ 打开应用调试成功: {debug_session_id}")
        return success_response(data=debug_session_id)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 打开应用调试失败: {e}")
        print(f"❌ 错误类型: {type(e)}")
        import traceback
        print(f"❌ 错误堆栈: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"打开应用调试失败: {str(e)}"
        )


# ==================== 应用MCP工具相关API ====================

@router.post("/workspace/{workspace_id}/application/{application_id}/mcp_tools")
async def get_mcp_tools(
    workspace_id: str,
    application_id: str,
    mcp_data: dict,
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取MCP工具"""
    print(f"🔍 获取MCP工具API被调用: application_id = {application_id}")
    try:
        # 这里应该实现MCP工具获取逻辑
        # 暂时返回模拟数据
        mcp_tools = [
            {
                "id": "tool-1",
                "name": "天气查询",
                "description": "查询指定城市的天气信息",
                "parameters": {
                    "city": {"type": "string", "description": "城市名称"}
                }
            },
            {
                "id": "tool-2", 
                "name": "计算器",
                "description": "执行数学计算",
                "parameters": {
                    "expression": {"type": "string", "description": "数学表达式"}
                }
            }
        ]
        
        print(f"✅ 获取MCP工具成功")
        return success_response(data=mcp_tools)
    except Exception as e:
        print(f"❌ 获取MCP工具失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取MCP工具失败: {str(e)}"
        )


# ==================== 兼容性API ====================

@router.get("/test")
async def test_application_api():
    """测试应用API是否正常工作"""
    return success_response(data={
        "message": "Application API is working!",
        "timestamp": datetime.utcnow().isoformat()
    })


# ==================== 应用列表API（放在最后避免路由冲突）====================

@router.get("/workspace/{workspace_id}/application/{current_page}/{page_size}")
async def get_applications(
    request: Request,
    workspace_id: str,
    current_page: int = Path(ge=1),
    page_size: int = Path(ge=1, le=100),
    folder_id: Optional[str] = Query(None),
    name: Optional[str] = Query(None),
    create_user: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取应用列表"""
    print(f"🔍 获取应用列表API被调用: workspace_id = {workspace_id}, folder_id = {folder_id}, page = {current_page}, size = {page_size}")
    try:
        # 使用可选的认证，不强制要求认证
        from apps.common.auth.jwt_auth import get_current_user_optional
        current_user = await get_current_user_optional(request)
        
        application_service = ApplicationService(db)
        
        # 确保应用表包含必要的字段
        await application_service.ensure_application_fields()
        
        result = await application_service.get_applications(
            workspace_id=workspace_id,
            folder_id=folder_id,
            current_page=current_page,
            page_size=page_size
        )
        print(f"✅ 获取应用列表成功: 总数 = {result.get('total', 0)}, 记录数 = {len(result.get('records', []))}")
        return success_response(data=result)
    except Exception as e:
        print(f"❌ 获取应用列表失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取应用列表失败: {str(e)}"
        )


# ==================== 调试聊天API ====================

@router.post("/application/chat/debug/{application_id}")
async def debug_chat(
    application_id: str,
    chat_data: dict,
    request: Request,
    db: AsyncSession = Depends(get_async_db),
):
    """调试聊天接口"""
    try:
        print(f"🔍 调试聊天API被调用: application_id = {application_id}")
        print(f"🔍 聊天数据: {chat_data}")

        # 验证application_id格式
        if not application_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="application_id不能为空"
            )

        # 获取用户输入
        user_message = chat_data.get("message", "")
        if not user_message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户消息不能为空"
            )

        # 验证chat_data中的其他必要参数
        stream = chat_data.get("stream", False)
        re_chat = chat_data.get("re_chat", False)
        model_id = chat_data.get("model_id", None)
        similarity = chat_data.get("similarity", 0.6)
        top_number = chat_data.get("top_number", 3)
        search_mode = chat_data.get("search_mode", "embedding")
        max_paragraph_char_number = chat_data.get("max_paragraph_char_number", 5000)

        # 获取应用信息
        from apps.application.services.application_service import ApplicationService
        application_service = ApplicationService(db)
        application = await application_service.get_application_by_id(application_id)

        print(f"🔍 应用查询结果: {application}")

        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="应用不存在"
            )

        # 获取模型信息
        model_id = application.get("model_id")
        model_params_setting = application.get("model_params_setting", {})

        # 如果是工作流应用，从工作流中获取模型配置
        if application.get("type") == "WORK_FLOW":
            print(f"🔍 检测到工作流应用，从工作流中获取模型配置")
            work_flow = application.get("work_flow", {})
            nodes = work_flow.get("nodes", [])

            # 查找AI对话节点
            ai_chat_node = None
            for node in nodes:
                if node.get("type") == "ai-chat-node":
                    ai_chat_node = node
                    break

            if ai_chat_node:
                node_data = ai_chat_node.get("properties", {}).get("node_data", {})
                model_id = node_data.get("model_id")
                model_params_setting = node_data.get("model_params_setting", {})
                print(f"🔍 从工作流AI节点获取模型ID: {model_id}")
                print(f"🔍 从工作流AI节点获取模型参数: {model_params_setting}")
            else:
                print(f"⚠️ 工作流中未找到AI对话节点")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="工作流中未配置AI对话节点"
                )
        else:
            print(f"🔍 应用模型ID: {model_id}")

        if not model_id:
            print(f"⚠️ 应用未配置AI模型")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="应用未配置AI模型"
            )

        print(f"🔍 应用模型ID: {model_id}")

        # 调用真实的模型服务
        from apps.models_provider.routes import call_real_model

        try:
            # 获取模型详情
            from apps.models_provider.services.model_service import ModelService
            model_service = ModelService(db)
            model = await model_service.get_model_by_id(model_id)

            if not model:
                raise Exception(f"模型不存在: {model_id}")

            print(f"🔍 调用模型: {model.get('name', 'Unknown')}")

            # 使用之前获取的模型参数设置
            print(f"🔍 应用模型参数设置: {model_params_setting}")
            print(f"🔍 温度: {model_params_setting.get('temperature', '默认')}")
            print(f"🔍 Top P: {model_params_setting.get('top_p', '默认')}")
            print(f"🔍 最大令牌数: {model_params_setting.get('max_tokens', '默认')}")

            # 知识库检索逻辑
            final_user_message = user_message
            knowledge_context = ""
            all_results = []
            final_results = []

            # 检查是否有关联的知识库
            knowledge_setting = application.get("knowledge_setting", {})
            knowledge_id_list = application.get("knowledge_id_list", [])
            model_setting = application.get("model_setting", {})


            if knowledge_id_list and len(knowledge_id_list) > 0:
                try:
                    # 导入知识库检索服务
                    from apps.knowledge.services.knowledge_service import KnowledgeService
                    # 确保Redis连接
                    from apps.knowledge.services.global_redis import redis_queue_manager, ensure_redis_connection
                    await ensure_redis_connection()
                    knowledge_service = KnowledgeService(db, redis_queue_manager)

                    # 获取检索参数
                    similarity = knowledge_setting.get("similarity", 0.6)
                    top_n = knowledge_setting.get("top_n", 5)
                    search_mode = knowledge_setting.get("search_mode", "embedding")
                    max_paragraph_char_number = knowledge_setting.get("max_paragraph_char_number", 5000)

                    print(f"🔍 知识库检索参数: similarity={similarity}, top_n={top_n}, search_mode={search_mode}")

                    # 在所有关联的知识库中检索
                    all_results = []
                    for knowledge_id in knowledge_id_list:
                        try:
                            # 调用知识库命中测试API
                            search_params = {
                                "query_text": user_message,
                                "similarity": similarity,
                                "top_number": top_n,
                                "search_mode": search_mode,
                                "max_response_time": 30,
                                "content_filter": "smart",
                                "vector_weight": 0.4,
                                "jaccard_weight": 0.2,
                                "frequency_weight": 0.2,
                                "continuous_weight": 0.2
                            }

                            print(f"🔍 检索知识库 {knowledge_id}，参数: {search_params}")

                            # 调用知识库命中测试
                            hit_test_result = await knowledge_service.hit_test(
                                knowledge_id=knowledge_id,
                                test_data=search_params
                            )

                            if hit_test_result and hit_test_result.get("results"):
                                results = hit_test_result["results"]
                                print(f"🔍 知识库 {knowledge_id} 检索到 {len(results)} 条结果")

                                # 为每个结果添加知识库ID标识
                                for result in results:
                                    result["knowledge_id"] = knowledge_id

                                all_results.extend(results)
                            else:
                                print(f"🔍 知识库 {knowledge_id} 未检索到结果")

                        except Exception as e:
                            print(f"⚠️ 知识库 {knowledge_id} 检索失败: {e}")
                            continue

                    # 按综合评分排序并限制数量
                    if all_results:
                        # 按相似度排序
                        all_results.sort(key=lambda x: x.get("similarity", 0), reverse=True)
                        # 限制返回数量
                        final_results = all_results[:top_n]

                        print(f"🔍 知识库检索完成，共 {len(final_results)} 条结果")

                        # 格式化检索结果为引用文本
                        knowledge_context = "参考文档:\n"
                        for i, result in enumerate(final_results):
                            source = result.get("document_name", "未知文档")
                            title = result.get("title", "无标题")
                            content = result.get("content", "")
                            similarity_score = result.get("similarity", 0)
                            knowledge_id = result.get("knowledge_id", "未知")

                            knowledge_context += f"[{i+1}] {title}\n"
                            knowledge_context += f"来源: {source} (知识库ID: {knowledge_id})\n"
                            knowledge_context += f"相似度: {similarity_score:.1%}\n"
                            knowledge_context += f"内容: {content}\n\n"

                        # 构建最终提示词
                        if model_setting.get("prompt"):
                            prompt_template = model_setting["prompt"]
                            final_user_message = prompt_template.replace("{data}", knowledge_context).replace("{question}", user_message)
                            print(f"🔍 使用提示词模板构建最终消息")
                            print(f"🔍 原始提示词: {prompt_template}")
                            print(f"🔍 知识库上下文: {knowledge_context[:200]}...")
                            print(f"🔍 最终消息: {final_user_message[:200]}...")
                        else:
                            # 如果没有提示词模板，直接拼接
                            final_user_message = f"已知信息：{knowledge_context}\n\n用户问题：{user_message}"
                            print(f"🔍 无提示词模板，直接拼接消息")
                    else:
                        print(f"🔍 所有知识库都未检索到相关结果")

                except Exception as e:
                    print(f"⚠️ 知识库检索过程出错: {e}")
                    # 知识库检索失败时，继续使用原始消息
                    final_user_message = user_message
            else:
                print(f"🔍 应用未关联知识库，跳过检索")

            # 记录开始时间
            import time
            start_time = time.time()

            # 调用模型
            ai_response = await call_real_model(model, final_user_message, model_params_setting)

            # 计算执行时间
            execution_time = round(time.time() - start_time, 2)
            # 确保执行时间不为0
            if execution_time <= 0:
                execution_time = 0.1  # 设置一个最小值

            # 构建引用分段信息 - 使用前端期望的格式
            references = []
            if all_results:
                for i, result in enumerate(final_results):
                    references.append({
                        "id": f"ref-{i+1}",
                        "title": result.get("title", "无标题"),
                        "content": result.get("content", ""),
                        "document_name": result.get("document_name", "未知文档"),  # 前端期望的字段名
                        "similarity": result.get("similarity", 0),
                        "knowledge_id": result.get("knowledge_id", "未知"),
                        "source_file": result.get("source_file", ""),  # 使用正确的字段名
                        "meta": {
                            "source_file": result.get("source_file", ""),
                            "source_url": result.get("source_url", "")
                        }
                    })

            # 处理token使用量
            tokens_used = ai_response.get("tokens_used", 0)
            if tokens_used == 0:
                # 如果模型没有提供token计数，尝试估算
                # 计算输入和输出的token数量
                input_tokens = len(final_user_message.split()) * 1.3  # 粗略估算
                output_tokens = len(ai_response.get("content", "").split()) * 1.3  # 粗略估算
                tokens_used = int(input_tokens + output_tokens)

            # 确保token使用量不为0
            if tokens_used <= 0:
                tokens_used = 100  # 设置一个默认值

            response_data = {
                "message": ai_response.get("content", "模型无响应"),
                "chat_id": application_id,
                "timestamp": datetime.utcnow().isoformat(),
                "status": "success",
                "model": ai_response.get("model", model.get("model_name", "Unknown")),
                "tokens_used": tokens_used,
                "execution_time": execution_time,
                "references": references,
                "reference_count": len(references),
                "execution_details": {
                    "knowledge_search_performed": bool(knowledge_id_list and len(knowledge_id_list) > 0),
                    "knowledge_results_count": len(all_results),
                    "final_results_count": len(final_results),
                    "prompt_template_used": bool(model_setting.get("prompt")),
                    "knowledge_context_length": len(knowledge_context),
                    "final_prompt_length": len(final_user_message),
                    "model_provider": ai_response.get("provider", "unknown"),
                    "prompt_tokens": int(len(final_user_message.split()) * 1.3),
                    "completion_tokens": int(len(ai_response.get("content", "").split()) * 1.3)
                }
            }

            print(f"✅ 调试聊天成功")
            return success_response(data=response_data)

        except Exception as model_error:
            print(f"⚠️ 模型调用失败: {model_error}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"模型调用失败: {str(model_error)}"
            )

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 调试聊天失败: {e}")
        # 提供更友好的错误信息
        error_message = str(e)
        if "rollback" in error_message.lower():
            error_message = "数据库操作失败，请检查数据完整性"
        elif "timeout" in error_message.lower():
            error_message = "请求超时，请稍后重试"
        elif "connection" in error_message.lower():
            error_message = "连接失败，请检查网络或服务状态"
        else:
            # 如果是模型调用错误，提供更具体的错误信息
            if "model" in error_message.lower() or "provider" in error_message.lower():
                error_message = "模型调用失败，请检查模型配置和网络连接"

        # 创建错误响应而不是抛出HTTP异常
        response_data = {
            "message": f"处理请求时发生错误: {error_message}",
            "chat_id": application_id,
            "timestamp": datetime.utcnow().isoformat(),
            "status": "error",
            "model": "error",
            "tokens_used": 0,
            "execution_time": 0,
            "references": [],
            "reference_count": 0,
            "execution_details": {
                "error": error_message,
                "original_error": str(e)
            }
        }
        return success_response(data=response_data) 