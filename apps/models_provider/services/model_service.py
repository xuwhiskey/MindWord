"""
模型服务层
"""
import uuid
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload

from apps.models_provider.models.model import (
    Model, ModelCreate, ModelUpdate
)
from apps.common.result.response import success_response


class ModelService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_model(self, model_data: ModelCreate, user_id: str) -> Dict[str, Any]:
        """创建模型"""
        try:
            # 将credential字典转换为JSON字符串
            credential_str = ""
            if model_data.credential:
                try:
                    credential_str = json.dumps(model_data.credential, ensure_ascii=False)
                except Exception as e:
                    print(f"转换credential为JSON失败: {e}")
                    credential_str = "{}"
            
            # 生成模型参数表单
            model_params_form = model_data.model_params_form or []
            if not model_params_form:
                # 根据提供者生成默认参数表单（仅 ollama / oneapi）
                if model_data.provider == "ollama":
                    from apps.models_provider.impl.fastapi_ollama_provider import OllamaModelCredential
                    ollama_credential = OllamaModelCredential()
                    model_params_form = ollama_credential.get_model_params_setting_form(model_data.model_name)
                elif model_data.provider == "oneapi":
                    from apps.models_provider.impl.fastapi_oneapi_provider import OneAPIModelCredential
                    oneapi_credential = OneAPIModelCredential()
                    model_params_form = oneapi_credential.get_model_params_setting_form(model_data.model_name)
            
            # 创建模型实例
            model = Model(
                name=model_data.name,
                model_type=model_data.model_type,
                model_name=model_data.model_name,
                provider=model_data.provider,
                credential=credential_str,
                meta=model_data.meta or {},
                model_params_form=model_params_form,
                workspace_id=model_data.workspace_id,
                user_id=user_id,
                status="SUCCESS",
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(model)
            await self.db.commit()
            await self.db.refresh(model)
            
            return {
                "id": str(model.id),
                "name": model.name,
                "status": model.status,
                "model_type": model.model_type,
                "model_name": model.model_name,
                "user_id": str(model.user_id) if model.user_id else None,
                "provider": model.provider,
                "credential": model.credential,
                "meta": model.meta,
                "model_params_form": model.model_params_form,
                "workspace_id": model.workspace_id,
                "create_time": model.create_time,
                "update_time": model.update_time
            }
        except Exception as e:
            print(f"❌ 创建模型失败: {e}")
            await self.db.rollback()
            raise e
    
    async def get_models(self, workspace_id: str, current_page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        """获取模型列表（分页）"""
        try:
            # 计算偏移量
            offset = (current_page - 1) * page_size
            
            # 获取总数
            total_result = await self.db.execute(
                select(Model).where(Model.workspace_id == workspace_id)
            )
            total = len(total_result.scalars().all())
            
            # 获取分页数据
            result = await self.db.execute(
                select(Model)
                .where(Model.workspace_id == workspace_id)
                .order_by(Model.create_time.desc())
                .offset(offset)
                .limit(page_size)
            )
            models = result.scalars().all()
            
            # 转换为字典列表
            page_models = [
                {
                    "id": str(model.id),
                    "name": model.name,
                    "status": model.status,
                    "model_type": model.model_type,
                    "model_name": model.model_name,
                    "user_id": str(model.user_id) if model.user_id else None,
                    "provider": model.provider,
                    "credential": model.credential,
                    "meta": model.meta,
                    "model_params_form": model.model_params_form,
                    "workspace_id": model.workspace_id,
                    "create_time": model.create_time,
                    "update_time": model.update_time
                }
                for model in models
            ]
            
            return {
                "total": total,
                "records": page_models,
                "current": current_page,
                "size": page_size
            }
        except Exception as e:
            print(f"❌ 获取模型列表失败: {e}")
            raise e
    
    async def get_model_by_id(self, model_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取模型"""
        try:
            # 尝试将字符串ID转换为UUID
            try:
                model_uuid = uuid.UUID(model_id)
            except ValueError:
                print(f"❌ 无效的模型ID格式: {model_id}")
                return None
            
            result = await self.db.execute(
                select(Model).where(Model.id == model_uuid)
            )
            model = result.scalar_one_or_none()
            
            if not model:
                print(f"❌ 数据库中未找到模型: {model_id}")
                return None
            
            result = {
                "id": str(model.id),
                "name": model.name,
                "status": model.status,
                "model_type": model.model_type,
                "model_name": model.model_name,
                "user_id": str(model.user_id) if model.user_id else None,
                "provider": model.provider,
                "credential": model.credential,
                "meta": model.meta,
                "model_params_form": model.model_params_form,
                "workspace_id": model.workspace_id,
                "create_time": model.create_time,
                "update_time": model.update_time
            }
            print(f"🔍 get_model_by_id 返回的数据: {result}")
            return result
        except Exception as e:
            print(f"❌ 获取模型失败: {e}")
            raise e
    
    async def update_model(self, model_id: str, model_data: ModelUpdate) -> Optional[Dict[str, Any]]:
        """更新模型"""
        try:
            update_data = {}
            for field, value in model_data.dict(exclude_unset=True).items():
                if value is not None:
                    # 特殊处理credential字段，将字典转换为JSON字符串
                    if field == "credential" and isinstance(value, dict):
                        try:
                            update_data[field] = json.dumps(value, ensure_ascii=False)
                        except Exception as e:
                            print(f"转换credential为JSON失败: {e}")
                            update_data[field] = "{}"
                    else:
                        update_data[field] = value
            
            if update_data:
                update_data["update_time"] = datetime.utcnow()
                # 尝试将字符串ID转换为UUID
                try:
                    model_uuid = uuid.UUID(model_id)
                except ValueError:
                    print(f"❌ 无效的模型ID格式: {model_id}")
                    return None
                
                await self.db.execute(
                    update(Model)
                    .where(Model.id == model_uuid)
                    .values(**update_data)
                )
                await self.db.commit()
            
            return await self.get_model_by_id(model_id)
        except Exception as e:
            print(f"❌ 更新模型失败: {e}")
            await self.db.rollback()
            raise e
    
    async def delete_model(self, model_id: str) -> bool:
        """删除模型"""
        try:
            # 尝试将字符串ID转换为UUID
            try:
                model_uuid = uuid.UUID(model_id)
            except ValueError:
                print(f"❌ 无效的模型ID格式: {model_id}")
                return False
            
            # 先检查模型是否存在
            check_result = await self.db.execute(
                select(Model).where(Model.id == model_uuid)
            )
            model = check_result.scalar_one_or_none()
            
            if not model:
                print(f"❌ 模型不存在: {model_id}")
                return False
            
            # 删除模型
            await self.db.execute(
                delete(Model).where(Model.id == model_uuid)
            )
            await self.db.commit()
            print(f"✅ 模型删除成功: {model_id}")
            return True
        except Exception as e:
            print(f"❌ 删除模型失败: {e}")
            await self.db.rollback()
            raise e
    
    async def get_user_models(self, user_id: str, workspace_id: str = "default") -> List[Dict[str, Any]]:
        """获取用户的模型列表"""
        try:
            # 尝试将字符串ID转换为UUID
            try:
                user_uuid = uuid.UUID(user_id)
            except ValueError:
                print(f"❌ 无效的用户ID格式: {user_id}")
                return []
            
            result = await self.db.execute(
                select(Model)
                .where(Model.user_id == user_uuid, Model.workspace_id == workspace_id)
                .order_by(Model.create_time.desc())
            )
            models = result.scalars().all()
            
            return [
                {
                    "id": str(model.id),
                    "name": model.name,
                    "status": model.status,
                    "model_type": model.model_type,
                    "model_name": model.model_name,
                    "user_id": str(model.user_id) if model.user_id else None,
                    "provider": model.provider,
                    "credential": model.credential,
                    "meta": model.meta,
                    "model_params_form": model.model_params_form,
                    "workspace_id": model.workspace_id,
                    "create_time": model.create_time,
                    "update_time": model.update_time
                }
                for model in models
            ]
        except Exception as e:
            print(f"❌ 获取用户模型列表失败: {e}")
            raise e
    
    async def get_model_params_form(self, model_id: str) -> Optional[Dict[str, Any]]:
        """获取模型参数表单"""
        try:
            model = await self.get_model_by_id(model_id)
            if not model:
                return None
            
            # 如果模型已经有参数表单，检查是否需要更新
            model_params_form = model.get("model_params_form")
            
            # 检查参数表单是否有正确的input_type字段
            should_regenerate = False
            if model_params_form and isinstance(model_params_form, list) and len(model_params_form) > 0:
                first_field = model_params_form[0]
                if 'input_type' not in first_field or not first_field.get('input_type'):
                    should_regenerate = True
            
            if model_params_form is not None and model_params_form != [] and not should_regenerate:
                return {
                    "form": model_params_form,
                    "default_values": model.get("meta", {}).get("default_values", {})
                }
            
            # 如果没有参数表单，根据提供者和模型名称生成
            provider = model.get("provider")
            model_name = model.get("model_name")
            
            if provider == "ollama":
                from apps.models_provider.impl.fastapi_ollama_provider import OllamaModelCredential
                ollama_credential = OllamaModelCredential()
                form = ollama_credential.get_model_params_setting_form(model_name)
                return {"form": form, "default_values": {}}
            elif provider == "oneapi":
                from apps.models_provider.impl.fastapi_oneapi_provider import OneAPIModelCredential
                oneapi_credential = OneAPIModelCredential()
                form = oneapi_credential.get_model_params_setting_form(model_name)
                return {"form": form, "default_values": {}}
            else:
                # 默认返回空表单
                return {
                    "form": [],
                    "default_values": {}
                }
        except Exception as e:
            print(f"❌ 获取模型参数表单失败: {e}")
            raise e
    
    async def clear_model_params_form(self, model_id: str) -> bool:
        """清除模型的参数表单，让它重新生成"""
        try:
            model = await self.get_model_by_id(model_id)
            if not model:
                return False
            
            # 更新数据库中的参数表单为空
            result = await self.db.execute(
                select(Model).where(Model.id == uuid.UUID(model_id))
            )
            db_model = result.scalar_one_or_none()
            if db_model:
                db_model.model_params_form = []
                await self.db.commit()
    
                return True
            return False
        except Exception as e:
            print(f"❌ 清除模型参数表单失败: {e}")
            await self.db.rollback()
            return False
    
    async def update_model_params_form(self, model_id: str, form_data: list) -> bool:
        """更新模型参数表单"""
        try:
            # 尝试将字符串ID转换为UUID
            try:
                model_uuid = uuid.UUID(model_id)
            except ValueError:
                print(f"❌ 无效的模型ID格式: {model_id}")
                return False
            
            # 更新数据库中的模型参数表单
            await self.db.execute(
                update(Model)
                .where(Model.id == model_uuid)
                .values(
                    model_params_form=form_data,
                    update_time=datetime.utcnow()
                )
            )
            await self.db.commit()
            print(f"✅ 模型参数表单更新成功: {model_id}")
            return True
        except Exception as e:
            print(f"❌ 更新模型参数表单失败: {e}")
            await self.db.rollback()
            raise e
    
    async def get_model_types(self) -> List[Dict[str, Any]]:
        """获取模型类型列表"""
        return [
            {
                "type": "LLM",
                "name": "大语言模型",
                "description": "用于文本生成和对话的大语言模型"
            },
            {
                "type": "EMBEDDING",
                "name": "向量模型",
                "description": "用于文本向量化的嵌入模型"
            },
            {
                "type": "TTS",
                "name": "语音合成",
                "description": "文本转语音模型"
            },
            {
                "type": "STT",
                "name": "语音识别",
                "description": "语音转文本模型"
            }
        ]
    
    async def get_model_list(self, workspace_id: str = None, model_type: str = None) -> List[Dict[str, Any]]:
        """获取所有模型列表（不分页）"""
        try:
            query = select(Model)
            
            # 如果指定了工作空间ID，添加过滤条件
            if workspace_id:
                query = query.where(Model.workspace_id == workspace_id)
            
            # 如果指定了模型类型，添加过滤条件
            if model_type:
                query = query.where(Model.model_type == model_type)
            
            # 按创建时间倒序排列
            query = query.order_by(Model.create_time.desc())
            
            result = await self.db.execute(query)
            models = result.scalars().all()
            
            return [
                {
                    "id": str(model.id),
                    "name": model.name,
                    "status": model.status,
                    "model_type": model.model_type,
                    "model_name": model.model_name,
                    "user_id": str(model.user_id) if model.user_id else None,
                    "provider": model.provider,
                    "credential": model.credential,
                    "meta": model.meta,
                    "model_params_form": model.model_params_form,
                    "workspace_id": model.workspace_id,
                    "create_time": model.create_time,
                    "update_time": model.update_time
                }
                for model in models
            ]
        except Exception as e:
            print(f"❌ 获取模型列表失败: {e}")
            raise e

    async def get_model_meta(self, model_id: str) -> Optional[Dict[str, Any]]:
        """获取模型元数据（供前端 meta 接口使用）"""
        model = await self.get_model_by_id(model_id)
        if not model:
            return None
        return model.get("meta") if isinstance(model.get("meta"), dict) else {}

    async def pause_download(self, model_id: str) -> bool:
        """暂停模型下载（当前 Ollama/One-API 无下载任务，仅更新状态或返回成功）"""
        try:
            model = await self.get_model_by_id(model_id)
            if not model:
                return False
            model_uuid = uuid.UUID(model_id)
            await self.db.execute(
                update(Model)
                .where(Model.id == model_uuid)
                .values(status="SUCCESS", update_time=datetime.utcnow())
            )
            await self.db.commit()
            return True
        except Exception as e:
            print(f"❌ pause_download 失败: {e}")
            await self.db.rollback()
            return False
