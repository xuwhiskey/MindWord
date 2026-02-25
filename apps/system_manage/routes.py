"""
系统管理路由
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response

router = APIRouter(prefix="/system", tags=["系统管理"])


# ==================== 共享空间 API ====================

@router.get("/shared/workspace/{workspace_id}/application")
async def get_shared_workspace_applications(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取共享空间应用列表（已发布的应用，供高级编排复用）"""
    try:
        from apps.application.services.application_service import ApplicationService
        application_service = ApplicationService(db)
        result = await application_service.get_applications(
            workspace_id=workspace_id,
            folder_id=None,
            current_page=1,
            page_size=100
        )
        records = result.get("records", [])
        # 共享空间：返回已发布的应用，便于其他用户复用
        shared = [r for r in records if r.get("is_publish")]
        return success_response(data=shared)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取共享应用列表失败: {str(e)}"
        )


@router.get("/shared/workspace/{workspace_id}/tool")
async def get_shared_workspace_tools(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取共享空间工具列表（其他用户发布到共享空间的工具）"""
    try:
        from apps.tools.services.tool_service import ToolService
        tool_service = ToolService(db)
        result = await tool_service.get_shared_tools(workspace_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取共享工具列表失败: {str(e)}"
        )


# 用户管理API（使用数据库）- 注意：更具体的路径 /detail/{user_id} 必须写在 /{current_page}/{page_size} 前面，否则 detail 会被当成 current_page 导致 422
@router.get("/user_manage/detail/{user_id}")
async def get_user_detail(
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取用户详情"""
    try:
        from apps.users.services.user_service import UserService
        from apps.workspace.services.workspace_service import WorkspaceService
        user_service = UserService(db)
        user_detail = await user_service.get_user_by_id(user_id)
        if not user_detail:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        ws_service = WorkspaceService(db)
        workspaces = await ws_service.get_workspaces_by_user(user_id)
        user_detail["workspace_list"] = [{"id": w["id"], "name": w["name"]} for w in workspaces]
        return success_response(data=user_detail)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取用户详情失败: {str(e)}"
        )

@router.get("/user_manage/{current_page}/{page_size}")
async def get_user_list(
    current_page: int = Path(ge=1),
    page_size: int = Path(ge=1, le=100),
    username: Optional[str] = Query(None),
    email: Optional[str] = Query(None),
    nick_name: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    source: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取用户列表（分页、筛选）"""
    try:
        from apps.users.services.user_service import UserService
        user_service = UserService(db)
        data = await user_service.get_user_list_paginated(
            current_page=current_page,
            page_size=page_size,
            username=username,
            email=email,
            nick_name=nick_name,
            is_active=is_active,
            source=source,
        )
        return success_response(data=data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取用户列表失败: {str(e)}"
        )

@router.post("/user_manage")
async def create_user(
    user_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """创建用户"""
    try:
        from apps.users.services.user_service import UserService
        from apps.users.models.user import UserCreate
        user_service = UserService(db)
        role = user_data.get("role", ["USER"])
        if isinstance(role, str):
            role = [role]
        create_payload = UserCreate(
            username=user_data["username"],
            email=user_data.get("email") or f"{user_data['username']}@local",
            password=user_data.get("password", "MindWord@123"),
            nick_name=user_data.get("nick_name", user_data["username"]),
            phone=user_data.get("phone", ""),
            role=role,
            language=user_data.get("language", "zh"),
        )
        new_user = await user_service.create_user(create_payload)
        # 确保新用户必有个人工作区（与创建同事务，此处仅做校验）
        from apps.workspace.services.workspace_service import WorkspaceService
        ws_service = WorkspaceService(db)
        workspaces = await ws_service.get_workspaces_by_user(str(new_user["id"]))
        if not workspaces:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="用户已创建但个人工作区未就绪，请稍后重试或联系管理员"
            )
        role_list = role if isinstance(role, list) else [role]
        if role_list:
            from apps.system_manage.services.role_service import RoleService
            role_service = RoleService(db)
            role_ids = await role_service.get_role_ids_from_codes_or_ids(role_list)
            if role_ids:
                await role_service.set_user_roles(str(new_user["id"]), role_ids, scope="global", scope_id=None)
        return success_response(data={"message": "用户创建成功", "user": new_user})
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建用户失败: {str(e)}"
        )

@router.put("/user_manage/{user_id}")
async def update_user_route(
    user_id: str,
    user_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """更新用户信息"""
    try:
        from apps.users.services.user_service import UserService
        from apps.users.models.user import UserUpdate
        user_service = UserService(db)
        # 空字符串转为 None，避免 Pydantic EmailStr 等校验失败
        def _opt(v):
            return v if v not in (None, "") else None
        # role 支持前端传字符串或数组，统一转为 list 供 UserUpdate 校验
        role_raw = user_data.get("role")
        if role_raw is not None:
            role_list = [role_raw] if isinstance(role_raw, str) else (role_raw if isinstance(role_raw, list) else None)
        else:
            role_list = None
        update_payload = UserUpdate(
            email=_opt(user_data.get("email")),
            nick_name=_opt(user_data.get("nick_name")),
            phone=_opt(user_data.get("phone")),
            role=role_list,
            is_active=user_data.get("is_active"),
            language=_opt(user_data.get("language")),
            password=_opt(user_data.get("password")),
        )
        updated_user = await user_service.update_user(user_id, update_payload)
        if not updated_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        if role_list is not None:
            from apps.system_manage.services.role_service import RoleService
            role_service = RoleService(db)
            role_ids = await role_service.get_role_ids_from_codes_or_ids(role_list)
            await role_service.set_user_roles(user_id, role_ids, scope="global", scope_id=None)
        return success_response(data={"message": "用户更新成功", "user": updated_user})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新用户失败: {str(e)}"
        )

@router.delete("/user_manage/{user_id}")
async def delete_user_route(
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """删除用户"""
    try:
        from apps.users.services.user_service import UserService
        user_service = UserService(db)
        ok = await user_service.delete_user(user_id)
        if not ok:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        return success_response(data={"message": "用户删除成功"})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除用户失败: {str(e)}"
        )

@router.put("/user_manage/{user_id}/password")
async def reset_user_password(
    user_id: str,
    password_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """重置用户密码"""
    try:
        from apps.users.services.user_service import UserService
        from apps.users.models.user import UserUpdate
        new_password = password_data.get("password") or (password_data.get("new_password") if isinstance(password_data.get("new_password"), str) else None)
        if not new_password:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请提供新密码 password 或 new_password")
        user_service = UserService(db)
        updated = await user_service.update_user(user_id, UserUpdate(password=new_password))
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        return success_response(data={"message": "密码重置成功"})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"密码重置失败: {str(e)}"
        )


@router.post("/user_manage/batch_delete")
async def batch_delete_users(
    user_ids: List[str],
    # db: AsyncSession = Depends(get_async_db) # Removed database dependency
):
    """批量删除用户"""
    try:
        # 模拟批量删除逻辑
        return success_response(data={"message": f"成功删除 {len(user_ids)} 个用户"})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量删除用户失败: {str(e)}"
        )

# 工作空间管理API（使用数据库）
@router.get("/workspace")
async def get_workspace_list(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取工作空间列表（系统管理：全部；可后续按 workspace_type 筛选 personal/group/global）"""
    try:
        from apps.workspace.services.workspace_service import WorkspaceService
        ws_service = WorkspaceService(db)
        workspaces = await ws_service.get_workspace_list()
        # 可选：只返回当前用户有权限的或全部（管理员）
        return success_response(data=workspaces)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作空间列表失败: {str(e)}"
        )

@router.get("/workspace/{workspace_id}")
async def get_workspace_detail(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取工作空间详情（含成员列表）"""
    try:
        from apps.workspace.services.workspace_service import WorkspaceService
        ws_service = WorkspaceService(db)
        workspace = await ws_service.get_workspace_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工作空间不存在")
        members = await ws_service.get_workspace_users(workspace_id)
        workspace["members"] = members
        workspace["user_count"] = len(members)
        # 补充所有者名称供前端显示
        if workspace.get("owner_id"):
            from apps.users.services.user_service import UserService
            user_svc = UserService(db)
            owner = await user_svc.get_user_by_id(workspace["owner_id"])
            workspace["owner"] = (owner.get("nick_name") or owner.get("username") or workspace["owner_id"]) if owner else workspace["owner_id"]
        else:
            workspace["owner"] = workspace.get("owner_id", "")
        # 时间转为字符串
        if hasattr(workspace.get("create_time"), "isoformat"):
            workspace["create_time"] = workspace["create_time"].isoformat()
        if hasattr(workspace.get("update_time"), "isoformat"):
            workspace["update_time"] = workspace["update_time"].isoformat()
        return success_response(data=workspace)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作空间详情失败: {str(e)}"
        )

@router.post("/workspace")
async def create_workspace(
    workspace_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """创建工作空间（类型：personal/group/global）"""
    try:
        from apps.workspace.services.workspace_service import WorkspaceService
        from apps.workspace.models.workspace import WorkspaceCreate
        ws_service = WorkspaceService(db)
        create_payload = WorkspaceCreate(
            name=workspace_data["name"],
            description=workspace_data.get("description", ""),
            owner_id=str(current_user.id),
            workspace_type=workspace_data.get("workspace_type", "group"),
        )
        new_workspace = await ws_service.create_workspace(create_payload)
        return success_response(data={"message": "工作空间创建成功", "workspace": new_workspace})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建工作空间失败: {str(e)}"
        )

@router.put("/workspace/{workspace_id}")
async def update_workspace(
    workspace_id: str,
    workspace_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """更新工作空间"""
    try:
        from apps.workspace.services.workspace_service import WorkspaceService
        from apps.workspace.models.workspace import WorkspaceUpdate
        ws_service = WorkspaceService(db)
        update_payload = WorkspaceUpdate(
            name=workspace_data.get("name"),
            description=workspace_data.get("description"),
            status=workspace_data.get("status"),
        )
        updated_workspace = await ws_service.update_workspace(workspace_id, update_payload)
        if not updated_workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工作空间不存在")
        return success_response(data={"message": "工作空间更新成功", "workspace": updated_workspace})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新工作空间失败: {str(e)}"
        )

@router.delete("/workspace/{workspace_id}")
async def delete_workspace(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """删除工作空间（软删除）"""
    try:
        from apps.workspace.services.workspace_service import WorkspaceService
        ws_service = WorkspaceService(db)
        ok = await ws_service.delete_workspace(workspace_id)
        if not ok:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工作空间不存在")
        return success_response(data={"message": "工作空间删除成功"})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除工作空间失败: {str(e)}"
        )

@router.get("/workspace/{workspace_id}/members")
async def get_workspace_members(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取工作空间成员"""
    try:
        from apps.workspace.services.workspace_service import WorkspaceService
        ws_service = WorkspaceService(db)
        members = await ws_service.get_workspace_users(workspace_id)
        return success_response(data=members)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取工作空间成员失败: {str(e)}"
        )

@router.post("/workspace/{workspace_id}/members")
async def add_workspace_member(
    workspace_id: str,
    member_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """添加工作空间成员。支持三种方式：user_ids、usernames（按用户名）、add_by_role（按用户角色批量添加）"""
    try:
        from apps.workspace.services.workspace_service import WorkspaceService
        from apps.workspace.models.workspace import WorkspaceMemberCreate
        from apps.users.services.user_service import UserService
        ws_service = WorkspaceService(db)
        user_svc = UserService(db)
        user_ids = list(member_data.get("user_ids") or [])
        if member_data.get("usernames"):
            for username in member_data.get("usernames", []):
                if not username:
                    continue
                u = await user_svc.get_user_by_username(username.strip())
                if u:
                    user_ids.append(u["id"])
        if member_data.get("add_by_role"):
            from apps.system_manage.services.role_service import RoleService
            role_service = RoleService(db)
            role_code = member_data.get("add_by_role")
            role_ids = await role_service.get_role_ids_from_codes_or_ids([role_code])
            if role_ids:
                users_with_role = await role_service.get_users_with_role(role_ids[0])
                for u in users_with_role:
                    user_ids.append(u["id"])
        user_ids = list(dict.fromkeys(user_ids))
        if not user_ids:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请提供 user_ids、usernames 或 add_by_role，且至少解析出一个用户")
        payload = WorkspaceMemberCreate(user_ids=user_ids, role=member_data.get("role", "USER"))
        await ws_service.add_workspace_members(workspace_id, payload)
        return success_response(data={"message": "成员添加成功", "added_count": len(user_ids)})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"添加成员失败: {str(e)}"
        )

@router.delete("/workspace/{workspace_id}/members/{user_id}")
async def remove_workspace_member(
    workspace_id: str,
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """移除工作空间成员"""
    try:
        from apps.workspace.services.workspace_service import WorkspaceService
        ws_service = WorkspaceService(db)
        await ws_service.remove_workspace_member(workspace_id, user_id)
        return success_response(data={"message": "成员移除成功"})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"移除成员失败: {str(e)}"
        )

# 角色管理API（使用数据库 RBAC）
@router.get("/role")
async def get_role_list(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取角色列表"""
    try:
        from apps.system_manage.services.role_service import RoleService
        role_service = RoleService(db)
        roles = await role_service.list_roles()
        internal_role = [r for r in roles if r.get("is_system")]
        custom_role = [r for r in roles if not r.get("is_system")]
        return success_response(data={"internal_role": internal_role, "custom_role": custom_role})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取角色列表失败: {str(e)}"
        )

@router.get("/role/{role_id}")
async def get_role_detail(
    role_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取角色详情（含权限 ID 列表与用户列表）"""
    try:
        from apps.system_manage.services.role_service import RoleService
        role_service = RoleService(db)
        role_detail = await role_service.get_role_by_id(role_id)
        if not role_detail:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
        role_detail["permission_ids"] = await role_service.get_role_permission_ids(role_id)
        role_detail["users"] = await role_service.get_users_with_role(role_id)
        role_detail["role_name"] = role_detail.get("name")
        role_detail["internal"] = role_detail.get("is_system")
        return success_response(data=role_detail)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取角色详情失败: {str(e)}"
        )

@router.post("/role")
async def create_role(
    role_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """创建角色"""
    try:
        from apps.system_manage.services.role_service import RoleService
        role_service = RoleService(db)
        new_role = await role_service.create_role(
            name=role_data.get("role_name", role_data.get("name", "")),
            code=role_data.get("code", ""),
            description=role_data.get("description", ""),
            is_system=False,
        )
        permission_ids = role_data.get("permissions", role_data.get("permission_ids", []))
        if permission_ids:
            await role_service.set_role_permissions(str(new_role["id"]), permission_ids)
        return success_response(data={"message": "角色创建成功", "role": new_role})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建角色失败: {str(e)}"
        )

@router.put("/role/{role_id}")
async def update_role(
    role_id: str,
    role_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """更新角色（名称、描述、权限）"""
    try:
        from apps.system_manage.services.role_service import RoleService
        role_service = RoleService(db)
        updated_role = await role_service.update_role(
            role_id,
            name=role_data.get("role_name", role_data.get("name")),
            description=role_data.get("description"),
        )
        if not updated_role:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
        if "permissions" in role_data or "permission_ids" in role_data:
            pids = role_data.get("permission_ids", role_data.get("permissions", []))
            await role_service.set_role_permissions(role_id, pids)
        return success_response(data={"message": "角色更新成功", "role": updated_role})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新角色失败: {str(e)}"
        )

@router.delete("/role/{role_id}")
async def delete_role(
    role_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """删除角色（系统预置角色不可删除）"""
    try:
        from apps.system_manage.services.role_service import RoleService
        role_service = RoleService(db)
        ok = await role_service.delete_role(role_id)
        if not ok:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="角色不存在或为系统预置角色，不可删除")
        return success_response(data={"message": "角色删除成功"})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除角色失败: {str(e)}"
        )

@router.get("/role/{role_id}/users")
async def get_role_users(
    role_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取角色下的用户（全局角色）"""
    try:
        from apps.system_manage.services.role_service import RoleService
        role_service = RoleService(db)
        users = await role_service.get_users_with_role(role_id)
        return success_response(data=users)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取角色用户失败: {str(e)}"
        )

@router.get("/permissions")
async def get_permissions_list(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取权限列表（按 resource_type 分组，每类带中文标题，兼容前端树）"""
    try:
        from apps.system_manage.services.role_service import RoleService
        role_service = RoleService(db)
        perms = await role_service.list_permissions()
        from collections import defaultdict
        # resource_type -> 分类标题（权限管理树每类显示名称）
        resource_type_title = {
            "user": "用户",
            "role": "角色",
            "workspace": "工作空间",
            "application": "应用",
            "tool": "工具",
            "knowledge": "知识库",
            "model": "模型",
            "operate_log": "操作日志",
        }
        by_category = defaultdict(list)
        for p in perms:
            by_category[p["resource_type"]].append({"id": p["id"], "code": p["code"], "name": p["name"]})
        categories = [
            {
                "id": f"cat_{k}",
                "category": k,
                "name": resource_type_title.get(k, k),
                "permissions": v,
            }
            for k, v in sorted(by_category.items())
        ]
        return success_response(data=categories)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取权限列表失败: {str(e)}"
        )

# ==================== 资源分享 API ====================

@router.post("/resource_share")
async def share_resource_to_workspace(
    body: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """将资源（应用/工具/模型/知识库）分享到组或全局工作空间"""
    try:
        from apps.system_manage.services.resource_share_service import ResourceShareService
        workspace_id = body.get("workspace_id")
        resource_type = body.get("resource_type")
        resource_id = body.get("resource_id")
        if not all([workspace_id, resource_type, resource_id]):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="缺少 workspace_id / resource_type / resource_id")
        svc = ResourceShareService(db)
        share = await svc.share_to_workspace(
            workspace_id=workspace_id,
            resource_type=resource_type,
            resource_id=resource_id,
            shared_by_user_id=str(current_user.id),
        )
        await db.commit()
        return success_response(data={"message": "分享成功", "share": share})
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"分享失败: {str(e)}"
        )


@router.get("/resource_share")
async def list_resource_share(
    workspace_id: Optional[str] = Query(None),
    resource_type: Optional[str] = Query(None),
    resource_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """查询分享记录：按资源 (resource_type+resource_id) 或按工作空间 (workspace_id)，可选 resource_type 筛选"""
    try:
        from apps.system_manage.services.resource_share_service import ResourceShareService
        svc = ResourceShareService(db)
        if resource_type and resource_id:
            records = await svc.list_by_resource(resource_type=resource_type, resource_id=resource_id)
        elif workspace_id:
            records = await svc.list_by_workspace(workspace_id=workspace_id, resource_type=resource_type)
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请提供 (resource_type + resource_id) 或 workspace_id")
        return success_response(data=records)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询分享记录失败: {str(e)}"
        )


@router.delete("/resource_share")
async def unshare_resource(
    workspace_id: Optional[str] = Query(None),
    resource_type: Optional[str] = Query(None),
    resource_id: Optional[str] = Query(None),
    share_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """取消分享：传 share_id 或 (workspace_id + resource_type + resource_id)"""
    try:
        from apps.system_manage.services.resource_share_service import ResourceShareService
        svc = ResourceShareService(db)
        if share_id:
            ok = await svc.unshare_by_id(share_id)
        elif workspace_id and resource_type and resource_id:
            ok = await svc.unshare(workspace_id=workspace_id, resource_type=resource_type, resource_id=resource_id)
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请提供 share_id 或 workspace_id+resource_type+resource_id")
        await db.commit()
        if not ok:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="分享记录不存在")
        return success_response(data={"message": "已取消分享"})
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"取消分享失败: {str(e)}"
        )


# 用户组管理API
@router.get("/group")
async def get_user_group_list(
    # db: AsyncSession = Depends(get_async_db) # Removed database dependency
):
    """获取用户组列表"""
    try:
        groups = [
            {
                "id": "1",
                "name": "默认用户组",
                "description": "系统默认用户组",
                "user_count": 5,
                "create_time": "2024-01-01T00:00:00Z"
            },
            {
                "id": "2",
                "name": "VIP用户组",
                "description": "VIP用户组",
                "user_count": 3,
                "create_time": "2024-01-02T00:00:00Z"
            }
        ]
        
        return success_response(data=groups)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取用户组列表失败: {str(e)}"
        )


# 系统信息API
@router.get("/profile")
async def get_system_profile(
    db: AsyncSession = Depends(get_async_db),
):
    """获取系统信息"""
    try:
        # 从数据库读取真实的授权状态
        edition = "CE"
        license_is_valid = False
        try:
            from apps.license.services.license_service import get_license_status
            license_info = await get_license_status(db)
            edition = license_info.get("edition", "CE")
            license_is_valid = license_info.get("is_valid", False)
        except Exception:
            pass

        profile = {
            "version": "1.0.0",
            "edition": edition,
            "license_is_valid": license_is_valid,
            "user_count": 10,
            "workspace_count": 3,
            "application_count": 15,
            "knowledge_count": 25,
            "tool_count": 8,
            "model_count": 5
        }

        return success_response(data=profile)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取系统信息失败: {str(e)}"
        ) 