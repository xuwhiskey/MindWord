"""
创建 RBAC（角色、权限、用户-角色、角色-权限）及资源分享表
"""
import asyncio
from sqlalchemy import text
from apps.common.database.database import get_async_db


async def create_rbac_and_resource_share_tables():
    """创建 RBAC 与 resource_share 表"""
    async for db in get_async_db():
        try:
            # ----- role -----
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS role (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name VARCHAR(64) NOT NULL,
                    code VARCHAR(64) NOT NULL UNIQUE,
                    description VARCHAR(256) DEFAULT '',
                    is_system BOOLEAN DEFAULT FALSE,
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_role_code ON role(code);"))

            # ----- permission -----
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS permission (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name VARCHAR(64) NOT NULL,
                    code VARCHAR(128) NOT NULL UNIQUE,
                    resource_type VARCHAR(32) NOT NULL,
                    action VARCHAR(32) NOT NULL,
                    description VARCHAR(256) DEFAULT '',
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_permission_code ON permission(code);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_permission_resource_type ON permission(resource_type);"))

            # ----- role_permission -----
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS role_permission (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    role_id UUID NOT NULL REFERENCES role(id) ON DELETE CASCADE,
                    permission_id UUID NOT NULL REFERENCES permission(id) ON DELETE CASCADE,
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(role_id, permission_id)
                );
            """))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_role_permission_role_id ON role_permission(role_id);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_role_permission_permission_id ON role_permission(permission_id);"))

            # ----- user_role -----
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS user_role (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    user_id UUID NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
                    role_id UUID NOT NULL REFERENCES role(id) ON DELETE CASCADE,
                    scope VARCHAR(32) DEFAULT 'global',
                    scope_id VARCHAR(64),
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, role_id, scope, scope_id)
                );
            """))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_user_role_user_id ON user_role(user_id);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_user_role_role_id ON user_role(role_id);"))

            # ----- resource_share -----
            await db.execute(text("""
                CREATE TABLE IF NOT EXISTS resource_share (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    workspace_id VARCHAR(64) NOT NULL REFERENCES workspace(id) ON DELETE CASCADE,
                    resource_type VARCHAR(32) NOT NULL,
                    resource_id VARCHAR(64) NOT NULL,
                    shared_by_user_id UUID NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(workspace_id, resource_type, resource_id)
                );
            """))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_resource_share_workspace_id ON resource_share(workspace_id);"))
            await db.execute(text("CREATE INDEX IF NOT EXISTS idx_resource_share_resource ON resource_share(resource_type, resource_id);"))

            # ----- 插入默认权限 -----
            await db.execute(text("""
                INSERT INTO permission (id, name, code, resource_type, action, description)
                VALUES
                    (gen_random_uuid(), '用户-查看', 'user:read', 'user', 'read', '查看用户'),
                    (gen_random_uuid(), '用户-创建', 'user:create', 'user', 'create', '创建用户'),
                    (gen_random_uuid(), '用户-更新', 'user:update', 'user', 'update', '更新用户'),
                    (gen_random_uuid(), '用户-删除', 'user:delete', 'user', 'delete', '删除用户'),
                    (gen_random_uuid(), '角色-查看', 'role:read', 'role', 'read', '查看角色'),
                    (gen_random_uuid(), '角色-创建', 'role:create', 'role', 'create', '创建角色'),
                    (gen_random_uuid(), '角色-更新', 'role:update', 'role', 'update', '更新角色'),
                    (gen_random_uuid(), '角色-删除', 'role:delete', 'role', 'delete', '删除角色'),
                    (gen_random_uuid(), '工作空间-查看', 'workspace:read', 'workspace', 'read', '查看工作空间'),
                    (gen_random_uuid(), '工作空间-创建', 'workspace:create', 'workspace', 'create', '创建工作空间'),
                    (gen_random_uuid(), '工作空间-更新', 'workspace:update', 'workspace', 'update', '更新工作空间'),
                    (gen_random_uuid(), '工作空间-删除', 'workspace:delete', 'workspace', 'delete', '删除工作空间'),
                    (gen_random_uuid(), '工作空间-成员', 'workspace:member', 'workspace', 'member', '管理成员'),
                    (gen_random_uuid(), '应用-分享', 'application:share', 'application', 'share', '分享应用'),
                    (gen_random_uuid(), '工具-分享', 'tool:share', 'tool', 'share', '分享工具'),
                    (gen_random_uuid(), '知识库-分享', 'knowledge:share', 'knowledge', 'share', '分享知识库'),
                    (gen_random_uuid(), '模型-分享', 'model:share', 'model', 'share', '分享模型'),
                    (gen_random_uuid(), '操作日志-查看', 'operate_log:read', 'operate_log', 'read', '查看操作日志')
                ON CONFLICT (code) DO NOTHING;
            """))

            # ----- 插入默认角色（若不存在）并绑定权限 -----
            await db.execute(text("""
                INSERT INTO role (id, name, code, description, is_system)
                VALUES
                    (gen_random_uuid(), '系统管理员', 'ADMIN', '系统管理员，拥有全部权限', TRUE),
                    (gen_random_uuid(), '工作空间管理员', 'WORKSPACE_MANAGE', '可管理组/全局工作空间及成员', TRUE),
                    (gen_random_uuid(), '普通用户', 'USER', '普通用户，可使用个人/组/全局空间资源', TRUE)
                ON CONFLICT (code) DO NOTHING;
            """))
            # 注意：上面 ON CONFLICT 要求 code 有 UNIQUE，已满足。若表已有数据则跳过。
            # 为 ADMIN 角色绑定所有权限（在应用层或后续脚本中执行更稳妥，此处仅建表）

            await db.commit()
            print("✅ RBAC 与 resource_share 表创建成功")
        except Exception as e:
            print(f"❌ 创建 RBAC/resource_share 表失败: {e}")
            await db.rollback()
            raise
        finally:
            await db.close()
        break


if __name__ == "__main__":
    asyncio.run(create_rbac_and_resource_share_tables())
