"""
数据库初始化脚本
使用 Django migrations 初始化数据库
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 加载环境变量
from dotenv import load_dotenv
env_path = project_root / ".env"
if env_path.exists():
    load_dotenv(env_path)

# 显示配置信息（不显示密码）
dbname = os.getenv("PG_DB", "paper_pilot")
user = os.getenv("PG_USER", "postgres")
host = os.getenv("PG_HOST", "localhost")
port = os.getenv("PG_PORT", "5432")
print(f"连接配置: host={host}, port={port}, dbname={dbname}, user={user}")

# 使用 Django migrations 初始化数据库
print("\n正在使用 Django migrations 初始化数据库...")
print("提示: 如果表已存在，migrations 会跳过创建")

# 导入并运行 django_init 脚本
from scripts.django_init import *

if __name__ == "__main__":
    print("\n数据库初始化完成！")

