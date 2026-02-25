 # 知识库文件夹API - 必须在知识库获取API之前定义
@router.get("/workspace/{workspace_id}/knowledge/folder")
async def get_knowledge_folders_early(
    workspace_id: str,
    db: AsyncSession = Depends(get_async_db)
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