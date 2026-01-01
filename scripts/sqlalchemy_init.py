"""
SQLAlchemy 数据库初始化脚本
创建数据库表
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 加载环境变量
from dotenv import load_dotenv
env_path = project_root / ".env"
if env_path.exists():
    load_dotenv(env_path)

import asyncio
from sqlalchemy import text
from configs.settings import PostgresConfig
from src.core.storage.orm.sqlalchemy_models import Base
from src.core.storage.orm.database_session import get_db_session
from src.utils import logger


async def create_tables():
    """创建数据库表"""
    try:
        config = PostgresConfig()
        db_session = get_db_session(config)
        
        # 获取引擎
        engine = db_session.engine
        if engine is None:
            raise RuntimeError("数据库引擎未初始化")
        
        logger.info("正在创建数据库表...")
        
        # 创建所有表
        async with engine.begin() as conn:
            # 先检查pgvector扩展是否存在
            try:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                logger.info("pgvector 扩展已启用")
            except Exception as e:
                logger.warning(f"无法创建 pgvector 扩展（可能已存在）: {e}")
            
            # 创建所有表
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("✅ 数据库表创建成功")
        
        # 关闭连接
        await db_session.close()
        
    except Exception as e:
        logger.error(f"❌ 创建数据库表失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


async def drop_tables():
    """删除所有数据库表（谨慎使用）"""
    try:
        config = PostgresConfig()
        db_session = get_db_session(config)
        
        engine = db_session.engine
        if engine is None:
            raise RuntimeError("数据库引擎未初始化")
        
        logger.warning("⚠️  正在删除所有数据库表...")
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        
        logger.info("✅ 数据库表已删除")
        
        await db_session.close()
        
    except Exception as e:
        logger.error(f"❌ 删除数据库表失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='SQLAlchemy 数据库初始化')
    parser.add_argument(
        '--drop',
        action='store_true',
        help='删除所有表（谨慎使用）'
    )
    
    args = parser.parse_args()
    
    if args.drop:
        asyncio.run(drop_tables())
    else:
        asyncio.run(create_tables())

