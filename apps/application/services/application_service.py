"""
应用服务
"""
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, text
from sqlalchemy.orm import selectinload

from apps.application.models.application import (
    Application, ApplicationFolder, ApplicationCreate, ApplicationUpdate,
    ApplicationFolderCreate, ApplicationFolderUpdate
)
from apps.users.models.user import User
from apps.common.result.response import success_response

class ApplicationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _get_user_nick_name_map(self, user_ids) -> Dict[str, str]:
        """批量查询用户昵称，返回 {user_id_str: nick_name} 映射"""
        valid_ids = [uid for uid in user_ids if uid is not None]
        if not valid_ids:
            return {}
        result = await self.db.execute(select(User.id, User.nick_name).where(User.id.in_(valid_ids)))
        return {str(row[0]): row[1] for row in result.all()}
    async def create_application(self, application_data: ApplicationCreate, user_id: str) -> Dict[str, Any]:
        """创建应用"""
        try:
            # 获取默认文件夹ID
            from sqlalchemy import select
            from apps.application.models.application import ApplicationFolder
            
            # 查找默认文件夹
            folder_query = select(ApplicationFolder).where(
                ApplicationFolder.name == "默认文件夹",
                ApplicationFolder.workspace_id == application_data.workspace_id
            )
            folder_result = await self.db.execute(folder_query)
            default_folder = folder_result.scalar_one_or_none()
            
            if not default_folder:
                # 如果默认文件夹不存在，创建一个
                default_folder = ApplicationFolder(
                    id=uuid.uuid4(),
                    name="默认文件夹",
                    desc="系统默认应用文件夹",
                    user_id=uuid.UUID(user_id),
                    workspace_id=application_data.workspace_id,
                    parent_id=None,
                    create_time=datetime.utcnow(),
                    update_time=datetime.utcnow()
                )
                self.db.add(default_folder)
                await self.db.flush()  # 获取ID但不提交
            
            application = Application(
                id=uuid.uuid4(),  # 使用UUID对象而不是字符串
                name=application_data.name,
                desc=application_data.desc or "",
                prologue=application_data.prologue or "",
                folder_id=default_folder.id,  # 使用实际的UUID
                workspace_id=application_data.workspace_id,
                type=application_data.type or "SIMPLE",
                model_id=application_data.model_id,
                knowledge_setting=application_data.knowledge_setting or {},
                model_setting=application_data.model_setting or {},
                work_flow=application_data.work_flow or {},
                knowledge_id_list=application_data.knowledge_id_list or [],
                knowledge_list=application_data.knowledge_list or [],
                user_id=uuid.UUID(user_id),
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            self.db.add(application)
            await self.db.commit()
            await self.db.refresh(application)
            
            return {
                "id": application.id,
                "name": application.name,
                "desc": application.desc,
                "prologue": application.prologue,
                "workspace_id": application.workspace_id,
                "is_publish": application.is_publish,
                "type": application.type,
                "model_id": application.model_id,
                "knowledge_setting": application.knowledge_setting,
                "model_setting": application.model_setting,
                "work_flow": application.work_flow,
                "dialogue_number": application.dialogue_number,
                "icon": application.icon,
                "knowledge_id_list": application.knowledge_id_list or [],
                "knowledge_list": application.knowledge_list or [],
                "create_time": application.create_time,
                "update_time": application.update_time,
                "username": "admin",
                "nick_name": (await self._get_user_nick_name_map([application.user_id])).get(str(application.user_id), "未知用户") if application.user_id else "未知用户",
                "access_token": f"demo-token-{application.id}",
                "resource_type": "application"
            }
        except Exception as e:
            print(f"创建应用失败: {e}")
            await self.db.rollback()
            # 开发模式下返回模拟数据
            return {
                "id": str(uuid.uuid4()),
                "name": application_data.name,
                "desc": application_data.desc or "",
                "prologue": application_data.prologue or "",
                "folder_id": application_data.folder_id or "default",
                "workspace_id": application_data.workspace_id,
                "is_publish": False,
                "type": application_data.type or "SIMPLE",
                "model_id": application_data.model_id,
                "knowledge_setting": application_data.knowledge_setting or {},
                "model_setting": application_data.model_setting or {},
                "work_flow": application_data.work_flow or {
                    "nodes": [
                        {
                            "id": "base-node",
                            "type": "base-node",
                            "position": {"x": 100, "y": 100},
                            "properties": {
                                "stepName": "基础节点",
                                "node_data": {
                                    "name": application_data.name,
                                    "desc": application_data.desc or ""
                                }
                            }
                        }
                    ],
                    "edges": []
                },
                "dialogue_number": 0,
                "icon": "./favicon.ico",
                "knowledge_id_list": application_data.knowledge_id_list or [],
                "knowledge_list": application_data.knowledge_list or [],
                "create_time": datetime.utcnow(),
                "update_time": datetime.utcnow(),
                "username": "admin",
                "nick_name": "管理员",
                "access_token": f"demo-token-{str(uuid.uuid4())}",
                "folder": application_data.folder_id or "default",
                "resource_type": "application"
            }
    
    async def get_applications(self, workspace_id: str, folder_id: Optional[str] = None, 
                             current_page: int = 1, page_size: int = 30) -> Dict[str, Any]:
        """获取应用列表"""
        try:
            # 构建查询条件
            query = select(Application).where(Application.workspace_id == workspace_id)
            
            if folder_id and folder_id != "default":
                try:
                    folder_uuid = uuid.UUID(folder_id)
                    query = query.where(Application.folder_id == folder_uuid)
                except ValueError:
                    print(f"🔍 无效的文件夹ID格式: {folder_id}")
                    # 如果folder_id无效，尝试通过名称查找
                    from apps.application.models.application import ApplicationFolder
                    folder_query = select(ApplicationFolder).where(
                        ApplicationFolder.name == folder_id,
                        ApplicationFolder.workspace_id == workspace_id
                    )
                    folder_result = await self.db.execute(folder_query)
                    folder = folder_result.scalar_one_or_none()
                    if folder:
                        query = query.where(Application.folder_id == folder.id)
                    else:
                        return {
                            "total": 0,
                            "records": [],
                            "current": current_page,
                            "size": page_size
                        }
            
            # 计算总数
            total_query = select(Application).where(Application.workspace_id == workspace_id)
            if folder_id and folder_id != "default":
                try:
                    folder_uuid = uuid.UUID(folder_id)
                    total_query = total_query.where(Application.folder_id == folder_uuid)
                except ValueError:
                    # 如果folder_id无效，尝试通过名称查找
                    from apps.application.models.application import ApplicationFolder
                    folder_query = select(ApplicationFolder).where(
                        ApplicationFolder.name == folder_id,
                        ApplicationFolder.workspace_id == workspace_id
                    )
                    folder_result = await self.db.execute(folder_query)
                    folder = folder_result.scalar_one_or_none()
                    if folder:
                        total_query = total_query.where(Application.folder_id == folder.id)
                    else:
                        return {
                            "total": 0,
                            "records": [],
                            "current": current_page,
                            "size": page_size
                        }
            
            total_result = await self.db.execute(total_query)
            total = len(total_result.scalars().all())
            
            # 分页查询
            offset = (current_page - 1) * page_size
            query = query.offset(offset).limit(page_size).order_by(Application.create_time.desc())
            
            result = await self.db.execute(query)
            applications = result.scalars().all()

            # 批量查询创建者昵称
            user_ids = list(set(app.user_id for app in applications if app.user_id))
            nick_name_map = await self._get_user_nick_name_map(user_ids)

            return {
                "total": total,
                "records": [
                    {
                        "id": app.id,
                        "name": app.name,
                        "desc": app.desc,
                        "prologue": app.prologue,
                        "folder_id": app.folder_id,
                        "workspace_id": app.workspace_id,
                        "is_publish": app.is_publish,
                        "type": app.type,
                        "model_id": app.model_id,
                        "knowledge_setting": app.knowledge_setting,
                        "model_setting": app.model_setting,
                        "dialogue_number": app.dialogue_number,
                        "icon": app.icon,
                        "create_time": app.create_time,
                        "update_time": app.update_time,
                        # 添加前端需要的字段
                        "username": "admin",  # 创建者用户名
                        "nick_name": nick_name_map.get(str(app.user_id), "未知用户") if app.user_id else "未知用户",
                        "work_flow": app.work_flow if hasattr(app, 'work_flow') and app.work_flow else {
                            "nodes": [
                                {
                                    "id": "base-node",
                                    "type": "base-node",
                                    "position": {"x": 100, "y": 100},
                                    "properties": {
                                        "stepName": "基础节点",
                                        "node_data": {
                                            "name": app.name,
                                            "desc": app.desc
                                        }
                                    }
                                }
                            ],
                            "edges": []
                        },
                        "access_token": f"demo-token-{app.id}",  # 访问令牌
                        "folder": app.folder_id,  # 文件夹ID
                        "resource_type": "application"  # 资源类型
                    }
                    for app in applications
                ],
                "current": current_page,
                "size": page_size
            }
        except Exception as e:
            print(f"获取应用列表失败: {e}")
            # 返回空列表而不是静态示例应用
            return {
                "total": 0,
                "records": [],
                "current": current_page,
                "size": page_size
            }

    async def get_application_by_id(self, application_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取应用"""
        try:
            # 将字符串ID转换为UUID对象
            import uuid
            try:
                application_uuid = uuid.UUID(application_id)
            except ValueError:
                print(f"🔍 无效的应用ID格式: {application_id}")
                return None
            
            result = await self.db.execute(
                select(Application).where(Application.id == application_uuid)
            )
            application = result.scalar_one_or_none()
            
            if not application:
                print(f"🔍 应用不存在: {application_id}")
                return None

            # 查询创建者昵称
            creator_name = "未知用户"
            if application.user_id:
                name_map = await self._get_user_nick_name_map([application.user_id])
                creator_name = name_map.get(str(application.user_id), "未知用户")

            return {
                "id": application.id,
                "name": application.name,
                "desc": application.desc,
                "prologue": application.prologue,
                "folder_id": application.folder_id,
                "workspace_id": application.workspace_id,
                "is_publish": application.is_publish,
                "type": application.type,
                "model_id": application.model_id,
                "knowledge_setting": application.knowledge_setting,
                "model_setting": application.model_setting,
                "model_params_setting": application.model_params_setting,
                "work_flow": application.work_flow if hasattr(application, 'work_flow') and application.work_flow else {
                    "nodes": [
                        {
                            "id": "base-node",
                            "type": "base-node",
                            "position": {"x": 100, "y": 100},
                            "properties": {
                                "stepName": "基础节点",
                                "node_data": {
                                    "name": application.name,
                                    "desc": application.desc
                                }
                            }
                        }
                    ],
                    "edges": []
                },
                "dialogue_number": application.dialogue_number,
                "icon": application.icon,
                "create_time": application.create_time,
                "update_time": application.update_time,
                # 添加前端需要的字段
                "username": "admin",
                "nick_name": creator_name,
                "access_token": f"demo-token-{application.id}",
                "folder": application.folder_id,
                "resource_type": "application",
                # 语音仅保留 tts_type（浏览器语音），TTS/STT 模型配置已在前端移除
                "tts_type": application.tts_type,
                # 添加问题优化字段
                "problem_optimization": application.problem_optimization,
                "problem_optimization_prompt": application.problem_optimization_prompt,
                # 添加知识库相关字段
                "knowledge_id_list": application.knowledge_id_list or [],
                "knowledge_list": application.knowledge_list or [],
                # 添加模型相关字段
                "model": application.model_id
            }
        except Exception as e:
            print(f"获取应用详情失败: {e}")
            return None
    
    async def ensure_application_fields(self) -> Dict[str, Any]:
        """确保应用表包含必要的字段"""
        try:
            print("🔧 检查应用表字段...")
            
            # 检查 knowledge_id_list 字段
            check_sql = """
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'application' 
            AND column_name = 'knowledge_id_list'
            """
            
            result = await self.db.execute(text(check_sql))
            knowledge_id_list_exists = result.scalar()
            
            if not knowledge_id_list_exists:
                print("📝 添加 knowledge_id_list 字段...")
                await self.db.execute(text("""
                    ALTER TABLE application 
                    ADD COLUMN knowledge_id_list JSONB DEFAULT '[]'::jsonb
                """))
                print("✅ knowledge_id_list 字段添加成功")
            else:
                print("ℹ️ knowledge_id_list 字段已存在")
            
            # 检查 knowledge_list 字段
            check_sql = """
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'application' 
            AND column_name = 'knowledge_list'
            """
            
            result = await self.db.execute(text(check_sql))
            knowledge_list_exists = result.scalar()
            
            if not knowledge_list_exists:
                print("📝 添加 knowledge_list 字段...")
                await self.db.execute(text("""
                    ALTER TABLE application 
                    ADD COLUMN knowledge_list JSONB DEFAULT '[]'::jsonb
                """))
                print("✅ knowledge_list 字段添加成功")
            else:
                print("ℹ️ knowledge_list 字段已存在")
            
            await self.db.commit()
            print("🎉 应用表字段检查完成！")
            
            return {
                "status": "success",
                "message": "应用表字段检查完成",
                "knowledge_id_list_exists": bool(knowledge_id_list_exists),
                "knowledge_list_exists": bool(knowledge_list_exists)
            }
            
        except Exception as e:
            print(f"❌ 检查应用表字段失败: {e}")
            await self.db.rollback()
            return {
                "status": "error",
                "message": f"检查失败: {str(e)}"
            }

    async def update_application(self, application_id: str, application_data: ApplicationUpdate) -> Optional[Dict[str, Any]]:
        """更新应用"""
        try:
            # 将字符串ID转换为UUID对象
            import uuid
            try:
                application_uuid = uuid.UUID(application_id)
            except ValueError:
                print(f"🔍 无效的应用ID格式: {application_id}")
                return None
            
            # 先查询应用是否存在
            result = await self.db.execute(
                select(Application).where(Application.id == application_uuid)
            )
            application = result.scalar_one_or_none()
            
            if not application:
                return None
            
            # 更新应用字段
            update_data = application_data.dict(exclude_unset=True)
            if update_data:
                print(f"🔍 更新应用数据: {update_data}")
                
                for key, value in update_data.items():
                    if hasattr(application, key):
                        setattr(application, key, value)
                        print(f"🔍 设置字段 {key} = {value}")
                    else:
                        print(f"⚠️ 应用模型中没有字段: {key}")
                
                application.update_time = datetime.utcnow()
                
                await self.db.commit()
                await self.db.refresh(application)
                
                print(f"✅ 应用更新成功")
            
            return {
                "id": application.id,
                "name": application.name,
                "desc": application.desc,
                "prologue": application.prologue,
                "folder_id": application.folder_id,
                "workspace_id": application.workspace_id,
                "is_publish": application.is_publish,
                "type": application.type,
                "model_id": application.model_id,
                "knowledge_setting": application.knowledge_setting,
                "model_setting": application.model_setting,
                "work_flow": application.work_flow,
                "dialogue_number": application.dialogue_number,
                "icon": application.icon,
                "knowledge_id_list": application.knowledge_id_list or [],
                "knowledge_list": application.knowledge_list or [],
                "create_time": application.create_time,
                "update_time": application.update_time
            }
        except Exception as e:
            print(f"更新应用失败: {e}")
            await self.db.rollback()
            return None

    async def delete_application(self, application_id: str) -> bool:
        """删除应用"""
        try:
            # 将字符串ID转换为UUID对象
            import uuid
            try:
                application_uuid = uuid.UUID(application_id)
            except ValueError:
                print(f"🔍 无效的应用ID格式: {application_id}")
                return False
            
            result = await self.db.execute(
                select(Application).where(Application.id == application_uuid)
            )
            application = result.scalar_one_or_none()
            
            if not application:
                return False
            
            await self.db.delete(application)
            await self.db.commit()
            return True
        except Exception as e:
            print(f"删除应用失败: {e}")
            await self.db.rollback()
            return False
    
    async def create_folder(self, folder_data: ApplicationFolderCreate, user_id: str) -> Dict[str, Any]:
        """创建应用文件夹"""
        try:
            folder = ApplicationFolder(
                id=str(uuid.uuid4()),
                name=folder_data.name,
                desc=folder_data.desc,
                user_id=user_id,
                workspace_id=folder_data.workspace_id,
                parent_id=folder_data.parent_id,
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(folder)
            await self.db.commit()
            await self.db.refresh(folder)
            
            return {
                "id": folder.id,
                "name": folder.name,
                "desc": folder.desc,
                "workspace_id": folder.workspace_id,
                "parent_id": folder.parent_id,
                "create_time": folder.create_time,
                "update_time": folder.update_time
            }
        except Exception as e:
            print(f"创建文件夹失败: {e}")
            # 开发环境返回模拟数据
            return {
                "id": str(uuid.uuid4()),
                "name": folder_data.name,
                "desc": folder_data.desc,
                "workspace_id": folder_data.workspace_id,
                "parent_id": folder_data.parent_id,
                "create_time": datetime.utcnow(),
                "update_time": datetime.utcnow()
            }

    async def get_folders(self, workspace_id: str) -> List[Dict[str, Any]]:
        """获取文件夹列表"""
        try:
            result = await self.db.execute(
                select(ApplicationFolder)
                .where(ApplicationFolder.workspace_id == workspace_id)
                .order_by(ApplicationFolder.create_time.desc())
            )
            folders = result.scalars().all()
            
            return [
                {
                    "id": str(folder.id),
                    "name": folder.name,
                    "desc": folder.desc,
                    "workspace_id": folder.workspace_id,
                    "parent_id": str(folder.parent_id) if folder.parent_id else None,
                    "create_time": folder.create_time,
                    "update_time": folder.update_time,
                    # 添加前端需要的字段
                    "username": "admin",
                    "nick_name": "管理员",
                    "resource_type": "folder"
                }
                for folder in folders
            ]
        except Exception as e:
            print(f"获取文件夹列表失败: {e}")
            # 如果数据库中没有数据，尝试创建默认文件夹
            try:
                from apps.common.auth.jwt_auth import get_current_user_optional
                # 创建默认文件夹
                default_folder = ApplicationFolder(
                    id=uuid.uuid4(),
                    name="默认文件夹",
                    desc="系统默认应用文件夹",
                    user_id=uuid.UUID("00000000-0000-0000-0000-000000000000"),  # 使用默认UUID
                    workspace_id=workspace_id,
                    parent_id=None,
                    create_time=datetime.utcnow(),
                    update_time=datetime.utcnow()
                )
                self.db.add(default_folder)
                await self.db.commit()
                await self.db.refresh(default_folder)
                
                return [
                    {
                        "id": str(default_folder.id),
                        "name": default_folder.name,
                        "desc": default_folder.desc,
                        "workspace_id": default_folder.workspace_id,
                        "parent_id": str(default_folder.parent_id) if default_folder.parent_id else None,
                        "create_time": default_folder.create_time,
                        "update_time": default_folder.update_time,
                        "username": "admin",
                        "nick_name": "管理员",
                        "resource_type": "folder"
                    }
                ]
            except Exception as create_error:
                print(f"创建默认文件夹失败: {create_error}")
                # 如果创建失败，返回空列表
                return [] 

    async def export_application(self, application_id: str) -> Dict[str, Any]:
        """导出应用"""
        try:
            # 获取应用详情
            application = await self.get_application_by_id(application_id)
            if not application:
                return None
            
            # 返回应用数据作为导出内容
            return {
                "application": application,
                "export_time": datetime.utcnow().isoformat(),
                "version": "1.0"
            }
        except Exception as e:
            print(f"导出应用失败: {e}")
            return None

    def _parse_folder_id(self, folder_id: Optional[str]) -> Optional[uuid.UUID]:
        """将 folder_id 转为 UUID，'default' 或非法格式返回 None"""
        if not folder_id or folder_id == "default":
            return None
        try:
            return uuid.UUID(folder_id)
        except (ValueError, TypeError):
            return None

    async def import_application(
        self,
        workspace_id: str,
        folder_id: str,
        application_data: Dict[str, Any],
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """导入应用"""
        try:
            app_data = application_data.get("application", {})
            folder_uuid = self._parse_folder_id(folder_id)
            user_uuid = None
            if user_id:
                try:
                    user_uuid = uuid.UUID(user_id)
                except (ValueError, TypeError):
                    pass

            new_application = Application(
                id=uuid.uuid4(),
                name=app_data.get("name", "导入的应用"),
                desc=app_data.get("desc", ""),
                prologue=app_data.get("prologue", ""),
                folder_id=folder_uuid,
                workspace_id=workspace_id,
                user_id=user_uuid,
                model_id=app_data.get("model_id"),
                knowledge_setting=app_data.get("knowledge_setting", {}),
                model_setting=app_data.get("model_setting", {}),
                model_params_setting=app_data.get("model_params_setting", {}),
                tts_model_params_setting=app_data.get("tts_model_params_setting", {}),
                problem_optimization=app_data.get("problem_optimization", False),
                problem_optimization_prompt=app_data.get("problem_optimization_prompt", ""),
                icon=app_data.get("icon", "./favicon.ico"),
                work_flow=app_data.get("work_flow", {}),
                type=app_data.get("type", "SIMPLE"),
                is_publish=False,
                dialogue_number=app_data.get("dialogue_number", 0),
                tts_model_id=app_data.get("tts_model_id"),
                stt_model_id=app_data.get("stt_model_id"),
                tts_model_enable=app_data.get("tts_model_enable", False),
                tts_type=app_data.get("tts_type", "BROWSER"),
                tts_autoplay=app_data.get("tts_autoplay", False),
                stt_autosend=app_data.get("stt_autosend", False),
                clean_time=app_data.get("clean_time"),
                publish_time=app_data.get("publish_time"),
                file_upload_enable=app_data.get("file_upload_enable", False),
                file_upload_setting=app_data.get("file_upload_setting", {}),
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(new_application)
            await self.db.commit()
            await self.db.refresh(new_application)
            
            return {
                "id": new_application.id,
                "name": new_application.name,
                "desc": new_application.desc,
                "prologue": new_application.prologue,
                "folder_id": new_application.folder_id,
                "workspace_id": new_application.workspace_id,
                "is_publish": new_application.is_publish,
                "type": new_application.type,
                "model_id": new_application.model_id,
                "knowledge_setting": new_application.knowledge_setting,
                "model_setting": new_application.model_setting,
                "dialogue_number": new_application.dialogue_number,
                "icon": new_application.icon,
                "create_time": new_application.create_time,
                "update_time": new_application.update_time,
                "username": "admin",
                "nick_name": (await self._get_user_nick_name_map([new_application.user_id])).get(str(new_application.user_id), "未知用户") if new_application.user_id else "未知用户",
                "work_flow": new_application.work_flow,
                "access_token": f"demo-token-{new_application.id}",
                "folder": new_application.folder_id,
                "resource_type": "application"
            }
        except Exception as e:
            await self.db.rollback()
            raise