# 工作空间管理模块

## 概述

工作空间管理模块提供了完整的工作空间和成员管理功能，支持多租户架构，允许用户创建、管理和参与不同的工作空间。

## 主要功能

### 工作空间管理
- 创建工作空间
- 获取工作空间列表
- 获取工作空间详情
- 更新工作空间信息
- 删除工作空间（软删除）

### 成员管理
- 获取工作空间用户列表
- 分页获取工作空间用户
- 添加工作空间成员
- 移除工作空间成员
- 更新成员角色

### 权限控制
- 基于角色的权限管理
- 工作空间成员关系验证
- 用户工作空间访问控制

## 数据模型

### Workspace（工作空间）
- `id`: 工作空间唯一标识
- `name`: 工作空间名称
- `description`: 工作空间描述
- `owner_id`: 所有者用户ID
- `status`: 工作空间状态（active/inactive/deleted）
- `meta`: 工作空间元数据
- `create_time`: 创建时间
- `update_time`: 更新时间

### WorkspaceMember（工作空间成员）
- `id`: 成员关系ID
- `workspace_id`: 工作空间ID
- `user_id`: 用户ID
- `role`: 成员角色（OWNER/ADMIN/WORKSPACE_MANAGE/USER）
- `join_time`: 加入时间
- `is_active`: 是否活跃
- `meta`: 成员元数据
- `create_time`: 创建时间
- `update_time`: 更新时间

## API接口

### 工作空间管理

#### 创建工作空间
```
POST /admin/api/workspace
```

#### 获取工作空间列表
```
GET /admin/api/workspace
```

#### 获取用户工作空间列表
```
GET /admin/api/workspace/by_user
```

#### 获取工作空间详情
```
GET /admin/api/workspace/{workspace_id}
```

#### 更新工作空间
```
PUT /admin/api/workspace/{workspace_id}
```

#### 删除工作空间
```
DELETE /admin/api/workspace/{workspace_id}
```

### 成员管理

#### 获取工作空间用户列表
```
GET /admin/api/workspace/{workspace_id}/user_list
```

#### 分页获取工作空间用户
```
GET /admin/api/workspace/{workspace_id}/user_list/{current_page}/{page_size}
```

#### 添加工作空间成员
```
POST /admin/api/workspace/{workspace_id}/add_member
```

#### 移除工作空间成员
```
POST /admin/api/workspace/{workspace_id}/remove_member/{user_id}
```

#### 更新成员角色
```
PUT /admin/api/workspace/{workspace_id}/member/{user_id}/role
```

### 兼容性API

#### 兼容性用户列表API
```
GET /admin/api/workspace/{workspace_id}/user_list
```

## 角色定义

### WorkspaceMemberRole
- `OWNER`: 所有者，拥有工作空间的完全控制权
- `ADMIN`: 管理员，可以管理工作空间和成员
- `WORKSPACE_MANAGE`: 工作空间管理员，可以管理工作空间资源
- `USER`: 普通用户，可以访问工作空间资源

## 安装和初始化

### 1. 运行数据库迁移
```bash
python init_workspace.py
```

### 2. 启动应用
```bash
python main.py
```

### 3. 测试API
```bash
python test_workspace_api.py
```

## 使用示例

### 创建新工作空间
```python
import requests

# 创建工作空间
workspace_data = {
    "name": "我的工作空间",
    "description": "这是一个测试工作空间",
    "owner_id": "user-uuid"
}

response = requests.post(
    "http://localhost:8000/admin/api/workspace",
    json=workspace_data
)
```

### 获取工作空间用户列表
```python
# 获取工作空间用户列表
response = requests.get(
    "http://localhost:8000/admin/api/workspace/default/user_list"
)

users = response.json()["data"]
for user in users:
    print(f"用户: {user['username']}, 角色: {user['workspace_role']}")
```

### 添加工作空间成员
```python
# 添加成员
member_data = {
    "user_ids": ["user-uuid-1", "user-uuid-2"],
    "role": "USER"
}

response = requests.post(
    "http://localhost:8000/admin/api/workspace/default/add_member",
    json=member_data
)
```

## 注意事项

1. **默认工作空间**: 系统会自动创建一个ID为"default"的默认工作空间
2. **成员关系**: 同一用户在同一工作空间中只能有一个成员关系
3. **软删除**: 删除工作空间时采用软删除策略，不会物理删除数据
4. **权限验证**: 所有API都需要用户认证，部分操作需要相应的权限
5. **数据一致性**: 工作空间删除时，相关的成员关系也会被标记为非活跃

## 错误处理

模块提供了完善的错误处理机制：
- 数据库操作异常处理
- 用户权限验证
- 数据完整性检查
- 友好的错误消息返回

## 扩展功能

可以根据需要扩展以下功能：
- 工作空间资源配额管理
- 工作空间模板功能
- 工作空间数据导入导出
- 工作空间审计日志
- 工作空间通知系统 