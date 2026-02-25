"""
工具路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response, error_response
from apps.tools.models.tool import (
    ToolCreate, ToolUpdate, ToolFolderCreate
)
from apps.tools.services.tool_service import ToolService
from apps.workspace.services.workspace_service import WorkspaceService
from datetime import datetime

router = APIRouter(prefix="/tool", tags=["工具管理"])


async def _ensure_workspace_access(workspace_id: str, user_id: str, db: AsyncSession):
    """仅工作空间成员可访问，否则 403"""
    ws = WorkspaceService(db)
    await ws.require_workspace_member_access(workspace_id, str(user_id))


@router.post("/workspace/{workspace_id}/tool")
async def create_tool(
    workspace_id: str,
    tool_data: ToolCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """创建工具"""
    try:
        print(f"🔍 创建工具API被调用: workspace_id = {workspace_id}")
        print(f"🔍 工具数据: {tool_data.dict()}")
        print(f"🔍 当前用户ID: {current_user.id}")
        
        # 验证工作空间ID
        if not workspace_id or workspace_id.strip() == "":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="工作空间ID不能为空"
            )
        await _ensure_workspace_access(workspace_id, str(current_user.id), db)
        # 确保工具数据中的workspace_id与URL参数一致
        if tool_data.workspace_id != workspace_id:
            tool_data.workspace_id = workspace_id
        
        tool_service = ToolService(db)
        tool = await tool_service.create_tool(
            tool_data, str(current_user.id)
        )
        
        print(f"✅ 工具创建成功: {tool['id']}")
        return success_response(data=tool)
    except HTTPException:
        raise
    except ValueError as e:
        print(f"❌ 创建工具验证失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"创建工具失败: {str(e)}"
        )
    except Exception as e:
        print(f"❌ 创建工具失败: {e}")
        print(f"❌ 错误类型: {type(e)}")
        import traceback
        print(f"❌ 错误堆栈: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建工具失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/tool")
async def get_tools(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取工具列表"""
    print(f"🔍 正式工具列表API被调用: workspace_id = {workspace_id}")
    try:
        await _ensure_workspace_access(workspace_id, str(current_user.id), db)
        tool_service = ToolService(db)
        tools = await tool_service.get_tools(workspace_id)
        print(f"✅ 正式工具列表API返回数据: {tools}")
        return success_response(data=tools)
    except Exception as e:
        print(f"❌ 正式工具列表API错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工具列表失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/tool/{current_page}/{page_size}")
async def get_tools_page(
    workspace_id: str,
    current_page: int,
    page_size: int,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """分页获取工具列表"""
    print(f"🔍 正式分页工具列表API被调用: workspace_id = {workspace_id}, current_page = {current_page}, page_size = {page_size}")
    try:
        await _ensure_workspace_access(workspace_id, str(current_user.id), db)
        tool_service = ToolService(db)
        tools_data = await tool_service.get_tools(
            workspace_id, None, current_page, page_size
        )
        print(f"✅ 正式分页工具列表API返回数据: {tools_data}")
        
        # 使用分页响应格式
        from apps.common.result.response import page_response
        return page_response(
            records=tools_data.get("records", []),
            total=tools_data.get("total", 0),
            current_page=current_page,
            page_size=page_size
        )
    except Exception as e:
        print(f"❌ 正式分页工具列表API错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工具列表失败: {str(e)}"
        )


# 工具文件夹API - 必须在工具获取API之前定义
@router.get("/workspace/{workspace_id}/tool/folder")
async def get_tool_folders_early(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取工具文件夹列表"""
    print(f"🔍 工具文件夹API被调用: workspace_id = {workspace_id}")
    try:
        await _ensure_workspace_access(workspace_id, str(current_user.id), db)
        tool_service = ToolService(db)
        result = await tool_service.get_folders(workspace_id)
        print(f"✅ 工具文件夹API返回数据: {result}")
        return success_response(data=result)
    except Exception as e:
        print(f"❌ 工具文件夹API错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工具文件夹列表失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/tool/{tool_id}")
async def get_tool(
    workspace_id: str,
    tool_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取工具详情"""
    try:
        await _ensure_workspace_access(workspace_id, str(current_user.id), db)
        tool_service = ToolService(db)
        tool = await tool_service.get_tool_by_id(tool_id, workspace_id)
        if not tool:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工具不存在"
            )
        return success_response(data=tool)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工具详情失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/tool/{tool_id}")
async def update_tool(
    workspace_id: str,
    tool_id: str,
    tool_data: ToolUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """更新工具"""
    print(f"🔍 更新工具API被调用: workspace_id = {workspace_id}, tool_id = {tool_id}")
    print(f"🔍 更新工具数据: {tool_data}")
    
    try:
        await _ensure_workspace_access(workspace_id, str(current_user.id), db)
        tool_service = ToolService(db)
        tool = await tool_service.update_tool(tool_id, tool_data, workspace_id)
        if not tool:
            print(f"❌ 工具不存在: {tool_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工具不存在"
            )
        print(f"✅ 工具更新成功: {tool}")
        return success_response(data=tool)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 更新工具失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新工具失败: {str(e)}"
        )


@router.delete("/workspace/{workspace_id}/tool/{tool_id}")
async def delete_tool(
    workspace_id: str,
    tool_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """删除工具"""
    try:
        await _ensure_workspace_access(workspace_id, str(current_user.id), db)
        tool_service = ToolService(db)
        success = await tool_service.delete_tool(tool_id, workspace_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工具不存在"
            )
        return success_response(data=True, message="删除成功")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除工具失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/tool/import")
async def import_tool(
    workspace_id: str,
    import_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """导入工具"""
    try:
        # 这里可以添加工具导入逻辑
        return success_response(data={"message": "工具导入功能待实现"})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"工具导入失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/tool/environment")
async def check_environment(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """检查Python执行环境"""
    try:
        # 创建工具服务实例
        tool_service = ToolService(db)
        
        # 检查Python环境
        result = await tool_service.check_python_environment()
        
        return success_response(data=result)
    except Exception as e:
        print(f"❌ 环境检查失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"环境检查失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/tool/debug")
async def debug_tool(
    workspace_id: str,
    debug_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """调试工具代码"""
    try:
        code = debug_data.get("code", "")
        if not code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="代码不能为空"
            )
        
        # 创建工具服务实例
        tool_service = ToolService(db)
        
        # 执行代码调试
        result = await tool_service.debug_code(code)
        
        return success_response(data=result)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 代码调试失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"代码调试失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/tool/pylint")
async def pylint_tool(
    workspace_id: str,
    code_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """代码语法检查"""
    try:
        code = code_data.get("code", "")
        if not code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="代码不能为空"
            )
        
        # 创建工具服务实例
        tool_service = ToolService(db)
        
        # 执行语法检查
        result = await tool_service.check_syntax(code)
        
        return success_response(data=result)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 语法检查失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"语法检查失败: {str(e)}"
        )


# 已移到前面定义，避免路径冲突


@router.post("/workspace/{workspace_id}/tool/folder")
async def create_tool_folder(
    workspace_id: str,
    folder_data: ToolFolderCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """创建工具文件夹"""
    try:
        tool_service = ToolService(db)
        result = await tool_service.create_folder(
            folder_data=folder_data,
            user_id=str(current_user.id)
        )
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建工具文件夹失败: {str(e)}"
        ) 

# ==================== 前端需要的API路径 ====================

# 工具文件夹API已在前面定义


# ==================== 兼容性API ====================

@router.get("/test")
async def test_tool_api():
    """测试工具API是否正常工作"""
    return success_response(data={
        "message": "Tool API is working!",
        "timestamp": datetime.utcnow().isoformat()
    }) 