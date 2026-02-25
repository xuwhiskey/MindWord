"""
License API 路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response, error_response

router = APIRouter(prefix="/license", tags=["授权管理"])


@router.get("/device-id")
async def get_device_id():
    """获取当前设备指纹（客户将此值发给管理员用于签发授权码）"""
    try:
        from apps.license.services.license_service import get_device_fingerprint
        device_id = get_device_fingerprint()
        return success_response(data={"device_id": device_id})
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取设备指纹失败: {str(e)}"
        )


@router.post("/activate")
async def activate_license(
    body: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """激活授权码"""
    license_key = body.get("license_key", "").strip()
    if not license_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请提供授权码 (license_key)"
        )

    try:
        from apps.license.services.license_service import activate_license as do_activate
        result = await do_activate(db, license_key, user_id=str(current_user.id))
        return success_response(data=result, message="授权码激活成功")
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"激活失败: {str(e)}"
        )


@router.get("/status")
async def get_license_status(
    db: AsyncSession = Depends(get_async_db),
):
    """获取授权状态（无需登录亦可调用，用于前端判断版本）"""
    try:
        from apps.license.services.license_service import get_license_status as do_get_status
        result = await do_get_status(db)
        return success_response(data=result)
    except Exception as e:
        # 表不存在等异常时降级为 CE
        return success_response(data={
            "edition": "CE",
            "licensee": "",
            "issued_at": None,
            "expires_at": None,
            "is_valid": False,
        })
