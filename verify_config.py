#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置验证脚本 - 检查项目中的数据库配置是否正确
"""

import os
import sys
import psycopg2
from pathlib import Path

# 新的数据库配置
NEW_CONFIG = {
    'host': '127.0.0.1',
    'port': 5433,
    'database': 'db-default',
    'user': 'postgres',
    'password': 'postgrespwd'
}

def test_database_connection():
    """测试数据库连接"""
    print("=" * 60)
    print("测试数据库连接")
    print("=" * 60)
    
    try:
        conn = psycopg2.connect(**NEW_CONFIG)
        cursor = conn.cursor()
        
        # 测试查询
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"✅ 数据库连接成功!")
        print(f"PostgreSQL 版本: {version[0]}")
        
        cursor.execute("SELECT current_database(), current_user;")
        db_info = cursor.fetchone()
        print(f"当前数据库: {db_info[0]}")
        print(f"当前用户: {db_info[1]}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False

def check_config_files():
    """检查配置文件"""
    print("\n" + "=" * 60)
    print("检查配置文件")
    print("=" * 60)
    
    config_files = [
        "apps/common/config/settings.py",
        "apps/common/database/database.py",
        "main.py",
        "apps/models_provider/impl/init_database.py"
    ]
    
    
    new_configs = [
        "postgres:postgrespwd@127.0.0.1:5433/db-default",
        "127.0.0.1:5433",
        "postgres",
        "postgrespwd",
        "db-default"
    ]
    
    for file_path in config_files:
        if os.path.exists(file_path):
            print(f"\n检查文件: {file_path}")
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 检查是否包含旧配置
                old_found = []
                for old_config in old_configs:
                    if old_config in content:
                        old_found.append(old_config)
                
                # 检查是否包含新配置
                new_found = []
                for new_config in new_configs:
                    if new_config in content:
                        new_found.append(new_config)
                
                if old_found:
                    print(f"  ⚠️  发现旧配置: {old_found}")
                else:
                    print(f"  ✅ 未发现旧配置")
                
                if new_found:
                    print(f"  ✅ 发现新配置: {new_found}")
                else:
                    print(f"  ❌ 未发现新配置")
                    
            except Exception as e:
                print(f"  ❌ 读取文件失败: {e}")
        else:
            print(f"\n文件不存在: {file_path}")

def check_environment_variables():
    """检查环境变量"""
    print("\n" + "=" * 60)
    print("检查环境变量")
    print("=" * 60)
    
    env_vars = [
        "DATABASE_URL",
        "DB_HOST",
        "DB_PORT", 
        "DB_USER",
        "DB_PASSWORD",
        "DB_NAME"
    ]
    
    for var in env_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {value}")
        else:
            print(f"❌ {var}: 未设置")

def generate_env_file():
    """生成环境配置文件"""
    print("\n" + "=" * 60)
    print("生成环境配置文件")
    print("=" * 60)
    
    env_content = f"""# MindWord 环境配置文件
# 数据库配置
DATABASE_URL=postgresql://{NEW_CONFIG['user']}:{NEW_CONFIG['password']}@{NEW_CONFIG['host']}:{NEW_CONFIG['port']}/{NEW_CONFIG['database']}
DB_HOST={NEW_CONFIG['host']}
DB_PORT={NEW_CONFIG['port']}
DB_USER={NEW_CONFIG['user']}
DB_PASSWORD={NEW_CONFIG['password']}
DB_NAME={NEW_CONFIG['database']}

# Redis配置
REDIS_URL=redis://localhost:6379/0

# 应用配置
DEBUG=true
SECRET_KEY=your-secret-key-here
API_HOST=0.0.0.0
API_PORT=8000

# 开发环境配置
USE_MOCK_DATABASE=false

# 其他配置
LOG_LEVEL=INFO
"""
    
    try:
        with open(".env.example", "w", encoding="utf-8") as f:
            f.write(env_content)
        print("✅ 已生成 .env.example 文件")
        print("请复制 .env.example 为 .env 文件")
    except Exception as e:
        print(f"❌ 生成文件失败: {e}")

def main():
    """主函数"""
    print("MindWord 配置验证")
    print("=" * 80)
    
    # 测试数据库连接
    db_ok = test_database_connection()
    
    # 检查配置文件
    check_config_files()
    
    # 检查环境变量
    check_environment_variables()
    
    # 生成环境配置文件
    generate_env_file()
    
    # 总结
    print("\n" + "=" * 80)
    print("验证总结:")
    print("=" * 80)
    print(f"数据库连接: {'✅ 成功' if db_ok else '❌ 失败'}")
    
    if db_ok:
        print("\n🎉 配置验证完成!")
        print("数据库配置已更新，可以开始开发了!")
        print("\n下一步:")
        print("1. 复制 .env.example 为 .env 文件")
        print("2. 运行应用: python main.py")
        print("3. 访问: http://localhost:8000")
        return 0
    else:
        print("\n⚠️  配置验证失败")
        print("请检查数据库连接和配置文件")
        return 1

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n验证过程中发生错误: {e}")
        sys.exit(1) 