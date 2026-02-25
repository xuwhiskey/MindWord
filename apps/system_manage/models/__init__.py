"""
系统管理模型：RBAC、资源分享
"""
from .rbac import Role, Permission, RolePermission, UserRole
from .resource_share import ResourceShare

__all__ = [
    "Role",
    "Permission", 
    "RolePermission",
    "UserRole",
    "ResourceShare",
]
