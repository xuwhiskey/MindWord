"""
工具服务层
"""
import uuid
import asyncio
import subprocess
import tempfile
import os
import ast
import sys
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_
from sqlalchemy.orm import selectinload

from apps.tools.models.tool import (
    Tool, ToolCreate, ToolUpdate, ToolFolder, ToolFolderCreate
)
from apps.common.result.response import success_response


class ToolService:
    """工具服务类"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_tool(self, tool_data: ToolCreate, user_id: str) -> Dict[str, Any]:
        """创建工具"""
        try:
            # 验证必要字段
            if not tool_data.workspace_id or tool_data.workspace_id.strip() == "":
                raise ValueError("工作空间ID不能为空")
            
            if not tool_data.name or tool_data.name.strip() == "":
                raise ValueError("工具名称不能为空")
            
            # 创建工具记录
            tool = Tool(
                user_id=uuid.UUID(user_id),
                name=tool_data.name,
                desc=tool_data.desc or "",
                code=tool_data.code or "",
                input_field_list=tool_data.input_field_list or [],
                init_field_list=tool_data.init_field_list or [],
                icon=tool_data.icon or "🔧",
                is_active=tool_data.is_active,
                scope=tool_data.scope,
                tool_type=tool_data.tool_type,
                template_id=tool_data.template_id,
                folder_id=None,  # 不再使用文件夹
                workspace_id=tool_data.workspace_id,
                init_params=tool_data.init_params,
                label=tool_data.label or ""
            )
            
            self.db.add(tool)
            await self.db.commit()
            await self.db.refresh(tool)
            
            return {
                "id": str(tool.id),
                "user_id": str(tool.user_id),
                "name": tool.name,
                "desc": tool.desc,
                "code": tool.code,
                "input_field_list": tool.input_field_list,
                "init_field_list": tool.init_field_list,
                "icon": tool.icon,
                "is_active": tool.is_active,
                "scope": tool.scope,
                "tool_type": tool.tool_type,
                "template_id": tool.template_id,
                "folder_id": None,
                "workspace_id": tool.workspace_id,
                "init_params": tool.init_params,
                "label": tool.label,
                "create_time": tool.create_time,
                "update_time": tool.update_time
            }
        except Exception as e:
            await self.db.rollback()
            raise e
    
    async def get_tools(
        self, 
        workspace_id: str, 
        folder_id: Optional[str] = None,
        current_page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """获取工具列表（支持分页）"""
        # 构建查询条件 - 只按工作空间过滤
        conditions = [Tool.workspace_id == workspace_id]
        
        # 计算偏移量
        offset = (current_page - 1) * page_size
        
        # 查询总数
        count_query = select(Tool).where(and_(*conditions))
        count_result = await self.db.execute(count_query)
        total = len(count_result.scalars().all())
        
        # 查询分页数据
        query = select(Tool).where(and_(*conditions)).order_by(Tool.create_time.desc()).offset(offset).limit(page_size)
        result = await self.db.execute(query)
        tools = result.scalars().all()
        
        # 转换为字典列表
        tool_list = []
        for tool in tools:
            tool_list.append({
                "id": str(tool.id),
                "user_id": str(tool.user_id),
                "name": tool.name,
                "desc": tool.desc,
                "code": tool.code,
                "input_field_list": tool.input_field_list,
                "init_field_list": tool.init_field_list,
                "icon": tool.icon,
                "is_active": tool.is_active,
                "scope": tool.scope,
                "tool_type": tool.tool_type,
                "template_id": tool.template_id,
                "folder_id": None,  # 不再使用文件夹
                "workspace_id": tool.workspace_id,
                "init_params": tool.init_params,
                "label": tool.label,
                "create_time": tool.create_time,
                "update_time": tool.update_time
            })
        
        return {
            "records": tool_list,
            "total": total,
            "current_page": current_page,
            "page_size": page_size
        }

    async def get_shared_tools(self, workspace_id: str) -> Dict[str, Any]:
        """获取共享空间工具列表（scope=SHARED 或发布到共享空间的工具）"""
        from apps.tools.models.tool import ToolScope
        conditions = [
            Tool.workspace_id == workspace_id,
            Tool.scope == ToolScope.SHARED,
            Tool.is_active == True
        ]
        query = select(Tool).where(and_(*conditions)).order_by(Tool.create_time.desc())
        result = await self.db.execute(query)
        tools = result.scalars().all()
        tool_list = [
            {
                "id": str(tool.id),
                "user_id": str(tool.user_id),
                "name": tool.name,
                "desc": tool.desc,
                "code": tool.code,
                "input_field_list": tool.input_field_list,
                "init_field_list": tool.init_field_list,
                "icon": tool.icon,
                "is_active": tool.is_active,
                "scope": tool.scope,
                "tool_type": tool.tool_type,
                "template_id": tool.template_id,
                "folder_id": None,
                "workspace_id": tool.workspace_id,
                "init_params": tool.init_params,
                "label": tool.label,
                "create_time": tool.create_time,
                "update_time": tool.update_time
            }
            for tool in tools
        ]
        return {"tools": tool_list, "records": tool_list, "total": len(tool_list)}
    
    async def get_tool_by_id(self, tool_id: str, workspace_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取工具"""
        try:
            query = select(Tool).where(
                and_(
                    Tool.id == uuid.UUID(tool_id),
                    Tool.workspace_id == workspace_id
                )
            )
            
            result = await self.db.execute(query)
            tool = result.scalar_one_or_none()
            
            if not tool:
                return None
            
            return {
                "id": str(tool.id),
                "user_id": str(tool.user_id),
                "name": tool.name,
                "desc": tool.desc,
                "code": tool.code,
                "input_field_list": tool.input_field_list,
                "init_field_list": tool.init_field_list,
                "icon": tool.icon,
                "is_active": tool.is_active,
                "scope": tool.scope,
                "tool_type": tool.tool_type,
                "template_id": tool.template_id,
                "folder_id": None,  # 不再使用文件夹
                "workspace_id": tool.workspace_id,
                "init_params": tool.init_params,
                "label": tool.label,
                "create_time": tool.create_time,
                "update_time": tool.update_time
            }
        except ValueError as e:
            # UUID 格式错误
            raise ValueError(f"无效的工具ID格式: {tool_id}")
        except Exception as e:
            # 其他错误
            raise Exception(f"获取工具详情失败: {str(e)}")
    
    async def update_tool(self, tool_id: str, tool_data: ToolUpdate, workspace_id: str) -> Optional[Dict[str, Any]]:
        """更新工具"""
        print(f"🔍 服务层更新工具: tool_id = {tool_id}, workspace_id = {workspace_id}")
        print(f"🔍 更新数据: {tool_data}")
        
        try:
            # 查找工具
            query = select(Tool).where(
                and_(
                    Tool.id == uuid.UUID(tool_id),
                    Tool.workspace_id == workspace_id
                )
            )
            result = await self.db.execute(query)
            tool = result.scalar_one_or_none()
            
            if not tool:
                print(f"❌ 工具不存在: {tool_id}")
                return None
            
            print(f"✅ 找到工具: {tool.name}")
            
            # 更新字段
            update_data = {}
            if tool_data.name is not None:
                update_data["name"] = tool_data.name
            if tool_data.desc is not None:
                update_data["desc"] = tool_data.desc
            if tool_data.code is not None:
                update_data["code"] = tool_data.code
            if tool_data.icon is not None:
                update_data["icon"] = tool_data.icon
            if tool_data.label is not None:
                update_data["label"] = tool_data.label
            if tool_data.is_active is not None:
                update_data["is_active"] = tool_data.is_active
            if tool_data.scope is not None:
                update_data["scope"] = tool_data.scope
            if tool_data.tool_type is not None:
                update_data["tool_type"] = tool_data.tool_type
            if tool_data.input_field_list is not None:
                update_data["input_field_list"] = tool_data.input_field_list
            if tool_data.init_field_list is not None:
                update_data["init_field_list"] = tool_data.init_field_list
            if tool_data.init_params is not None:
                update_data["init_params"] = tool_data.init_params
            
            print(f"🔍 要更新的字段: {update_data}")
            
            # 执行更新
            if update_data:
                update_data["update_time"] = datetime.utcnow()
                await self.db.execute(
                    update(Tool).where(Tool.id == uuid.UUID(tool_id)).values(**update_data)
                )
                await self.db.commit()
                print(f"✅ 数据库更新完成")
                
                # 重新查询更新后的数据
                await self.db.refresh(tool)
                print(f"✅ 数据刷新完成")
            
            return {
                "id": str(tool.id),
                "user_id": str(tool.user_id),
                "name": tool.name,
                "desc": tool.desc,
                "code": tool.code,
                "input_field_list": tool.input_field_list,
                "init_field_list": tool.init_field_list,
                "icon": tool.icon,
                "is_active": tool.is_active,
                "scope": tool.scope,
                "tool_type": tool.tool_type,
                "template_id": tool.template_id,
                "folder_id": None,  # 不再使用文件夹
                "workspace_id": tool.workspace_id,
                "init_params": tool.init_params,
                "label": tool.label,
                "create_time": tool.create_time,
                "update_time": tool.update_time
            }
        except Exception as e:
            print(f"❌ 更新工具异常: {e}")
            await self.db.rollback()
            raise e
    
    async def delete_tool(self, tool_id: str, workspace_id: str) -> bool:
        """删除工具"""
        # 先查询工具是否存在
        tool = await self.get_tool_by_id(tool_id, workspace_id)
        if not tool:
            return False
        
        # 执行删除
        await self.db.execute(
            delete(Tool).where(Tool.id == uuid.UUID(tool_id))
        )
        await self.db.commit()
        
        return True 

    async def execute_tool_with_params(
        self, tool_id: str, workspace_id: str, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        在工作流中执行工具：加载工具定义，将 params 注入为变量后执行 code，返回结果。
        params 来自 input_field_list 解析后的 {name: value} 字典。
        工具代码可通过设置变量 result 或 print() 输出结果。
        """
        tool_def = await self.get_tool_by_id(tool_id, workspace_id)
        if not tool_def or not tool_def.get("code"):
            return {"success": False, "error": "工具不存在或无执行代码", "output": ""}
        code = tool_def["code"]
        # 将 params 安全地注入为变量，然后执行工具代码
        safe_params = {k: v for k, v in params.items() if isinstance(k, str) and k.isidentifier()}
        inject_lines = "\n".join([f"{k} = {repr(v)}" for k, v in safe_params.items()])
        full_script = f"""# Auto-generated tool execution
{inject_lines}
{code}
if 'result' in dir():
    print(str(result))
"""
        return await self.debug_code(full_script.strip())
    
    async def debug_code(self, code: str) -> Dict[str, Any]:
        """调试Python代码"""
        try:
            # 创建临时文件来执行代码，指定UTF-8编码
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as temp_file:
                temp_file.write(code)
                temp_file_path = temp_file.name
            
            try:
                # 使用subprocess.run执行代码（同步方式，但在异步函数中运行）
                import subprocess
                
                # 设置环境变量确保UTF-8输出
                env = os.environ.copy()
                env['PYTHONIOENCODING'] = 'utf-8'
                
                # 使用线程池执行同步的subprocess.run
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None,
                    lambda: subprocess.run(
                        [sys.executable, temp_file_path],
                        capture_output=True,
                        text=True,
                        timeout=10,
                        env=env
                    )
                )
                
                # 清理临时文件
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                
                if result.returncode == 0:
                    # 执行成功
                    output = result.stdout.strip()
                    return {
                        "success": True,
                        "message": "代码执行成功",
                        "output": output,
                        "error": None
                    }
                else:
                    # 执行失败
                    error = result.stderr.strip()
                    return {
                        "success": False,
                        "message": "代码执行失败",
                        "output": "",
                        "error": error
                    }
                    
            except subprocess.TimeoutExpired:
                # 超时处理
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                return {
                    "success": False,
                    "message": "代码执行超时（超过10秒）",
                    "output": "",
                    "error": "执行时间过长，可能存在无限循环"
                }
            except Exception as e:
                # 清理临时文件
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                return {
                    "success": False,
                    "message": f"代码执行异常: {str(e)}",
                    "output": "",
                    "error": str(e)
                }
                
        except Exception as e:
            return {
                "success": False,
                "message": f"调试过程出错: {str(e)}",
                "output": "",
                "error": str(e)
            }
    
    async def check_syntax(self, code: str) -> Dict[str, Any]:
        """检查Python代码语法"""
        try:
            # 使用ast模块检查语法
            ast.parse(code)
            
            # 基本语法检查通过，进行更详细的检查
            issues = []
            
            # 检查是否有危险的操作
            dangerous_keywords = [
                'import os', 'import sys', 'import subprocess', 
                'eval(', 'exec(', '__import__', 'open(', 'file(',
                'input(', 'raw_input(', 'compile(', 'globals(', 'locals(',
                'os.system', 'os.popen', 'subprocess.call', 'subprocess.run',
                'subprocess.Popen', '__import__', 'eval', 'exec'
            ]
            
            for keyword in dangerous_keywords:
                if keyword in code:
                    issues.append(f"检测到潜在危险操作: {keyword}")
            
            # 检查是否有无限循环风险
            if code.count('while True') > 0 or code.count('for') > 10:
                issues.append("检测到可能的无限循环风险")
            
            # 检查是否有文件操作
            if 'open(' in code or 'file(' in code:
                issues.append("检测到文件操作，可能存在安全风险")
            
            # 检查是否有网络操作
            if 'import urllib' in code or 'import requests' in code or 'import socket' in code:
                issues.append("检测到网络操作，可能存在安全风险")
            
            if issues:
                return {
                    "success": False,
                    "message": "语法检查通过，但发现潜在问题",
                    "issues": issues
                }
            else:
                return {
                    "success": True,
                    "message": "语法检查通过，代码格式正确",
                    "issues": []
                }
                
        except SyntaxError as e:
            return {
                "success": False,
                "message": f"语法错误: {str(e)}",
                "issues": [f"第{e.lineno}行: {e.msg}"]
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"语法检查失败: {str(e)}",
                "issues": [str(e)]
            } 
    
    async def check_python_environment(self) -> Dict[str, Any]:
        """检查Python执行环境"""
        try:
            # 创建临时文件来测试Python环境
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as temp_file:
                test_code = """
import sys
import os
print(f"Python版本: {sys.version}")
print(f"Python路径: {sys.executable}")
print(f"当前工作目录: {os.getcwd()}")
print(f"环境变量PATH: {os.environ.get('PATH', 'Not set')}")
"""
                temp_file.write(test_code)
                temp_file_path = temp_file.name
            
            try:
                # 使用subprocess.run执行代码
                import subprocess
                
                # 设置环境变量确保UTF-8输出
                env = os.environ.copy()
                env['PYTHONIOENCODING'] = 'utf-8'
                
                # 使用线程池执行同步的subprocess.run
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None,
                    lambda: subprocess.run(
                        [sys.executable, temp_file_path],
                        capture_output=True,
                        text=True,
                        timeout=5,
                        env=env
                    )
                )
                
                # 清理临时文件
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                
                if result.returncode == 0:
                    output = result.stdout.strip()
                    return {
                        "success": True,
                        "message": "Python环境检查成功",
                        "output": output,
                        "error": None
                    }
                else:
                    error = result.stderr.strip()
                    return {
                        "success": False,
                        "message": "Python环境检查失败",
                        "output": "",
                        "error": error
                    }
                    
            except subprocess.TimeoutExpired:
                # 清理临时文件
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                return {
                    "success": False,
                    "message": "Python环境检查超时",
                    "output": "",
                    "error": "检查时间过长"
                }
            except Exception as e:
                # 清理临时文件
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                return {
                    "success": False,
                    "message": f"Python环境检查异常: {str(e)}",
                    "output": "",
                    "error": str(e)
                }
                
        except Exception as e:
                            return {
                    "success": False,
                    "message": f"环境检查过程出错: {str(e)}",
                    "output": "",
                    "error": str(e)
                }
    
    async def create_folder(self, folder_data: ToolFolderCreate, user_id: str) -> Dict[str, Any]:
        """创建工具文件夹"""
        try:
            folder = ToolFolder(
                id=str(uuid.uuid4()),
                name=folder_data.name,
                desc=folder_data.desc,
                user_id=uuid.UUID(user_id),
                workspace_id=folder_data.workspace_id,
                parent_id=uuid.UUID(folder_data.parent_id) if folder_data.parent_id else None,
                create_time=datetime.utcnow(),
                update_time=datetime.utcnow()
            )
            
            self.db.add(folder)
            await self.db.commit()
            await self.db.refresh(folder)
            
            return {
                "id": str(folder.id),
                "name": folder.name,
                "desc": folder.desc,
                "workspace_id": folder.workspace_id,
                "parent_id": str(folder.parent_id) if folder.parent_id else None,
                "create_time": folder.create_time,
                "update_time": folder.update_time
            }
        except Exception as e:
            print(f"创建工具文件夹失败: {e}")
            await self.db.rollback()
            # 如果数据库中没有数据，返回默认文件夹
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
        """获取工具文件夹列表"""
        try:
            result = await self.db.execute(
                select(ToolFolder)
                .where(ToolFolder.workspace_id == workspace_id)
                .order_by(ToolFolder.create_time.desc())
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
            print(f"获取工具文件夹列表失败: {e}")
            # 如果数据库中没有数据，返回默认文件夹
            return [
                {
                    "id": "default",
                    "name": "默认文件夹",
                    "desc": "默认工具文件夹",
                    "workspace_id": workspace_id,
                    "parent_id": None,
                    "create_time": datetime.utcnow(),
                    "update_time": datetime.utcnow(),
                    "username": "admin",
                    "nick_name": "管理员",
                    "resource_type": "folder"
                }
            ] 