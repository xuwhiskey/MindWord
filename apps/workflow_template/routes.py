"""
工作流模板 API 路由
"""
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, User
from apps.common.result.response import success_response
from apps.workflow_template.models.workflow_template import WorkflowTemplate

router = APIRouter(prefix="/workflow-template", tags=["工作流模板"])


class TemplateSaveRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    workflow_data: dict


@router.get("/list")
async def list_templates(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取模板列表（用户自建）"""
    try:
        result = await db.execute(
            select(WorkflowTemplate)
            .where(WorkflowTemplate.user_id == current_user.id)
            .order_by(WorkflowTemplate.created_at.desc())
        )
        templates = result.scalars().all()
        data = [
            {
                "id": str(t.id),
                "name": t.name,
                "description": t.description,
                "workflow_data": t.workflow_data,
                "is_builtin": t.is_builtin,
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "updated_at": t.updated_at.isoformat() if t.updated_at else None,
            }
            for t in templates
        ]
        return success_response(data=data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模板列表失败: {str(e)}"
        )


@router.post("/save")
async def save_template(
    req: TemplateSaveRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """保存当前工作流为模板"""
    try:
        template = WorkflowTemplate(
            id=uuid.uuid4(),
            name=req.name,
            description=req.description or "",
            workflow_data=req.workflow_data,
            user_id=current_user.id,
            is_builtin=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        db.add(template)
        await db.commit()
        return success_response(
            data={"id": str(template.id), "name": template.name},
            message="模板保存成功"
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"保存模板失败: {str(e)}"
        )


@router.delete("/{template_id}")
async def delete_template(
    template_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """删除用户模板"""
    try:
        tpl_uuid = uuid.UUID(template_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无效的模板ID"
        )

    try:
        result = await db.execute(
            select(WorkflowTemplate).where(
                WorkflowTemplate.id == tpl_uuid,
                WorkflowTemplate.user_id == current_user.id,
            )
        )
        template = result.scalar_one_or_none()
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="模板不存在或无权删除"
            )
        await db.delete(template)
        await db.commit()
        return success_response(message="模板删除成功")
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除模板失败: {str(e)}"
        )
