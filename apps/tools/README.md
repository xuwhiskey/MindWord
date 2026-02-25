# 工具管理系统

## 概述

工具管理系统是一个完全基于数据库的动态工具管理平台，支持用户创建、编辑、删除和管理自己的专属工具。每个工具都与特定用户绑定，确保数据隔离和安全性。

## 主要特性

- **用户专属工具**: 每个工具都与创建者用户ID绑定
- **动态管理**: 完全基于数据库，支持实时创建和修改
- **文件夹组织**: 支持工具分类管理
- **权限控制**: 基于用户身份的工具访问控制
- **代码编辑**: 支持Python代码编辑和语法检查

## 系统架构

### 数据模型

#### Tool (工具表)
- `id`: 工具唯一标识
- `user_id`: 创建者用户ID (必填)
- `name`: 工具名称
- `desc`: 工具描述
- `code`: Python代码
- `icon`: 工具图标
- `label`: 工具标签
- `scope`: 工具范围 (WORKSPACE/SHARED/INTERNAL)
- `tool_type`: 工具类型 (CUSTOM/INTERNAL)
- `folder_id`: 所属文件夹ID (可为空，表示默认文件夹)
- `workspace_id`: 工作空间ID
- `is_active`: 是否启用
- `create_time`: 创建时间
- `update_time`: 更新时间

#### ToolFolder (工具文件夹表)
- `id`: 文件夹唯一标识
- `user_id`: 创建者用户ID (必填)
- `name`: 文件夹名称
- `desc`: 文件夹描述
- `workspace_id`: 工作空间ID
- `parent_id`: 父文件夹ID
- `create_time`: 创建时间
- `update_time`: 更新时间

### API接口

#### 工具管理
- `POST /workspace/{workspace_id}/tool` - 创建工具
- `GET /workspace/{workspace_id}/tool` - 获取工具列表
- `GET /workspace/{workspace_id}/tool/{current_page}/{page_size}` - 分页获取工具列表
- `GET /workspace/{workspace_id}/tool/{tool_id}` - 获取工具详情
- `PUT /workspace/{workspace_id}/tool/{tool_id}` - 更新工具
- `DELETE /workspace/{workspace_id}/tool/{tool_id}` - 删除工具

#### 文件夹管理
- `POST /workspace/{workspace_id}/tool/folder` - 创建文件夹
- `GET /workspace/{workspace_id}/tool/folder` - 获取文件夹列表

#### 工具功能
- `POST /workspace/{workspace_id}/tool/debug` - 调试工具
- `POST /workspace/{workspace_id}/tool/import` - 导入工具
- `POST /workspace/{workspace_id}/tool/pylint` - 代码语法检查

## 部署说明

### 1. 数据库迁移

运行数据库迁移以更新表结构：

```bash
# 运行迁移
alembic upgrade head
```

**重要**: 确保按顺序运行迁移：
1. `update_tool_user_id_001` - 添加用户ID字段
2. `fix_folder_id_constraint_002` - 修复文件夹ID约束

### 2. 初始化默认文件夹

为现有用户创建默认工具文件夹：

```bash
cd apps/tools
python init_default_folders.py
```

### 3. 启动服务

确保工具管理模块已正确注册到主应用中。

## 使用说明

### 前端使用

1. **访问工具管理页面**: 导航到 `/tool` 路径
2. **创建工具**: 点击"创建工具"按钮，填写工具信息
3. **编辑工具**: 在工具列表中点击"编辑"按钮
4. **删除工具**: 在工具列表中点击"删除"按钮
5. **文件夹管理**: 使用文件夹选择器组织工具

### 后端开发

#### 创建工具示例

```python
from apps.tools.services.tool_service import ToolService

# 创建工具服务实例
tool_service = ToolService(db)

# 创建工具
tool_data = ToolCreate(
    name="我的工具",
    desc="这是一个自定义工具",
    code="def my_function():\n    return 'Hello World'",
    icon="🔧",
    label="工具",
    folder_id="default",  # 使用默认文件夹
    workspace_id="workspace_001"
)

tool = await tool_service.create_tool(tool_data, user_id)
```

#### 查询用户工具

```python
# 获取用户在工作空间中的工具
tools = await tool_service.get_tools(
    workspace_id="workspace_001",
    folder_id="folder_001"  # 或 "default" 表示默认文件夹
)
```

## 安全特性

- **用户隔离**: 每个工具都与特定用户绑定
- **工作空间隔离**: 工具在工作空间级别隔离
- **权限验证**: 所有操作都需要用户认证
- **数据验证**: 输入数据经过严格验证

## 注意事项

1. **用户ID必填**: 创建工具时必须提供有效的用户ID
2. **工作空间绑定**: 工具必须属于特定工作空间
3. **文件夹依赖**: 删除文件夹前需确保其中没有工具
4. **代码安全**: 用户上传的Python代码需要安全审查
5. **默认文件夹**: 当folder_id为"default"时，实际存储为NULL

## 故障排除

### 常见问题

1. **工具创建失败**: 检查用户ID和工作空间ID是否有效
2. **权限错误**: 确认用户已正确认证
3. **数据库连接**: 检查数据库连接配置
4. **文件夹ID错误**: 确保folder_id格式正确或使用"default"

### 错误日志

工具管理系统的日志会记录在应用日志中，包括：
- API调用记录
- 数据库操作日志
- 错误和异常信息
- 详细的错误堆栈

### 常见错误及解决方案

#### 1. "工作空间ID不能为空" 错误
- 检查前端是否正确传递workspace_id
- 确认用户工作空间ID获取正常

#### 2. "无效的文件夹ID格式" 错误
- 使用"default"表示默认文件夹
- 确保自定义文件夹ID是有效的UUID格式

#### 3. 数据库约束错误

##### folder_id NOT NULL 约束错误
这是最常见的问题，错误信息类似：
```
null value in column "folder_id" of relation "tool" violates not-null constraint
```

**原因**: 数据库中的 `folder_id` 字段仍然有 NOT NULL 约束，但我们的代码试图插入 NULL 值（表示默认文件夹）。

**解决方案**:

**方法1: 运行数据库迁移（推荐）**
```bash
# 检查迁移状态
alembic current
alembic history

# 运行迁移
alembic upgrade head
```

**方法2: 手动修复数据库**
如果迁移无法运行，可以使用提供的修复脚本：

1. 修改 `fix_database.py` 中的数据库连接信息
2. 取消注释执行行
3. 运行脚本：
```bash
cd apps/tools
python fix_database.py
```

**方法3: 直接执行SQL**
在PostgreSQL中执行 `fix_database_manually.sql` 中的SQL语句。

**验证修复**:
```sql
-- 检查folder_id字段是否可空
SELECT column_name, is_nullable 
FROM information_schema.columns 
WHERE table_name = 'tool' AND column_name = 'folder_id';

-- 应该显示: folder_id | YES
```

#### 4. 其他数据库错误
- 检查外键约束是否正确设置
- 确认相关表（user, tool_folder）是否存在
- 验证数据类型匹配

### 调试步骤

1. **检查数据库结构**:
   ```sql
   \d tool
   \d tool_folder
   ```

2. **检查约束**:
   ```sql
   SELECT * FROM information_schema.table_constraints 
   WHERE table_name = 'tool';
   ```

3. **检查字段属性**:
   ```sql
   SELECT column_name, data_type, is_nullable, column_default
   FROM information_schema.columns 
   WHERE table_name = 'tool';
   ```

4. **测试插入**:
   ```sql
   -- 测试插入NULL值到folder_id字段
   INSERT INTO tool (id, user_id, name, desc, code, input_field_list, init_field_list, 
                    icon, is_active, scope, tool_type, folder_id, workspace_id, 
                    init_params, label, create_time, update_time)
   VALUES (gen_random_uuid(), 'user-uuid', 'test', 'test', 'print("test")', 
          '[]', '[]', '🔧', true, 'WORKSPACE', 'CUSTOM', NULL, 'test', 
          NULL, 'test', NOW(), NOW());
   ```

### 预防措施

1. **始终运行迁移**: 在部署前确保所有数据库迁移都已执行
2. **测试数据库操作**: 在开发环境中测试所有数据库操作
3. **监控日志**: 密切关注错误日志，及时发现问题
4. **备份数据**: 在进行数据库结构修改前备份重要数据

## 更新日志

### v2.0.1
- 修复folder_id字段约束问题
- 改进错误处理和日志记录
- 添加数据验证和清理

### v2.0.0
- 移除静态工具缓存
- 完全基于数据库的工具管理
- 用户ID绑定机制
- 动态工具创建和编辑
- 文件夹组织功能 