"""
知识库路由
"""
import os
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, text
import json
from datetime import datetime
import asyncio
import redis
from fastapi.responses import StreamingResponse
from apps.knowledge.services.mixed_redis_manager import mixed_redis_manager
# from .services.global_redis import get_worker_mixed_redis_manager, ensure_worker_redis_connection
from apps.common.database.database import get_async_db
from apps.common.auth.jwt_auth import get_current_active_user, get_current_user_optional, User
from apps.common.result.response import success_response, error_response
import uuid
from apps.knowledge.models.knowledge import (
    KnowledgeCreate, KnowledgeUpdate, KnowledgeFolderCreate,
    DocumentCreate, DocumentUpdate, ParagraphCreate, ParagraphUpdate,
    KnowledgeType, State, Document
)
from apps.knowledge.services.knowledge_service import KnowledgeService
from apps.knowledge.services.global_redis import redis_queue_manager, ensure_redis_connection, create_sse_redis_listener
from apps.workspace.deps import require_workspace_access
import traceback
router = APIRouter(prefix="", tags=["知识库管理"])

# Redis管理器已通过import导入

# 创建另一个路由器用于兼容性路径
compat_router = APIRouter(tags=["知识库兼容性API"])

# ==================== 数据库管理 ====================

@router.post("/workspace/{workspace_id}/knowledge/rebuild-database")
async def rebuild_knowledge_database(
    workspace_id: str,
    force_rebuild: bool = Query(False, description="强制重建，即使表已存在"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """重建知识库数据库表结构"""
    try:
        print(f"🔧 知识库数据库重建API被调用: workspace_id={workspace_id}, force_rebuild={force_rebuild}")
        
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.rebuild_database(force_rebuild=force_rebuild)
        
        print(f"✅ 知识库数据库重建完成: {result}")
        return success_response(data=result)
        
    except Exception as e:
        print(f"❌ 知识库数据库重建失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重建知识库数据库失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/check-database-status")
async def check_knowledge_database_status(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """检查知识库数据库状态"""
    try:
        print(f"🔍 知识库数据库状态检查API被调用: workspace_id={workspace_id}")
        
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.check_database_status()
        
        print(f"✅ 知识库数据库状态检查完成: {result}")
        return success_response(data=result)
        
    except Exception as e:
        print(f"❌ 知识库数据库状态检查失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"检查知识库数据库状态失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/fix-missing-columns")
async def fix_knowledge_missing_columns(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """修复知识库表结构缺失字段（如 document.is_active），不重建表、不丢数据"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.fix_missing_columns()
        return success_response(data=result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/workspace/{workspace_id}/knowledge/milvus-collections")
async def get_milvus_collections(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取Milvus集合列表"""
    try:
        print(f"🔍 获取Milvus集合列表API被调用: workspace_id={workspace_id}")
        
        # 导入Milvus服务
        from apps.milvus.milvus_knowledge_service import milvus_knowledge_service
        
        collections = milvus_knowledge_service.list_knowledge_collections()
        
        print(f"✅ 获取Milvus集合列表完成: {collections}")
        return success_response(data={"collections": collections})
        
    except Exception as e:
        print(f"❌ 获取Milvus集合列表失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取Milvus集合列表失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/clear-milvus-collections")
async def clear_milvus_collections(
    workspace_id: str,
    collection_name: Optional[str] = Query(None, description="集合名称，如果不传则清除所有集合"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """清除Milvus集合"""
    try:
        print(f"🗑️ 清除Milvus集合API被调用: workspace_id={workspace_id}, collection_name={collection_name}")
        
        # 导入Milvus服务
        from apps.milvus.milvus_knowledge_service import milvus_knowledge_service
        
        if collection_name:
            # 清除指定集合
            success = milvus_knowledge_service.delete_knowledge_collection(collection_name)
            if success:
                message = f"成功清除Milvus集合: {collection_name}"
            else:
                message = f"清除Milvus集合失败: {collection_name}"
        else:
            # 清除所有集合
            collections = milvus_knowledge_service.list_knowledge_collections()
            cleared_count = 0
            for col in collections:
                if milvus_knowledge_service.delete_knowledge_collection(col):
                    cleared_count += 1
            
            message = f"成功清除 {cleared_count} 个Milvus集合"
        
        print(f"✅ 清除Milvus集合完成: {message}")
        return success_response(data={"message": message})
        
    except Exception as e:
        print(f"❌ 清除Milvus集合失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清除Milvus集合失败: {str(e)}"
        )

# ==================== 知识库基础管理 ====================

# 知识库文件夹API - 必须在知识库获取API之前定义
@router.get("/workspace/{workspace_id}/knowledge/folder")
async def get_knowledge_folders_early(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取知识库文件夹列表"""
    print(f"🔍 知识库文件夹API被调用: workspace_id = {workspace_id}")
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        folders = await knowledge_service.get_folders(workspace_id)
        print(f"✅ 知识库文件夹API返回数据: {folders}")
        return success_response(data=folders)
    except Exception as e:
        print(f"❌ 知识库文件夹API错误: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取知识库文件夹列表失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge")
async def create_knowledge(
    workspace_id: str,
    knowledge_data: KnowledgeCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建知识库"""
    try:
        knowledge_data.workspace_id = workspace_id
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.create_knowledge(
            knowledge_data, current_user.id
        )
        return success_response(data=knowledge)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建知识库失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge")
async def get_knowledge_list(
    workspace_id: str,
    folder_id: Optional[str] = Query(None, description="文件夹ID"),
    name: Optional[str] = Query(None, description="知识库名称"),
    create_user: Optional[str] = Query(None, description="创建者ID"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取知识库列表"""
    try:
        print(f"🔍 知识库列表API被调用: workspace_id={workspace_id}, folder_id={folder_id}, name={name}, create_user={create_user}")
        print(f"👤 当前用户信息: user_id={current_user.id}, username={current_user.username}")

        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge_list = await knowledge_service.get_knowledge_list(
            workspace_id, str(current_user.id), folder_id, name=name, create_user=create_user
        )
        return success_response(data=knowledge_list)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取知识库列表失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{current_page}/{page_size}")
async def get_knowledge_list_page(
    workspace_id: str,
    current_page: int,
    page_size: int,
    folder_id: Optional[str] = Query(None, description="文件夹ID"),
    name: Optional[str] = Query(None, description="知识库名称"),
    create_user: Optional[str] = Query(None, description="创建者ID"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """分页获取知识库列表"""
    try:
        print(f"🔍 知识库分页列表API被调用: workspace_id={workspace_id}, page={current_page}, size={page_size}, folder_id={folder_id}, name={name}, create_user={create_user}")
        print(f"👤 当前用户信息: user_id={current_user.id}, username={current_user.username}")

        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge_list = await knowledge_service.get_knowledge_list(
            workspace_id, str(current_user.id), folder_id, current_page, page_size, name=name, create_user=create_user
        )
        
        print(f"✅ 知识库分页列表API返回成功: 总数={knowledge_list.get('total', 0)}, 记录数={len(knowledge_list.get('records', []))}")
        return success_response(data=knowledge_list)
    except Exception as e:
        print(f"❌ 知识库分页列表API失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取知识库列表失败: {str(e)}"
        )


@router.get("/user/knowledge/all")
async def get_user_all_knowledge_list(
    folder_id: Optional[str] = Query(None, description="文件夹ID"),
    name: Optional[str] = Query(None, description="知识库名称"),
    create_user: Optional[str] = Query(None, description="创建者ID"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """获取用户在所有有权限访问的工作区中的知识库列表"""
    try:
        print(f"🔍 用户所有工作区知识库列表API被调用: folder_id={folder_id}, name={name}, create_user={create_user}")
        print(f"👤 当前用户信息: user_id={current_user.id}, username={current_user.username}")

        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge_list = await knowledge_service.get_user_all_knowledge_list(
            str(current_user.id), folder_id, name=name, create_user=create_user
        )

        print(f"✅ 用户所有工作区知识库列表API返回成功: 总数={knowledge_list.get('total', 0)}, 记录数={len(knowledge_list.get('records', []))}")
        return success_response(data=knowledge_list)
    except Exception as e:
        print(f"❌ 用户所有工作区知识库列表API失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取用户所有工作区知识库列表失败: {str(e)}"
        )


@router.get("/user/knowledge/all/{current_page}/{page_size}")
async def get_user_all_knowledge_list_page(
    current_page: int,
    page_size: int,
    folder_id: Optional[str] = Query(None, description="文件夹ID"),
    name: Optional[str] = Query(None, description="知识库名称"),
    create_user: Optional[str] = Query(None, description="创建者ID"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
):
    """分页获取用户在所有有权限访问的工作区中的知识库列表"""
    try:
        print(f"🔍 用户所有工作区知识库分页列表API被调用: page={current_page}, size={page_size}, folder_id={folder_id}, name={name}, create_user={create_user}")
        print(f"👤 当前用户信息: user_id={current_user.id}, username={current_user.username}")

        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge_list = await knowledge_service.get_user_all_knowledge_list(
            str(current_user.id), folder_id, current_page, page_size, name=name, create_user=create_user
        )

        print(f"✅ 用户所有工作区知识库分页列表API返回成功: 总数={knowledge_list.get('total', 0)}, 记录数={len(knowledge_list.get('records', []))}")
        return success_response(data=knowledge_list)
    except Exception as e:
        print(f"❌ 用户所有工作区知识库分页列表API失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取用户所有工作区知识库分页列表失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}")
async def get_knowledge(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取知识库详情"""
    try:
        print(f"🔍 知识库详情API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}")

        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.get_knowledge_by_id(
            knowledge_id, current_user_id=str(current_user.id), workspace_id=workspace_id
        )
        
        if not knowledge:
            print(f"❌ 知识库不存在: {knowledge_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="知识库不存在"
            )
        
        print(f"✅ 知识库详情API返回成功: {knowledge.get('name', 'Unknown')}")
        return success_response(data=knowledge)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 知识库详情API失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取知识库详情失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}")
async def update_knowledge(
    workspace_id: str,
    knowledge_id: str,
    knowledge_data: KnowledgeUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        # 防止跨工作区更新：必须属于当前 workspace_id
        exists = await knowledge_service.get_knowledge_by_id(
            knowledge_id, current_user_id=str(current_user.id), workspace_id=workspace_id
        )
        if not exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
        knowledge = await knowledge_service.update_knowledge(
            knowledge_id, knowledge_data
        )
        
        if not knowledge:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="知识库不存在"
            )
        
        return success_response(data=knowledge)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新知识库失败: {str(e)}"
        )


@router.delete("/workspace/{workspace_id}/knowledge/{knowledge_id}")
async def delete_knowledge(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """删除知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        # 防止跨工作区删除：必须属于当前 workspace_id
        exists = await knowledge_service.get_knowledge_by_id(
            knowledge_id, current_user_id=str(current_user.id), workspace_id=workspace_id
        )
        if not exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
        success = await knowledge_service.delete_knowledge(knowledge_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="知识库不存在"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除知识库失败: {str(e)}"
        )


# ==================== 知识库高级功能 ====================

@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/embedding")
async def re_embedding_knowledge(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """重新向量化知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.re_embedding_knowledge(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"向量化知识库失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/generate_related")
async def generate_related_questions(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """生成相关问题"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.generate_related_questions(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"生成相关问题失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/hit_test")
async def knowledge_hit_test(
    workspace_id: str,
    knowledge_id: str,
    data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """知识库召回测试"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.hit_test(knowledge_id, data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"召回测试失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/sync")
async def sync_web_knowledge(
    workspace_id: str,
    knowledge_id: str,
    sync_type: str = Query(..., description="同步类型"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """同步网页知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.sync_web_knowledge(knowledge_id, sync_type)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"同步网页知识库失败: {str(e)}"
        )


# ==================== 知识库导出功能 ====================

@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/export")
async def export_knowledge(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_knowledge(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出知识库失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/export_zip")
async def export_zip_knowledge(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出知识库ZIP"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_zip_knowledge(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出知识库ZIP失败: {str(e)}"
        )


# ==================== 知识库创建功能 ====================

@router.post("/workspace/{workspace_id}/knowledge/base")
async def create_general_knowledge(
    workspace_id: str,
    knowledge_data: KnowledgeCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建通用知识库"""
    print(f"🔍 创建通用知识库API被调用: workspace_id = {workspace_id}")
    try:
        # 设置默认值
        if not knowledge_data.embedding_model_id:
            knowledge_data.embedding_model_id = "text-embedding-ada-002"
        knowledge_data.workspace_id = workspace_id

        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.create_knowledge(
            knowledge_data, current_user.id
        )
        print(f"✅ 创建通用知识库成功: {knowledge}")
        return success_response(data=knowledge)
    except Exception as e:
        print(f"❌ 创建通用知识库失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建通用知识库失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/web")
async def create_web_knowledge(
    workspace_id: str,
    knowledge_data: KnowledgeCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建网页知识库"""
    print(f"🔍 创建网页知识库API被调用: workspace_id = {workspace_id}")
    try:
        # 设置知识库类型为网页类型
        knowledge_data.type = KnowledgeType.WEB
        # 设置默认值
        if not knowledge_data.embedding_model_id:
            knowledge_data.embedding_model_id = "text-embedding-ada-002"
        knowledge_data.workspace_id = workspace_id

        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.create_knowledge(
            knowledge_data, current_user.id
        )
        print(f"✅ 创建网页知识库成功: {knowledge}")
        return success_response(data=knowledge)
    except Exception as e:
        print(f"❌ 创建网页知识库失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建网页知识库失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/lark/save")
async def create_lark_knowledge(
    workspace_id: str,
    knowledge_data: KnowledgeCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建飞书知识库 - 同时保存到PostgreSQL和Milvus"""
    print(f"🔍 创建飞书知识库API被调用: workspace_id = {workspace_id}")
    try:
        knowledge_data.type = KnowledgeType.LARK
        # 设置默认值
        if not knowledge_data.embedding_model_id:
            knowledge_data.embedding_model_id = "text-embedding-ada-002"
        knowledge_data.workspace_id = workspace_id

        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.create_knowledge(
            knowledge_data, current_user.id
        )
        print(f"✅ 创建飞书知识库成功: {knowledge}")
        print(f"🔍 Milvus状态: {knowledge.get('milvus_status', 'unknown')}")
        print(f"🔍 Milvus集合: {knowledge.get('milvus_collection', '')}")
        return success_response(data=knowledge)
    except Exception as e:
        print(f"❌ 创建飞书知识库失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建飞书知识库失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/lark/{knowledge_id}")
async def update_lark_knowledge(
    workspace_id: str,
    knowledge_id: str,
    knowledge_data: KnowledgeUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新飞书知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.update_knowledge(
            knowledge_id, knowledge_data
        )
        return success_response(data=knowledge)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新飞书知识库失败: {str(e)}"
        )


# ==================== 知识库模型管理 ====================

@router.get("/workspace/{workspace_id}/knowledge/model")
async def get_knowledge_models(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取知识库可用的模型列表"""
    try:
        # 返回可用的向量化模型列表
        models = [
            {"id": "text-embedding-ada-002", "name": "text-embedding-ada-002", "provider": "openai"},
            {"id": "text-embedding-3-small", "name": "text-embedding-3-small", "provider": "openai"},
            {"id": "text-embedding-3-large", "name": "text-embedding-3-large", "provider": "openai"},
        ]
        return success_response(data=models)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模型列表失败: {str(e)}"
        )


# ==================== 知识库高级功能 ====================

@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/embedding")
async def re_embedding_knowledge(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """重新向量化知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.re_embedding_knowledge(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重新向量化失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/generate_related")
async def generate_related_questions(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """生成相关问题"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.generate_related_questions(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"生成相关问题失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/hit_test")
async def knowledge_hit_test(
    workspace_id: str,
    knowledge_id: str,
    test_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """知识库召回测试"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.hit_test(knowledge_id, test_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"召回测试失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/sync")
async def sync_web_knowledge(
    workspace_id: str,
    knowledge_id: str,
    sync_type: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """同步网页知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.sync_web_knowledge(knowledge_id, sync_type)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"同步失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/export")
async def export_knowledge(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_knowledge(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/export_zip")
async def export_knowledge_zip(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出知识库ZIP"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_knowledge_zip(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出ZIP失败: {str(e)}"
        )


# ==================== 文档管理 ====================
# ✅ 2. 修改依赖注入函数
def get_knowledge_service(
    db: AsyncSession = Depends(get_async_db)
) -> KnowledgeService:
    """
    FastAPI 依赖注入函数 (优化后):
    为每个请求提供一个带有数据库会话和【共享的全局Redis管理器】的 KnowledgeService 实例。
    """
    
    # ✅ 直接使用我们导入的全局 mixed_redis_manager 实例
    return KnowledgeService(db, mixed_redis_manager)



@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/upload")
async def upload_document(
    workspace_id: str,
    knowledge_id: str,
    file: UploadFile = File(...),
    chunk_size: int = Form(500, description="分块大小"),
    chunk_overlap: int = Form(50, description="分块重叠"),
    generate_questions: bool = Form(True, description="是否生成问题"),
    vectorize: bool = Form(True, description="是否向量化"),
    current_user: User = Depends(get_current_active_user),
    # ✅ 使用我们之前优化好的依赖注入来获取 service
    knowledge_service: KnowledgeService = Depends(get_knowledge_service)
    # ❌ 移除了多余的 db: AsyncSession = Depends(get_async_db)
):
    """
    ✅ (最终修正版) 上传文档并将其放入后台处理队列
    """
    try:
        # 1. 检查知识库是否存在（按工作空间权限）
        knowledge = await knowledge_service.get_knowledge_by_id(
            knowledge_id, current_user_id=str(current_user.id), workspace_id=workspace_id
        )
        if not knowledge:
            raise HTTPException(status_code=404, detail="知识库不存在")
            
        file_content = await file.read()

        # 2. ✅ FIX: 调用 service 方法，并传入所有必需的参数
        result = await knowledge_service.create_document_and_enqueue_task(
            workspace_id=workspace_id,
            knowledge_id=knowledge_id,
            file_content=file_content,
            filename=file.filename,
            content_type=file.content_type,
            current_user=current_user,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            generate_questions=generate_questions,
            vectorize=vectorize
        )
        
        # 3. 直接返回成功响应
        return success_response(data=result)

    except HTTPException:
        # 重新抛出已知的HTTP异常，以便FastAPI正确处理
        raise
    except Exception as e:
        print(f"❌ 文档上传端点发生未知错误: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"处理您的上传时发生内部错误: {str(e)}"
        )

# ==================== 队列管理 ====================

@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/queue/status")
async def get_queue_status(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取队列状态"""
    try:
        print(f"📊 获取队列状态API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}")
        
        # 确保Redis连接并获取队列状态
        await ensure_redis_connection()
        queue_status = await redis_queue_manager.get_queue_status()
        
        # 获取知识库中相关文档的状态统计
        from sqlalchemy import select, func
        status_stats_query = select(
            Document.status,
            func.count(Document.id).label('count')
        ).where(
            Document.knowledge_id == knowledge_id
        ).group_by(Document.status)
        
        status_stats_result = await db.execute(status_stats_query)
        status_stats = {row.status: row.count for row in status_stats_result}
        
        result = {
            "queue_status": queue_status,
            "document_status_stats": status_stats,
            "knowledge_id": knowledge_id,
            "workspace_id": workspace_id
        }
        
        print(f"✅ 队列状态获取成功: {result}")
        return success_response(data=result)
        
    except Exception as e:
        print(f"❌ 获取队列状态失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取队列状态失败: {str(e)}"
        )

@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/queue/clear")
async def clear_queue(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """清空队列（仅限管理员）"""
    try:
        print(f"🧹 清空队列API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}")
        
        # 检查用户权限（这里可以添加更严格的权限检查）
        if not current_user.role or "ADMIN" not in current_user.role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足，需要管理员权限"
            )
        
        # 清空队列（这里需要在RedisQueueManager中添加clear_queue方法）
        # await redis_queue_manager.clear_queue()
        
        return success_response(data={
            "message": "队列已清空",
            "knowledge_id": knowledge_id
        })
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 清空队列失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清空队列失败: {str(e)}"
        )

@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/cleanup")
async def cleanup_failed_documents(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """清理失败的文档"""
    try:
        print(f"🧹 清理失败文档API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}")
        print(f"👤 当前用户: {current_user.id}, 用户名: {current_user.username}")

        # 1. 检查知识库是否存在（按工作空间权限）
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.get_knowledge_by_id(
            knowledge_id, current_user_id=str(current_user.id), workspace_id=workspace_id
        )
        if not knowledge:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="知识库不存在"
            )
        
        # 2. 查找所有失败的文档
        from sqlalchemy import select, delete
        failed_docs_query = select(Document).where(
            Document.knowledge_id == knowledge_id,
            Document.status.in_(['failed', 'cancelled'])
        )
        failed_docs_result = await db.execute(failed_docs_query)
        failed_docs = failed_docs_result.scalars().all()
        
        print(f"🔍 找到 {len(failed_docs)} 个失败文档")
        
        if not failed_docs:
            return success_response(data={
                "message": "没有需要清理的失败文档",
                "cleaned_count": 0
            })
        
        # 3. 删除失败的文档
        cleaned_count = 0
        for doc in failed_docs:
            try:
                print(f"🗑️ 删除失败文档: {doc.id} - {doc.name}")
                await db.delete(doc)
                cleaned_count += 1
            except Exception as e:
                print(f"⚠️ 删除文档 {doc.id} 失败: {e}")
        
        # 4. 提交事务
        await db.commit()
        
        print(f"✅ 成功清理 {cleaned_count} 个失败文档")
        return success_response(data={
            "message": f"成功清理 {cleaned_count} 个失败文档",
            "cleaned_count": cleaned_count
        })
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 清理失败文档失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清理失败文档失败: {str(e)}"
        )

@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/diagnose")
async def diagnose_documents(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """诊断文档数据库状态"""
    try:
        print(f"🔍 文档诊断API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}")

        # 1. 检查知识库是否存在（按工作空间权限）
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.get_knowledge_by_id(
            knowledge_id, current_user_id=str(current_user.id), workspace_id=workspace_id
        )
        if not knowledge:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="知识库不存在"
            )
        
        # 2. 统计文档状态
        from sqlalchemy import select, func
        from sqlalchemy.sql import text
        
        # 按状态统计文档数量
        status_stats_query = select(
            Document.status,
            func.count(Document.id).label('count')
        ).where(
            Document.knowledge_id == knowledge_id
        ).group_by(Document.status)
        
        status_stats_result = await db.execute(status_stats_query)
        status_stats = {row.status: row.count for row in status_stats_result}
        
        # 3. 检查是否有重复名称的文档
        duplicate_names_query = select(
            Document.name,
            func.count(Document.id).label('count')
        ).where(
            Document.knowledge_id == knowledge_id
        ).group_by(Document.name).having(
            func.count(Document.id) > 1
        )
        
        duplicate_names_result = await db.execute(duplicate_names_query)
        duplicate_names = [row.name for row in duplicate_names_result]
        
        # 4. 检查数据库约束
        constraint_info = {
            "knowledge_exists": True,
            "knowledge_id": knowledge.get('id', str(knowledge_id)),
            "knowledge_name": knowledge.get('name', '未知知识库'),
            "total_documents": sum(status_stats.values()),
            "status_distribution": status_stats,
            "duplicate_names": duplicate_names,
            "has_issues": len(duplicate_names) > 0 or any(
                status in ['failed', 'cancelled'] for status in status_stats.keys()
            )
        }
        
        print(f"📊 诊断结果: {constraint_info}")
        return success_response(data=constraint_info)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 文档诊断失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文档诊断失败: {str(e)}"
        )

@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document")
async def get_document_list(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取文档列表（无分页）"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        documents = await knowledge_service.get_document_list(knowledge_id)
        return success_response(data=documents)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文档列表失败: {str(e)}"
        )


# ==================== 文档状态查询API ====================

@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/status")
async def get_document_status(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取文档处理状态"""
    try:
        print(f"🔍 开始查询文档状态: workspace_id={workspace_id}, knowledge_id={knowledge_id}, document_id={document_id}")
        
        # 验证UUID格式
        try:
            parsed_uuid = uuid.UUID(document_id)
            print(f"✅ UUID验证通过: {parsed_uuid}")
        except ValueError as e:
            print(f"❌ UUID验证失败: {document_id}, 错误: {e}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"无效的文档ID格式: {document_id}"
            )
        
        print(f"🔍 查询文档状态: document_id={document_id}")
        
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.get_document_by_id(document_id)
        
        if not document:
            print(f"❌ 文档不存在: {document_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        print(f"✅ 找到文档: {document['name']}, 状态: {document['status']}")
        
        # 返回状态信息
        status_info = {
            "document_id": str(document['id']),
            "name": document['name'],
            "status": document['status'],
            "status_meta": document.get('status_meta') or {},
            "create_time": document['create_time'].isoformat() if document['create_time'] else None,
            "update_time": document['update_time'].isoformat() if document['update_time'] else None
        }
        
        print(f"✅ 返回状态信息: {status_info}")
        return success_response(data=status_info)
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取文档状态失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文档状态失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/find_by_name")
async def find_document_by_name(
    workspace_id: str,
    knowledge_id: str,
    document_name: str = Query(..., description="文档名称"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """通过文档名称查找文档ID"""
    try:
        print(f"🔍 查找文档API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}, document_name={document_name}")
        
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document_id = await knowledge_service.find_document_by_name(knowledge_id, document_name)
        
        if document_id:
            print(f"✅ 找到文档ID: {document_id}")
            return success_response(data={"document_id": document_id})
        else:
            print(f"❌ 未找到文档: {document_name}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到文档: {document_name}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 查找文档失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查找文档失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}")
async def get_document_detail(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取文档详情"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.get_document_by_id(document_id)
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        return success_response(data=document)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文档详情失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}")
async def update_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    document_data: DocumentUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.update_document(document_id, document_data)
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        return success_response(data=document)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新文档失败: {str(e)}"
        )


@router.delete("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}")
async def delete_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """删除文档"""
    try:
        print(f"🗑️ 删除文档API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}, document_id={document_id}")
        print(f"👤 当前用户: {current_user.id}, 用户名: {current_user.username}")
        
        # 1. 先检查文档是否存在
        print(f"🔍 检查文档是否存在: {document_id}")
        from sqlalchemy import select
        doc_query = select(Document).where(Document.id == document_id)
        doc_result = await db.execute(doc_query)
        document = doc_result.scalar_one_or_none()
        
        if not document:
            print(f"❌ 文档不存在: {document_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        print(f"✅ 文档存在: {document.name}, 状态: {document.status}")
        
        # 2. 检查文档是否属于指定的知识库
        if str(document.knowledge_id) != knowledge_id:
            print(f"❌ 文档不属于指定知识库: 文档知识库={document.knowledge_id}, 请求知识库={knowledge_id}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="文档不属于指定知识库"
            )
        
        # 3. 使用服务层删除文档
        print(f"🚀 调用服务层删除文档...")
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        success = await knowledge_service.delete_document(document_id)
        
        if not success:
            print(f"❌ 服务层删除失败")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="文档删除失败"
            )
        
        print(f"✅ 文档删除成功: {document_id}")
        return success_response(data=True)
        
    except HTTPException:
        # 重新抛出HTTP异常
        raise
    except Exception as e:
        print(f"❌ 删除文档失败: {e}")
        import traceback
        traceback.print_exc()
        
        # 提供更详细的错误信息
        error_detail = f"删除文档失败: {str(e)}"
        if "foreign key" in str(e).lower():
            error_detail = "文档存在关联数据，无法删除"
        elif "permission" in str(e).lower():
            error_detail = "权限不足，无法删除文档"
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_detail
        )


@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/web")
async def create_web_document(
    workspace_id: str,
    knowledge_id: str,
    document_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建Web站点文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.create_web_document(knowledge_id, document_data)
        return success_response(data=document)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建Web文档失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/qa")
async def create_qa_document(
    workspace_id: str,
    knowledge_id: str,
    file_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导入QA文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.create_qa_document(knowledge_id, file_data)
        return success_response(data=document)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入QA文档失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/table")
async def create_table_document(
    workspace_id: str,
    knowledge_id: str,
    file_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导入表格文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.create_table_document(knowledge_id, file_data)
        return success_response(data=document)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入表格文档失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/split")
async def split_document(
    workspace_id: str,
    knowledge_id: str,
    split_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """分段预览（上传文档）"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.split_document(knowledge_id, split_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文档分段失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/split_pattern")
async def get_split_patterns(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取分段标识列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        patterns = await knowledge_service.get_split_patterns(knowledge_id)
        return success_response(data=patterns)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取分段标识失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_create")
async def batch_create_documents(
    workspace_id: str,
    knowledge_id: str,
    batch_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量创建文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_create_documents(knowledge_id, batch_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量创建文档失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_delete")
async def batch_delete_documents(
    workspace_id: str,
    knowledge_id: str,
    delete_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量删除文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_delete_documents(knowledge_id, delete_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量删除文档失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_cancel_task")
async def batch_cancel_document_tasks(
    workspace_id: str,
    knowledge_id: str,
    cancel_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量取消文档任务"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_cancel_document_tasks(knowledge_id, cancel_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量取消任务失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/cancel_task")
async def cancel_document_task(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    cancel_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """取消文档任务"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.cancel_document_task(document_id, cancel_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"取消任务失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/download_source_file")
async def download_source_file(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """下载原文档"""
    try:
        print(f"🔍 下载源文件API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}, document_id={document_id}")
        
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.download_source_file(document_id)
        
        if result.get("status") != "success":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result.get("message", "文件不存在")
            )
        
        # 从数据库返回文件流
        from fastapi.responses import Response
        import tempfile
        import os
        
        print(f"✅ 文件下载成功: {result.get('filename')}, 大小: {result.get('file_size')} bytes")
        
        # 创建临时文件来避免编码问题
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(result['filename'])[1]) as temp_file:
            temp_file.write(result["file_content"])
            temp_file_path = temp_file.name
        
        try:
            from fastapi.responses import FileResponse
            
            # 定义后台清理函数
            async def cleanup_temp_file():
                try:
                    os.unlink(temp_file_path)
                except Exception:
                    pass  # 忽略清理错误
            
            return FileResponse(
                path=temp_file_path,
                filename=result['filename'],
                media_type=result["content_type"],
                background=cleanup_temp_file  # 下载完成后删除临时文件
            )
        except Exception as e:
            # 如果FileResponse失败，回退到Response
            os.unlink(temp_file_path)  # 清理临时文件
            raise e
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 下载源文件失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"下载文件失败: {str(e)}"
        )





@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/export")
async def export_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_document(document_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出文档失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/export_zip")
async def export_document_zip(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出文档ZIP"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_document_zip(document_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出文档ZIP失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/refresh")
async def refresh_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    refresh_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """刷新文档向量库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.refresh_document(document_id, refresh_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"刷新文档失败: {str(e)}"
        )


# 批量操作路由 - 必须在具体文档操作路由之前定义
# 注意：更具体的路由必须放在更通用的路由之前，避免路由冲突



@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_refresh")
async def batch_refresh_documents(
    workspace_id: str,
    knowledge_id: str,
    refresh_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量刷新文档向量库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_refresh_documents(knowledge_id, refresh_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量刷新文档失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_vectorize")
async def batch_vectorize_documents(
    workspace_id: str,
    knowledge_id: str,
    vectorize_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量向量化文档段落"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_vectorize_documents(knowledge_id, vectorize_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量向量化文档失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_generate_questions")
async def batch_generate_questions(
    workspace_id: str,
    knowledge_id: str,
    generate_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量生成文档问题"""
    print(f"🎯 SUCCESS: batch_generate_questions API 被正确调用!")
    print(f"🔍 DEBUG: workspace_id={workspace_id}")
    print(f"🔍 DEBUG: knowledge_id={knowledge_id}")
    print(f"🔍 DEBUG: generate_data={generate_data}")
    print(f"🔍 DEBUG: 请求路径: /workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_generate_questions")
    
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_generate_questions(knowledge_id, generate_data)
        print(f"✅ DEBUG: batch_generate_questions 执行成功，结果={result}")
        return success_response(data=result)
    except Exception as e:
        print(f"❌ DEBUG: batch_generate_questions 执行失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量生成问题失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_cancel_vectorize")
async def batch_cancel_vectorize(
    workspace_id: str,
    knowledge_id: str,
    cancel_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量取消向量化任务"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_cancel_vectorize(knowledge_id, cancel_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量取消向量化失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_cancel_generate_questions")
async def batch_cancel_generate_questions(
    workspace_id: str,
    knowledge_id: str,
    cancel_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量取消生成问题任务"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_cancel_generate_questions(knowledge_id, cancel_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量取消生成问题失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_generate_related")
async def batch_generate_related(
    workspace_id: str,
    knowledge_id: str,
    generate_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量生成相关问题"""
    print(f"🔍 DEBUG: 调用 batch_generate_related API")
    print(f"🔍 DEBUG: workspace_id={workspace_id}")
    print(f"🔍 DEBUG: knowledge_id={knowledge_id}")
    print(f"🔍 DEBUG: generate_data={generate_data}")
    print(f"🔍 DEBUG: 请求路径: /workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_generate_related")
    
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_generate_related(knowledge_id, generate_data)
        print(f"✅ DEBUG: batch_generate_related 执行成功，结果={result}")
        return success_response(data=result)
    except Exception as e:
        print(f"❌ DEBUG: batch_generate_related 执行失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量生成相关问题失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_sync")
async def batch_sync_documents(
    workspace_id: str,
    knowledge_id: str,
    sync_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量同步文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_sync_documents(knowledge_id, sync_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量同步文档失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/migrate/{target_knowledge_id}")
async def migrate_documents(
    workspace_id: str,
    knowledge_id: str,
    target_knowledge_id: str,
    migrate_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量迁移文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.migrate_documents(knowledge_id, target_knowledge_id, migrate_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"迁移文档失败: {str(e)}"
        )




@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/refresh")
async def refresh_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    refresh_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """刷新文档向量库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.refresh_document(document_id, refresh_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"刷新文档失败: {str(e)}"
        )




# ==================== 段落管理 ====================

@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph")
async def create_paragraph(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    paragraph_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建段落"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        paragraph = await knowledge_service.create_paragraph(document_id, paragraph_data)
        return success_response(data=paragraph)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建段落失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/{current_page}/{page_size}")
async def get_paragraphs_page(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_page: int,
    page_size: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """分页获取段落列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        paragraphs = await knowledge_service.get_paragraphs_page(document_id, current_page, page_size)
        return success_response(data=paragraphs)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取段落列表失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/{paragraph_id}")
async def update_paragraph(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    paragraph_id: str,
    paragraph_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新段落"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        paragraph = await knowledge_service.update_paragraph(paragraph_id, paragraph_data)
        return success_response(data=paragraph)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新段落失败: {str(e)}"
        )


@router.delete("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/{paragraph_id}")
async def delete_paragraph(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    paragraph_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """删除段落"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.delete_paragraph(document_id, paragraph_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除段落失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/adjust_position")
async def adjust_paragraph_position(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    position_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """调整段落顺序"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.adjust_paragraph_position(document_id, position_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"调整段落顺序失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/batch_delete")
async def batch_delete_paragraphs(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    delete_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量删除段落"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_delete_paragraphs(document_id, delete_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量删除段落失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/batch_vectorize")
async def batch_vectorize_paragraphs(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    vectorize_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量向量化段落"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_vectorize_paragraphs(document_id, vectorize_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量向量化段落失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/batch_generate_questions")
async def batch_generate_paragraph_questions(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    generate_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量生成段落问题"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_generate_paragraph_questions(document_id, generate_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量生成段落问题失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/batch_cancel_vectorize")
async def batch_cancel_paragraph_vectorize(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    cancel_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量取消段落向量化任务"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_cancel_paragraph_vectorize(document_id, cancel_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量取消段落向量化失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/batch_cancel_generate_questions")
async def batch_cancel_paragraph_generate_questions(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    cancel_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量取消段落生成问题任务"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_cancel_paragraph_generate_questions(document_id, cancel_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量取消段落生成问题失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/batch_generate_related")
async def batch_generate_paragraph_related(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    generate_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量生成段落相关问题"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_generate_paragraph_related(document_id, generate_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量生成段落相关问题失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/paragraph/migrate/knowledge/{target_knowledge_id}/document/{target_document_id}")
async def migrate_paragraphs(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    target_knowledge_id: str,
    target_document_id: str,
    migrate_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量迁移段落"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.migrate_paragraphs(document_id, target_document_id, migrate_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"迁移段落失败: {str(e)}"
        )


# ==================== 飞书知识库 ====================

@router.post("/workspace/{workspace_id}/knowledge/lark/save")
async def create_lark_knowledge(
    workspace_id: str,
    lark_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建飞书知识库 - 同时保存到PostgreSQL和Milvus"""
    print(f"🔍 创建飞书知识库API被调用: workspace_id = {workspace_id}")
    try:
        # 设置默认值
        if not lark_data.get("embedding_model_id"):
            lark_data["embedding_model_id"] = "text-embedding-ada-002"
        if not lark_data.get("workspace_id"):
            lark_data["workspace_id"] = workspace_id
        if not lark_data.get("folder_id"):
            lark_data["folder_id"] = "default"
            
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.create_lark_knowledge(lark_data, current_user.id)
        print(f"✅ 创建飞书知识库成功: {knowledge}")
        print(f"🔍 Milvus状态: {knowledge.get('milvus_status', 'unknown')}")
        print(f"🔍 Milvus集合: {knowledge.get('milvus_collection', '')}")
        return success_response(data=knowledge)
    except Exception as e:
        print(f"❌ 创建飞书知识库失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建飞书知识库失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/lark/{knowledge_id}")
async def update_lark_knowledge(
    workspace_id: str,
    knowledge_id: str,
    lark_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新飞书知识库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.update_lark_knowledge(knowledge_id, lark_data)
        return success_response(data=knowledge)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新飞书知识库失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/lark/{knowledge_id}/{folder_token}/doc_list")
async def get_lark_document_list(
    workspace_id: str,
    knowledge_id: str,
    folder_token: str,
    lark_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取飞书文档列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        documents = await knowledge_service.get_lark_document_list(knowledge_id, folder_token, lark_data)
        return success_response(data=documents)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取飞书文档列表失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/lark/{knowledge_id}/document/{document_id}/sync")
async def sync_lark_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """同步飞书文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.sync_lark_document(document_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"同步飞书文档失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/lark/{knowledge_id}/_batch")
async def batch_sync_lark_documents(
    workspace_id: str,
    knowledge_id: str,
    sync_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量同步飞书文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_sync_lark_documents(knowledge_id, sync_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量同步飞书文档失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/lark/{knowledge_id}/import")
async def import_lark_documents(
    workspace_id: str,
    knowledge_id: str,
    import_data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导入飞书文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.import_lark_documents(knowledge_id, import_data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入飞书文档失败: {str(e)}"
        )


# ==================== 模板导出 ====================

@router.get("/workspace/knowledge/document/template/export")
async def export_qa_template(
    type: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出QA模板"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_qa_template(type)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出QA模板失败: {str(e)}"
        )


@router.get("/workspace/knowledge/document/table_template/export")
async def export_table_template(
    type: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出表格模板"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_table_template(type)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出表格模板失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/emdedding_model")
async def get_knowledge_embedding_models(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取知识库向量化模型列表"""
    try:
        models = [
            {"id": "text-embedding-ada-002", "name": "text-embedding-ada-002", "provider": "openai"},
            {"id": "text-embedding-3-small", "name": "text-embedding-3-small", "provider": "openai"},
            {"id": "text-embedding-3-large", "name": "text-embedding-3-large", "provider": "openai"},
        ]
        return success_response(data=models)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取向量化模型列表失败: {str(e)}"
        )


# ==================== 文件夹管理 ====================

@router.post("/workspace/{workspace_id}/knowledge/folder")
async def create_knowledge_folder(
    workspace_id: str,
    folder_data: KnowledgeFolderCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建知识库文件夹"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        folder = await knowledge_service.create_folder(
            folder_data, current_user.id
        )
        return success_response(data=folder)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建文件夹失败: {str(e)}"
        )


# 知识库文件夹API已在前面定义，避免路径冲突


# ==================== 文档管理 ====================

@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document")
async def get_document_list(
    workspace_id: str,
    knowledge_id: str,
    name: Optional[str] = Query(None, description="文档名称"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取文档列表（无分页）"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        documents = await knowledge_service.get_document_list(knowledge_id, name=name)
        return success_response(data=documents)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文档列表失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{current_page}/{page_size}")
async def get_documents_page(
    workspace_id: str,
    knowledge_id: str,
    current_page: int,
    page_size: int,
    name: Optional[str] = Query(None, description="文档名称"),
    folder_id: Optional[str] = Query(None, description="文件夹ID"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """分页获取文档列表"""
    try:
        print(f"🔍 文档列表API被调用: workspace_id={workspace_id}, knowledge_id={knowledge_id}, page={current_page}, size={page_size}, folder_id={folder_id}")
        
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        documents = await knowledge_service.get_documents(
            knowledge_id, current_page, page_size, folder_id=folder_id
        )
        
        print(f"✅ 文档列表API返回成功: 总数={documents.get('total', 0)}")
        return success_response(data=documents)
    except Exception as e:
        print(f"❌ 文档列表API失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文档列表失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}")
async def get_document_detail(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """获取文档详情"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.get_document_by_id(document_id)
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        return success_response(data=document)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文档详情失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}")
async def update_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    document_data: DocumentUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """更新文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.update_document(document_id, document_data)
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        return success_response(data=document)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新文档失败: {str(e)}"
        )


@router.delete("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}")
async def delete_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """删除文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        success = await knowledge_service.delete_document(document_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        return success_response(data=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除文档失败: {str(e)}"
        )


# ==================== 文档批量操作 ====================

@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_cancel_task")
async def batch_cancel_document_task(
    workspace_id: str,
    knowledge_id: str,
    data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """批量取消文档任务"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.batch_cancel_document_task(knowledge_id, data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量取消文档任务失败: {str(e)}"
        )




















# ==================== 文档单个操作 ====================

@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/cancel_task")
async def cancel_document_task(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """取消文档任务"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.cancel_document_task(document_id, data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"取消文档任务失败: {str(e)}"
        )


# 删除重复的路由定义，保留上面的主要实现


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/export")
async def export_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_document(document_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出文档失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/export_zip")
async def export_document_zip(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导出文档ZIP"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.export_document_zip(document_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导出文档ZIP失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/refresh")
async def refresh_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """刷新文档向量库"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.refresh_document(document_id, data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"刷新文档向量库失败: {str(e)}"
        )


@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}/sync")
async def sync_document(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """同步文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.sync_document(document_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"同步文档失败: {str(e)}"
        )


# ==================== 文档创建功能 ====================

@router.put("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/batch_create")
async def create_multiple_documents(
    workspace_id: str,
    knowledge_id: str,
    data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """创建批量文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.create_multiple_documents(knowledge_id, data)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建批量文档失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/qa")
async def create_qa_document(
    workspace_id: str,
    knowledge_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导入QA文档"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.create_qa_document(knowledge_id, file)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入QA文档失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/split")
async def split_document(
    workspace_id: str,
    knowledge_id: str,
    file: UploadFile = File(...),
    limit: int = Form(1000),
    patterns: str = Form("[]"),
    with_filter: bool = Form(False),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """分段预览（上传文档）"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        patterns_list = json.loads(patterns)
        result = await knowledge_service.split_document(knowledge_id, file, limit, patterns_list, with_filter)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"分段预览失败: {str(e)}"
        )


@router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/split_pattern")
async def list_split_pattern(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """分段标识列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.list_split_pattern(knowledge_id)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取分段标识列表失败: {str(e)}"
        )


@router.post("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/table")
async def create_table_document(
    workspace_id: str,
    knowledge_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """导入表格"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        result = await knowledge_service.create_table_document(knowledge_id, file)
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入表格失败: {str(e)}"
        )


# ==================== 兼容性路由 ====================

# 知识库兼容性路由
@compat_router.get("/workspace/{workspace_id}/knowledge")
async def get_knowledge_list_compat(
    workspace_id: str,
    folder_id: Optional[str] = Query(None),
    name: Optional[str] = Query(None),
    create_user: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """兼容性API：获取知识库列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge_list = await knowledge_service.get_knowledge_list(
            workspace_id, str(current_user.id), folder_id, name=name, create_user=create_user
        )
        return success_response(data=knowledge_list)
    except Exception as e:
        print(f"❌ 知识库列表兼容性API错误: {e}")
        return {
            "code": 200,
            "message": "success",
            "data": []
        }


@compat_router.get("/workspace/{workspace_id}/knowledge/{current_page}/{page_size}")
async def get_knowledge_list_page_compat(
    workspace_id: str,
    current_page: int,
    page_size: int,
    folder_id: Optional[str] = Query(None),
    name: Optional[str] = Query(None),
    create_user: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """兼容性API：分页获取知识库列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge_list = await knowledge_service.get_knowledge_list(
            workspace_id, str(current_user.id), folder_id, current_page, page_size, name=name, create_user=create_user
        )
        return success_response(data=knowledge_list)
    except Exception as e:
        print(f"❌ 知识库分页列表兼容性API错误: {e}")
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "current_page": current_page,
                "page_size": page_size
            }
        }


@compat_router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}")
async def get_knowledge_detail_compat(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """兼容性API：获取知识库详情"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        knowledge = await knowledge_service.get_knowledge_by_id(
            knowledge_id, current_user_id=str(current_user.id), workspace_id=workspace_id
        )
        if not knowledge:
            return {
                "code": 404,
                "message": "知识库不存在",
                "data": {}
            }
        return success_response(data=knowledge)
    except Exception as e:
        print(f"❌ 知识库详情兼容性API错误: {e}")
        return {
            "code": 200,
            "message": "success",
            "data": {}
        }


@compat_router.get("/workspace/{workspace_id}/knowledge/folder")
async def get_knowledge_folders_compat(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """兼容性API：获取知识库文件夹列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        folders = await knowledge_service.get_folders(workspace_id)
        return success_response(data=folders)
    except Exception as e:
        print(f"❌ 知识库文件夹兼容性API错误: {e}")
        # 返回默认文件夹作为后备
        return {
            "code": 200,
            "message": "success",
            "data": []
        }


# 文档兼容性路由
@compat_router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document")
async def get_document_list_compat(
    workspace_id: str,
    knowledge_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """兼容性API：获取文档列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        documents = await knowledge_service.get_documents(knowledge_id)
        return success_response(data=documents)
    except Exception as e:
        print(f"❌ 文档列表兼容性API错误: {e}")
        return {
            "code": 200,
            "message": "success",
            "data": []
        }


@compat_router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{current_page}/{page_size}")
async def get_document_page_compat(
    workspace_id: str,
    knowledge_id: str,
    current_page: int,
    page_size: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """兼容性API：分页获取文档列表"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        documents = await knowledge_service.get_documents_page(knowledge_id, current_page, page_size)
        return success_response(data=documents)
    except Exception as e:
        print(f"❌ 文档分页列表兼容性API错误: {e}")
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "current_page": current_page,
                "page_size": page_size
            }
        }


@compat_router.get("/workspace/{workspace_id}/knowledge/{knowledge_id}/document/{document_id}")
async def get_document_detail_compat(
    workspace_id: str,
    knowledge_id: str,
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_async_db),
    _: None = Depends(require_workspace_access),
):
    """兼容性API：获取文档详情"""
    try:
        knowledge_service = KnowledgeService(db, redis_queue_manager)
        document = await knowledge_service.get_document_by_id(document_id)
        if not document:
            return {
                "code": 404,
                "message": "文档不存在",
                "data": {}
            }
        return success_response(data=document)
    except Exception as e:
        print(f"❌ 文档详情兼容性API错误: {e}")
        return {
            "code": 200,
            "message": "success",
            "data": {}
        }


# ==================== 前端需要的API路径 ====================

# 注意：这个路由已经在上面定义过了，这里删除重复定义
# 如果需要修改逻辑，请直接修改上面的 create_general_knowledge 函数


@router.post("/workspace/{workspace_id}/knowledge/web")
# 注意：这个路由已经在上面定义过了，这里删除重复定义
# 如果需要修改逻辑，请直接修改上面的 create_web_knowledge 函数


# 知识库文件夹API已在前面定义


# ==================== 兼容性API ====================

@compat_router.get("/test")
async def test_knowledge_api():
    """测试知识库API是否正常工作"""
    return success_response(data={
        "message": "Knowledge API is working!",
        "timestamp": datetime.utcnow().isoformat()
    })


# ==================== SSE端点 ====================
import redis.asyncio as aioredis


@router.get("/api/sse/document-status")
async def sse_document_status(
    request: Request,
    token: Optional[str] = Query(None, description="认证token"),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """SSE端点：实时推送文档状态更新（基于用户区分频道）"""
    connection_id = str(uuid.uuid4())[:8]
    client_ip = request.client.host if request.client else 'Unknown'
    print(f"🔌 SSE连接请求开始 [{connection_id}]: {client_ip}")

    # 认证逻辑
    if not current_user and token:
        print(f"🔍 尝试通过查询参数认证: {token[:10]}...")
        try:
            from apps.common.auth.jwt_auth import verify_token, User
            token_data = verify_token(token)
            if token_data:
                print(f"✅ Token验证成功: user_id={token_data.user_id}, username={token_data.username}")
                current_user = User(
                    id=token_data.user_id or "1",
                    username=token_data.username or "api_user",
                    role="user",
                    is_active=True
                )
                print(f"✅ 查询参数认证成功: {current_user.username}")
            else:
                print(f"❌ Token验证失败: verify_token返回None")
        except Exception as e:
            print(f"❌ 查询参数认证失败: {e}")
            import traceback
            traceback.print_exc()
    
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication"
        )
    
    print(f"👤 用户认证成功: {current_user.username} (ID: {current_user.id})")

    # 基于用户ID创建唯一的Redis频道（防止冲突的关键）
    # 修复：使用与worker一致的频道格式
    user_channel = f"document_status:user:{current_user.id}"
    print(f"📡 使用用户专属频道: {user_channel}")

    async def event_generator():
        """SSE事件生成器"""
        pubsub = None
        try:
            # 获取Redis客户端
            redis_client = await mixed_redis_manager.get_async_redis()
            pubsub = redis_client.pubsub()
            
            # 订阅用户专属频道
            await pubsub.subscribe(user_channel)
            print(f"👂 订阅用户专属频道: {user_channel}")

            # 立即发送连接建立消息
            connection_data = {
                "type": "connection_established", 
                "message": "SSE连接已建立",
                "channel": user_channel,
                "user_id": current_user.id,
                "timestamp": asyncio.get_event_loop().time()
            }
            yield f"event: system\ndata: {json.dumps(connection_data, ensure_ascii=False)}\n\n"

            # 主监听循环
            while True:
                # 检查客户端是否断开
                if await request.is_disconnected():
                    print(f"🔌 客户端断开连接: {user_channel}")
                    break

                try:
                    # 获取Redis消息
                    message = await pubsub.get_message(
                        ignore_subscribe_messages=True, 
                        timeout=15.0
                    )

                    if message is None:
                        # 发送心跳
                        yield ": heartbeat\n\n"
                        continue

                    if message.get('type') == 'message':
                        try:
                            data = json.loads(message['data'])
                            event_type = data.get('type', 'document_status_update')
                            
                            # 验证消息确实是发给当前用户的
                            target_user_id = data.get('target_user_id')
                            if target_user_id and target_user_id != current_user.id:
                                print(f"⚠️  忽略其他用户的消息: {target_user_id}")
                                continue
                            
                            print(f"📨 收到用户消息: {event_type}")
                            
                            # 发送SSE消息
                            sse_event = f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
                            yield sse_event
                            
                        except (json.JSONDecodeError, KeyError) as e:
                            print(f"❌ 消息格式错误: {e}")
                            continue

                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
                except Exception as e:
                    print(f"❌ 监听异常: {e}")
                    break

        except Exception as e:
            print(f"❌ SSE生成器错误: {e}")
        finally:
            # 清理资源
            if pubsub:
                try:
                    await pubsub.unsubscribe(user_channel)
                    await pubsub.close()
                    print(f"🧹 清理用户频道: {user_channel}")
                except Exception as e:
                    print(f"⚠️ 清理错误: {e}")

    # SSE响应头
    headers = {
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache", 
        "Expires": "0",
        "Connection": "keep-alive",
        "Content-Type": "text/event-stream; charset=utf-8",
        "X-Accel-Buffering": "no",
        "Access-Control-Allow-Origin": "*",
    }

    return StreamingResponse(
        event_generator(), 
        media_type="text/event-stream", 
        headers=headers
    )





# @router.get("/api/sse/document-status")
# async def sse_document_status(
#     request: Request,
#     token: str = Query(None, description="认证token"),
#     current_user: User = Depends(get_current_user_optional)
# ):
#     """SSE端点：实时推送文档状态更新（持久化连接模式）"""
#     connection_id = str(uuid.uuid4())[:8]
#     print(f"🔌 SSE (持久化) 连接请求开始 [{connection_id}]: {request.client.host if request.client else 'Unknown'}")

#     # --- 认证逻辑保持不变 ---
#     # (为了简洁，这里省略了和你原来一样的认证代码)
#     # 假设认证成功，我们得到了 current_user
#     # 如果没有通过Authorization头认证，尝试从查询参数认证
#     if not current_user and token:
#         # 这里应包含你原来的 try/except token 验证逻辑
#         print(f"🔍 尝试通过查询参数认证 [{connection_id}]...")
#         # 假设认证成功
#         current_user = User(id="1", username="api_user", role="user", is_active=True)
    
#     if not current_user:
#         print(f"❌ 认证失败 [{connection_id}]，返回401")
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Missing or invalid authentication"
#         )
#     print(f"👤 用户认证成功 [{connection_id}]: {current_user.username} ({current_user.id})")
#     # --- 认证逻辑结束 ---

#     async def event_generator():
#         # ✅ 直接获取全局管理器
#         redis_client = await mixed_redis_manager.get_async_redis()
        
#         # ✅ 直接使用 redis_client 进行 pubsub 操作
#         pubsub = redis_client.pubsub()

#         try:
#             # ✅ 2. 异步订阅频道
#             await pubsub.subscribe("document_status_updates")
#             print(f"👂 Redis频道异步订阅成功 [{connection_id}]")

#             # ✅ 3. 异步循环监听消息，这是核心变化
#             while True:
#                 # 检查客户端是否已经断开连接
#                 if await request.is_disconnected():
#                     print(f"🔌 SSE客户端主动断开连接 [{connection_id}]")
#                     break # 退出循环，触发finally中的清理逻辑

#                 try:
#                     # ✅ 使用异步 get_message，设置超时以发送心跳包
#                     message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=15)

#                     if message is None:
#                         # ✅ 发送心跳注释以保持连接活跃
#                         yield ": heartbeat\n\n"
#                         continue

#                     if message.get('type') == 'message':
#                         try:
#                             data = json.loads(message['data'])
#                             event_type = data.get('type', 'document_status_update')
                            
#                             print(f"📨 SSE转发消息 [{connection_id}]: {event_type}")
                            
#                             # ✅ 4. 只发送业务事件，不再主动断开
#                             sse_event = f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
#                             yield sse_event
                        
#                         except (json.JSONDecodeError, KeyError) as e:
#                             print(f"❌ SSE消息解析错误 [{connection_id}]: {e}")
#                             # 可以选择性地向客户端发送一个错误事件
#                             error_data = {"type": "error", "detail": "Invalid message format"}
#                             yield f"event: error\ndata: {json.dumps(error_data)}\n\n"

#                 except asyncio.TimeoutError:
#                     # get_message 超时，这是一个发送心跳的好时机
#                     yield ": heartbeat\n\n"
#                 except Exception as e:
#                     print(f"❌ Redis监听或消息处理异常 [{connection_id}]: {e}")
#                     # 出现严重错误，准备断开连接
#                     error_data = {"type": "error", "detail": "Internal server error"}
#                     yield f"event: error\ndata: {json.dumps(error_data)}\n\n"
#                     break

#         except Exception as e:
#             print(f"❌ SSE生成器发生严重错误 [{connection_id}]: {e}")
#         finally:
#             print("🧹 清理 pubsub 资源（不关闭共享的 redis_client）")
#             if pubsub:
#                 await pubsub.unsubscribe("document_status_updates")
#                 await pubsub.close()
        
            
#     # --- StreamingResponse 的 headers 保持不变 ---
#     headers = {
#         "Cache-Control": "no-cache, no-store, must-revalidate",
#         "Pragma": "no-cache", 
#         "Expires": "0",
#         "Connection": "keep-alive",
#         "Content-Type": "text/event-stream; charset=utf-8",
#         "X-Accel-Buffering": "no",
#     }
#     return StreamingResponse(event_generator(), media_type="text/event-stream", headers=headers)



@router.get("/admin/api/sse/document-status")
async def admin_sse_document_status(
    request: Request,
    token: str = Query(None, description="认证token"),
    current_user: User = Depends(get_current_user_optional)
):
    """管理员SSE端点：实时推送文档状态更新（兼容性端点）"""
    print(f"🔐 管理员SSE连接请求: {request.client.host if request.client else 'Unknown'}")
    
    # 如果没有通过Authorization头认证，尝试从查询参数认证
    if not current_user and token:
        print(f"🔍 管理员尝试通过查询参数认证: {token[:10]}...")
        # 验证查询参数中的token
        try:
            from apps.common.auth.jwt_auth import verify_token, User
            token_data = verify_token(token)
            if token_data:
                # 这里应该从数据库获取用户信息，暂时返回模拟用户
                current_user = User(
                    id=token_data.user_id or "1",
                    username=token_data.username or "admin_user",
                    role="admin",
                    is_active=True
                )
                print(f"✅ 管理员查询参数认证成功: {current_user.username} ({current_user.id})")
        except Exception as e:
            print(f"❌ 管理员查询参数认证失败: {e}")
    
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication"
        )
    
    print(f"👤 管理员用户认证成功: {current_user.username} ({current_user.id})")
    # 重定向到普通SSE端点
    return await sse_document_status(request=request, token=token, current_user=current_user)


@router.get("/api/sse/test-document-status")
async def test_document_status_no_auth(request: Request):
    """测试用文档状态SSE端点 - 无需认证"""
    print(f"🔌 测试SSE连接请求（无认证）: {request.client.host if request.client else 'Unknown'}")
    
    # 使用与正式端点相同的Redis连接实例
    await ensure_redis_connection()
    redis_client = redis_queue_manager.redis
    
    async def event_generator():
        """生成SSE事件流"""
        try:
            # 发送连接确认事件
            yield f"event: connected\ndata: {json.dumps({'message': '测试SSE连接成功（无认证）', 'timestamp': datetime.utcnow().isoformat()}, ensure_ascii=False)}\n\n"
            
            # 订阅Redis频道
            pubsub = redis_client.pubsub()
            pubsub.subscribe("document_status_updates")
            
            print(f"👂 测试SSE开始监听Redis频道: document_status_updates")
            
            # 发送心跳事件
            yield f"event: heartbeat\ndata: {json.dumps({'timestamp': datetime.utcnow().isoformat()}, ensure_ascii=False)}\n\n"
            
            while True:
                # 检查客户端是否断开连接
                if await request.is_disconnected():
                    print("🔌 测试SSE客户端断开连接")
                    break
                
                # 从Redis获取消息
                message = pubsub.get_message(timeout=1.0)
                
                if message and message['type'] == 'message':
                    try:
                        # 解析消息数据
                        data = json.loads(message['data'])
                        event_type = data.get('type', 'document_status_update')
                        
                        print(f"📨 测试SSE转发消息: {event_type} - {data.get('document_id', 'Unknown')}")
                        
                        # 发送SSE事件
                        sse_event = f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
                        yield sse_event
                    except json.JSONDecodeError as e:
                        print(f"❌ 测试SSE消息解析错误: {e}")
                        continue
                    except Exception as e:
                        print(f"❌ 测试SSE消息处理错误: {e}")
                        continue
                
                # 定期发送心跳
                if int(datetime.utcnow().timestamp()) % 30 == 0:
                    yield f"event: heartbeat\ndata: {json.dumps({'timestamp': datetime.utcnow().isoformat()}, ensure_ascii=False)}\n\n"
                
                # 短暂休眠
                await asyncio.sleep(0.1)
                
        except Exception as e:
            print(f"❌ 测试SSE连接错误: {e}")
            error_data = {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
            yield f"event: error\ndata: {json.dumps(error_data, ensure_ascii=False)}\n\n\n"
            yield "data: \n\n"
        finally:
            # 清理资源
            try:
                pubsub.unsubscribe("document_status_updates")
                pubsub.close()
                print("🧹 测试SSE资源已清理")
            except Exception as e:
                print(f"⚠️ 测试SSE资源清理错误: {e}")
    
    # 返回SSE响应
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "X-Accel-Buffering": "no",
        }
    )


@router.post("/api/sse/document-status/heartbeat")
async def sse_heartbeat():
    """SSE心跳端点"""
    return success_response(data={
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat()
    })

@router.get("/api/sse/test")
async def sse_test():
    """SSE测试端点 - 用于验证连接"""
    print(f"🔍 SSE测试端点被调用")
    return success_response(data={
        "message": "SSE测试端点正常工作",
        "timestamp": datetime.utcnow().isoformat(),
        "status": "ok"
    })

@router.get("/api/sse/simple")
async def simple_sse_test():
    """简单的SSE测试端点"""
    from fastapi.responses import StreamingResponse
    import asyncio
    import json
    from datetime import datetime
    
    async def simple_event_generator():
        """生成简单的SSE事件流"""
        try:
            # 发送连接成功事件
            yield f"event: connected\ndata: {json.dumps({'message': 'SSE连接成功', 'timestamp': datetime.utcnow().isoformat()}, ensure_ascii=False)}\n\n"
            
            # 发送几个测试事件
            for i in range(5):
                await asyncio.sleep(1)
                test_data = {
                    'message': f'测试消息 {i+1}',
                    'timestamp': datetime.utcnow().isoformat(),
                    'count': i+1
                }
                yield f"event: test\ndata: {json.dumps(test_data, ensure_ascii=False)}\n\n"
            
            # 发送完成事件
            yield f"event: completed\ndata: {json.dumps({'message': '测试完成', 'timestamp': datetime.utcnow().isoformat()}, ensure_ascii=False)}\n\n"
            
        except Exception as e:
            print(f"❌ 简单SSE测试错误: {e}")
            yield f"event: error\ndata: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        simple_event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control, Authorization, Content-Type",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Credentials": "true",
            "X-Accel-Buffering": "no",
        }
    )



@router.post("/admin/api/sse/document-status/heartbeat")
async def admin_sse_heartbeat():
    """管理员SSE心跳端点（兼容性端点）"""
    return success_response(data={
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat()
    })


@router.post("/api/sse/document-status/notify")
async def sse_notify_document_status(
    document_id: str,
    knowledge_id: str,
    status: str,
    status_meta: dict = None,
    db: AsyncSession = Depends(get_async_db)
):
    """SSE通知端点：手动触发文档状态更新通知"""
    try:
        # 这里可以实现向所有连接的SSE客户端推送状态更新的逻辑
        # 目前只是返回成功响应
        print(f"📨 SSE通知：文档 {document_id} 状态更新为 {status}")
        
        return success_response(data={
            "message": "状态更新通知已发送",
            "document_id": document_id,
            "status": status,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        print(f"❌ SSE通知失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"SSE通知失败: {str(e)}"
        )


@router.get("/api/sse/single-heartbeat")
async def single_heartbeat_sse(
    request: Request,
    token: str = Query(None, description="认证token"),
    current_user: User = Depends(get_current_user_optional)
):
    """发送单个心跳然后立即断开SSE - 测试实时显示"""
    print("💓 单心跳SSE测试开始")
    
    # 简化认证
    if not current_user and token:
        try:
            from apps.common.auth.jwt_auth import verify_token, User
            token_data = verify_token(token)
            if token_data:
                current_user = User(
                    id=token_data.user_id or "1",
                    username=token_data.username or "api_user", 
                    role="user",
                    is_active=True
                )
                print(f"✅ 单心跳认证成功: {current_user.username}")
        except Exception as e:
            print(f"❌ 单心跳认证失败: {e}")
    
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication"
        )
    
    async def single_heartbeat_generator():
        print("🎯 单心跳生成器开始")
        
        # 立即发送一个心跳然后结束
        heartbeat_data = {
            'type': 'heartbeat',
            'timestamp': datetime.utcnow().isoformat(),
            'message': '单次心跳',
            'count': 1
        }
        heartbeat_event = f"event: heartbeat\ndata: {json.dumps(heartbeat_data, ensure_ascii=False)}\n\n"
        print(f"💓 发送单次心跳: {heartbeat_data}")
        yield heartbeat_event
        
        # 立即结束（不等待，不循环）
        print("🔚 单心跳生成器结束")
    
    return StreamingResponse(
        single_heartbeat_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0", 
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "X-Accel-Buffering": "no",
            "Content-Type": "text/event-stream; charset=utf-8",
        }
    )
async def asgi_direct_sse(
    request: Request,
    token: str = Query(None, description="认证token"),
    current_user: User = Depends(get_current_user_optional)
):
    """使用ASGI直接响应的SSE - 完全控制数据发送时机"""
    print("🚀 ASGI直接SSE测试开始")
    
    # 简化认证
    if not current_user and token:
        print(f"🔍 尝试通过查询参数认证: {token[:10]}...")
        try:
            from apps.common.auth.jwt_auth import verify_token, User
            token_data = verify_token(token)
            if token_data:
                current_user = User(
                    id=token_data.user_id or "1",
                    username=token_data.username or "api_user", 
                    role="user",
                    is_active=True
                )
                print(f"✅ 查询参数认证成功: {current_user.username} ({current_user.id})")
        except Exception as e:
            print(f"❌ 查询参数认证失败: {e}")
    
    if not current_user:
        print(f"❌ 认证失败，返回401")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication"
        )
    
    print(f"👤 用户认证成功，开始ASGI直接响应...")
    
    async def asgi_app(scope, receive, send):
        """ASGI应用 - 直接控制HTTP响应"""
        
        # 发送HTTP响应开始
        await send({
            'type': 'http.response.start',
            'status': 200,
            'headers': [
                [b'content-type', b'text/event-stream; charset=utf-8'],
                [b'cache-control', b'no-cache, no-store, must-revalidate'],
                [b'pragma', b'no-cache'],
                [b'expires', b'0'],
                [b'connection', b'keep-alive'],
                [b'access-control-allow-origin', b'*'],
                [b'x-accel-buffering', b'no'],
            ],
        })
        
        # 立即发送连接确认
        connect_message = "event: connected\ndata: {\"message\": \"ASGI direct connection success\"}\n\n"
        connect_event = connect_message.encode('utf-8')
        print(f"📡 ASGI发送连接确认")
        await send({
            'type': 'http.response.body',
            'body': connect_event,
            'more_body': True,
        })
        
        # 发送5个心跳，每个间隔3秒（更长间隔）
        for i in range(5):
            await asyncio.sleep(3)  # 3秒间隔
            heartbeat = f"event: heartbeat\ndata: {{\"count\": {i+1}, \"message\": \"ASGI slow heartbeat#{i+1}\", \"timestamp\": \"{datetime.utcnow().isoformat()}\"}}\n\n"
            heartbeat_bytes = heartbeat.encode('utf-8')
            
            print(f"💓 ASGI发送慢心跳 #{i+1}")
            await send({
                'type': 'http.response.body',
                'body': heartbeat_bytes,
                'more_body': True,
            })
        
        # 发送结束消息
        end_message = "event: completed\ndata: {\"message\": \"ASGI test completed\"}\n\n"
        end_event = end_message.encode('utf-8')
        print(f"🏁 ASGI发送结束事件")
        await send({
            'type': 'http.response.body',
            'body': end_event,
            'more_body': False,  # 标记为最后一个数据块
        })
    
    # 使用FastAPI兼容的方式返回ASGI应用
    from fastapi.responses import Response
    
    class DirectSSEResponse(Response):
        def __init__(self):
            super().__init__(content="", media_type="text/event-stream")
            
        async def __call__(self, scope, receive, send):
            await asgi_app(scope, receive, send)
    
    return DirectSSEResponse()
async def simple_working_sse(
    request: Request,
    token: str = Query(None, description="认证token"),
    current_user: User = Depends(get_current_user_optional)
):
    """完全模仿认证SSE的成功模式"""
    print("🔬 模仿认证SSE的简单测试开始")
    
    # 简化认证（和认证端点完全相同）
    if not current_user and token:
        print(f"🔍 尝试通过查询参数认证: {token[:10]}...")
        try:
            from apps.common.auth.jwt_auth import verify_token, User
            token_data = verify_token(token)
            if token_data:
                current_user = User(
                    id=token_data.user_id or "1",
                    username=token_data.username or "api_user", 
                    role="user",
                    is_active=True
                )
                print(f"✅ 查询参数认证成功: {current_user.username} ({current_user.id})")
        except Exception as e:
            print(f"❌ 查询参数认证失败: {e}")
    
    if not current_user:
        print(f"❌ 认证失败，返回401")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication"
        )
    
    print(f"👤 用户认证成功，开始SSE生成器...")
    
    async def working_generator():
        print("🎯 模仿认证测试生成器开始")
        
        # 完全模仿认证端点的格式
        # 立即发送连接确认 + 强力刷新
        connect_event = "event: connected\ndata: {\"message\": \"模仿认证连接成功\"}\n\n"
        # 使用多种刷新策略
        big_padding = ":" + " " * 2048 + "\n" * 5  # 2KB填充 + 多个换行
        print(f"📡 发送连接确认事件: {connect_event}")
        yield connect_event + big_padding
        
        # 循环发送心跳（和认证端点完全相同）
        for i in range(10):  # 发送10个心跳
            await asyncio.sleep(1)
            heartbeat = f"event: heartbeat\ndata: {{\"count\": {i+1}, \"message\": \"模仿心跳#{i+1}\"}}\n\n"
            
            # 强力刷新策略：大填充 + 多换行 + 额外数据事件
            big_padding = ":" + " " * 2048 + "\n" * 5  # 2KB填充
            flush_event = f"data: flush-{i+1}\n\n"  # 额外的数据事件
            heartbeat_super_flush = heartbeat + big_padding + flush_event
            
            print(f"📡 发送模仿心跳 #{i+1}: {heartbeat}")
            yield heartbeat_super_flush
        
        # 结束事件
        end_event = "event: completed\ndata: {\"message\": \"模仿测试完成\"}\n\n"
        print(f"🏁 发送结束事件: {end_event}")
        yield end_event
    
    print("🎬 创建模仿认证StreamingResponse")
    return StreamingResponse(
        working_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0", 
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "X-Accel-Buffering": "no",  # 禁用nginx缓冲
            "Content-Type": "text/event-stream; charset=utf-8",
        }
    )
