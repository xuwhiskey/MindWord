"""
数据库结构验证器
用于检查和自动修复数据库表结构问题
支持同步和异步两种连接方式
"""
import logging
from typing import List, Dict, Any, Optional, Union
from sqlalchemy import text, inspect, create_engine
from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

class DatabaseSchemaValidator:
    """数据库结构验证器"""
    
    def __init__(self, engine: Union[AsyncEngine, Engine]):
        self.engine = engine
        self.is_async = isinstance(engine, AsyncEngine)
    
    async def validate_and_fix_schema(self) -> bool:
        """验证并修复数据库结构"""
        try:
            logger.info("🔍 开始验证数据库结构...")
            
            if self.is_async:
                return await self._validate_and_fix_async()
            else:
                return self._validate_and_fix_sync()
                
        except Exception as e:
            logger.error(f"❌ 数据库结构验证失败: {e}")
            return False
    
    async def _validate_and_fix_async(self) -> bool:
        """异步验证并修复数据库结构"""
        # 检查并修复工具表
        tool_fixed = await self._fix_tool_table_async()
        
        # 检查并修复工具文件夹表
        folder_fixed = await self._fix_tool_folder_table_async()
        
        # 检查并修复其他表...
        other_fixed = await self._fix_other_tables_async()
        
        if tool_fixed or folder_fixed or other_fixed:
            logger.info("✅ 数据库结构修复完成")
            return True
        else:
            logger.info("✅ 数据库结构验证通过，无需修复")
            return True
    
    def _validate_and_fix_sync(self) -> bool:
        """同步验证并修复数据库结构"""
        try:
            # 检查并修复工具表
            tool_fixed = self._fix_tool_table_sync()
            
            # 检查并修复工具文件夹表
            folder_fixed = self._fix_tool_folder_table_sync()
            
            # 检查并修复其他表...
            other_fixed = self._fix_other_tables_sync()
            
            if tool_fixed or folder_fixed or other_fixed:
                logger.info("✅ 数据库结构修复完成")
                return True
            else:
                logger.info("✅ 数据库结构验证通过，无需修复")
                return True
                
        except Exception as e:
            logger.error(f"❌ 同步验证失败: {e}")
            return False
    
    async def _fix_tool_table_async(self) -> bool:
        """异步修复工具表结构"""
        try:
            async with self.engine.begin() as conn:
                return await self._fix_tool_table_common(conn)
        except Exception as e:
            logger.error(f"❌ 异步修复工具表失败: {e}")
            return False
    
    def _fix_tool_table_sync(self) -> bool:
        """同步修复工具表结构"""
        try:
            with self.engine.begin() as conn:
                return self._fix_tool_table_common_sync(conn)
        except Exception as e:
            logger.error(f"❌ 同步修复工具表失败: {e}")
            return False
    
    async def _fix_tool_table_common(self, conn) -> bool:
        """通用工具表修复逻辑（异步）"""
        # 检查folder_id字段约束
        result = await conn.execute(text("""
            SELECT 
                tc.constraint_name,
                c.is_nullable
            FROM 
                information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu 
                    ON tc.constraint_name = kcu.constraint_name
                JOIN information_schema.columns c
                    ON c.table_name = kcu.table_name 
                    AND c.column_name = kcu.column_name
            WHERE 
                tc.table_name = 'tool' 
                AND kcu.column_name = 'folder_id'
                AND tc.constraint_type = 'FOREIGN KEY'
        """))
        
        constraints = result.fetchall()
        
        if constraints:
            constraint_name = constraints[0][0]
            is_nullable = constraints[0][1]
            
            # 如果folder_id不可空，需要修复
            if is_nullable == 'NO':
                logger.info("🔧 检测到工具表folder_id字段约束问题，开始修复...")
                
                # 删除现有外键约束
                await conn.execute(text(f"ALTER TABLE tool DROP CONSTRAINT IF EXISTS {constraint_name}"))
                logger.info("✅ 删除现有外键约束")
                
                # 修改字段为可空
                await conn.execute(text("ALTER TABLE tool ALTER COLUMN folder_id DROP NOT NULL"))
                logger.info("✅ 修改folder_id字段为可空")
                
                # 重新添加外键约束（允许空值）
                await conn.execute(text("""
                    ALTER TABLE tool ADD CONSTRAINT tool_folder_id_fkey 
                    FOREIGN KEY (folder_id) REFERENCES tool_folder(id) 
                    ON DELETE SET NULL
                """))
                logger.info("✅ 重新添加外键约束")
                
                # 清理无效的folder_id引用
                result = await conn.execute(text("""
                    UPDATE tool 
                    SET folder_id = NULL 
                    WHERE folder_id IS NOT NULL 
                    AND folder_id NOT IN (SELECT id FROM tool_folder)
                """))
                logger.info(f"✅ 清理无效引用，影响行数: {result.rowcount}")
                
                return True
        
        return False
    
    def _fix_tool_table_common_sync(self, conn) -> bool:
        """通用工具表修复逻辑（同步）"""
        # 检查folder_id字段约束
        result = conn.execute(text("""
            SELECT 
                tc.constraint_name,
                c.is_nullable
            FROM 
                information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu 
                    ON tc.constraint_name = kcu.constraint_name
                JOIN information_schema.columns c
                    ON c.table_name = kcu.table_name 
                    AND c.column_name = kcu.column_name
            WHERE 
                tc.table_name = 'tool' 
                AND kcu.column_name = 'folder_id'
                AND tc.constraint_type = 'FOREIGN KEY'
        """))
        
        constraints = result.fetchall()
        
        if constraints:
            constraint_name = constraints[0][0]
            is_nullable = constraints[0][1]
            
            # 如果folder_id不可空，需要修复
            if is_nullable == 'NO':
                logger.info("🔧 检测到工具表folder_id字段约束问题，开始修复...")
                
                # 删除现有外键约束
                conn.execute(text(f"ALTER TABLE tool DROP CONSTRAINT IF EXISTS {constraint_name}"))
                logger.info("✅ 删除现有外键约束")
                
                # 修改字段为可空
                conn.execute(text("ALTER TABLE tool ALTER COLUMN folder_id DROP NOT NULL"))
                logger.info("✅ 修改folder_id字段为可空")
                
                # 重新添加外键约束（允许空值）
                conn.execute(text("""
                    ALTER TABLE tool ADD CONSTRAINT tool_folder_id_fkey 
                    FOREIGN KEY (folder_id) REFERENCES tool_folder(id) 
                    ON DELETE SET NULL
                """))
                logger.info("✅ 重新添加外键约束")
                
                # 清理无效的folder_id引用
                result = conn.execute(text("""
                    UPDATE tool 
                    SET folder_id = NULL 
                    WHERE folder_id IS NOT NULL 
                    AND folder_id NOT IN (SELECT id FROM tool_folder)
                """))
                logger.info(f"✅ 清理无效引用，影响行数: {result.rowcount}")
                
                return True
        
        return False
    
    async def _fix_tool_folder_table_async(self) -> bool:
        """异步修复工具文件夹表结构"""
        try:
            async with self.engine.begin() as conn:
                return await self._fix_tool_folder_table_common(conn)
        except Exception as e:
            logger.error(f"❌ 异步修复工具文件夹表失败: {e}")
            return False
    
    def _fix_tool_folder_table_sync(self) -> bool:
        """同步修复工具文件夹表结构"""
        try:
            with self.engine.begin() as conn:
                return self._fix_tool_folder_table_common_sync(conn)
        except Exception as e:
            logger.error(f"❌ 同步修复工具文件夹表失败: {e}")
            return False
    
    async def _fix_tool_folder_table_common(self, conn) -> bool:
        """通用工具文件夹表修复逻辑（异步）"""
        # 检查user_id字段约束
        result = await conn.execute(text("""
            SELECT 
                kcu.is_nullable
            FROM 
                information_schema.columns kcu
            WHERE 
                kcu.table_name = 'tool_folder' 
                AND kcu.column_name = 'user_id'
        """))
        
        columns = result.fetchall()
        
        if columns and columns[0][0] == 'YES':
            logger.info("🔧 检测到工具文件夹表user_id字段可为空，需要修复...")
            
            # 修改字段为不可空
            await conn.execute(text("ALTER TABLE tool_folder ALTER COLUMN user_id SET NOT NULL"))
            logger.info("✅ 修改user_id字段为不可空")
            
            return True
        
        return False
    
    def _fix_tool_folder_table_common_sync(self, conn) -> bool:
        """通用工具文件夹表修复逻辑（同步）"""
        # 检查user_id字段约束
        result = conn.execute(text("""
            SELECT 
                kcu.is_nullable
            FROM 
                information_schema.columns kcu
            WHERE 
                kcu.table_name = 'tool_folder' 
                AND kcu.column_name = 'user_id'
        """))
        
        columns = result.fetchall()
        
        if columns and columns[0][0] == 'YES':
            logger.info("🔧 检测到工具文件夹表user_id字段可为空，需要修复...")
            
            # 修改字段为不可空
            conn.execute(text("ALTER TABLE tool_folder ALTER COLUMN user_id SET NOT NULL"))
            logger.info("✅ 修改user_id字段为不可空")
            
            return True
        
        return False
    
    async def _fix_other_tables_async(self) -> bool:
        """异步修复其他表结构"""
        # 这里可以添加其他表的修复逻辑
        return False
    
    def _fix_other_tables_sync(self) -> bool:
        """同步修复其他表结构"""
        # 这里可以添加其他表的修复逻辑
        return False
    
    async def validate_table_exists(self, table_name: str) -> bool:
        """验证表是否存在（异步）"""
        if not self.is_async:
            return self._validate_table_exists_sync(table_name)
            
        try:
            async with self.engine.begin() as conn:
                result = await conn.execute(text("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = :table_name
                    )
                """), {"table_name": table_name})
                
                return result.scalar()
                
        except Exception as e:
            logger.error(f"❌ 验证表 {table_name} 存在性失败: {e}")
            return False
    
    def _validate_table_exists_sync(self, table_name: str) -> bool:
        """验证表是否存在（同步）"""
        try:
            with self.engine.begin() as conn:
                result = conn.execute(text("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = :table_name
                    )
                """), {"table_name": table_name})
                
                return result.scalar()
                
        except Exception as e:
            logger.error(f"❌ 验证表 {table_name} 存在性失败: {e}")
            return False
    
    async def get_table_info(self, table_name: str) -> Optional[Dict[str, Any]]:
        """获取表信息（异步）"""
        if not self.is_async:
            return self._get_table_info_sync(table_name)
            
        try:
            async with self.engine.begin() as conn:
                return await self._get_table_info_common(conn, table_name)
        except Exception as e:
            logger.error(f"❌ 获取表 {table_name} 信息失败: {e}")
            return None
    
    def _get_table_info_sync(self, table_name: str) -> Optional[Dict[str, Any]]:
        """获取表信息（同步）"""
        try:
            with self.engine.begin() as conn:
                return self._get_table_info_common_sync(conn, table_name)
        except Exception as e:
            logger.error(f"❌ 获取表 {table_name} 信息失败: {e}")
            return None
    
    async def _get_table_info_common(self, conn, table_name: str) -> Optional[Dict[str, Any]]:
        """通用获取表信息逻辑（异步）"""
        # 获取表结构
        result = await conn.execute(text("""
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default,
                character_maximum_length
            FROM 
                information_schema.columns
            WHERE 
                table_name = :table_name
            ORDER BY 
                ordinal_position
        """), {"table_name": table_name})
        
        columns = result.fetchall()
        
        # 获取约束信息
        result = await conn.execute(text("""
            SELECT 
                tc.constraint_name,
                tc.constraint_type,
                kcu.column_name
            FROM 
                information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu 
                    ON tc.constraint_name = kcu.constraint_name
            WHERE 
                tc.table_name = :table_name
        """), {"table_name": table_name})
        
        constraints = result.fetchall()
        
        return {
            "table_name": table_name,
            "columns": [
                {
                    "name": col[0],
                    "type": col[1],
                    "nullable": col[2],
                    "default": col[3],
                    "max_length": col[4]
                }
                for col in columns
            ],
            "constraints": [
                {
                    "name": con[0],
                    "type": con[1],
                    "column": con[2]
                }
                for con in constraints
            ]
        }
    
    def _get_table_info_common_sync(self, conn, table_name: str) -> Optional[Dict[str, Any]]:
        """通用获取表信息逻辑（同步）"""
        # 获取表结构
        result = conn.execute(text("""
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default,
                character_maximum_length
            FROM 
                information_schema.columns
            WHERE 
                table_name = :table_name
            ORDER BY 
                ordinal_position
        """), {"table_name": table_name})
        
        columns = result.fetchall()
        
        # 获取约束信息
        result = conn.execute(text("""
            SELECT 
                tc.constraint_name,
                tc.constraint_type,
                kcu.column_name
            FROM 
                information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu 
                    ON tc.constraint_name = kcu.constraint_name
            WHERE 
                tc.table_name = :table_name
        """), {"table_name": table_name})
        
        constraints = result.fetchall()
        
        return {
            "table_name": table_name,
            "columns": [
                {
                    "name": col[0],
                    "type": col[1],
                    "nullable": col[2],
                    "default": col[3],
                    "max_length": col[4]
                }
                for col in columns
            ],
            "constraints": [
                {
                    "name": con[0],
                    "type": con[1],
                    "column": con[2]
                }
                for con in constraints
            ]
        } 