from fastapi import APIRouter

from apps.skills.skill_loader import list_available_skills
from apps.skills.sandbox import get_sandbox_status, invalidate_docker_cache

router = APIRouter(prefix="/skills", tags=["技能系统"])


@router.get("/list")
async def get_skills_list():
    """返回所有可用技能的元数据列表。"""
    return {"code": 200, "message": "ok", "data": list_available_skills()}


@router.get("/sandbox-status")
async def get_sandbox_status_endpoint():
    """返回沙箱执行环境状态。"""
    return {"code": 200, "message": "ok", "data": get_sandbox_status()}


@router.post("/sandbox-status/refresh")
async def refresh_sandbox_status():
    """刷新沙箱状态（重新检测 Docker 可用性）。"""
    invalidate_docker_cache()
    return {"code": 200, "message": "ok", "data": get_sandbox_status()}
