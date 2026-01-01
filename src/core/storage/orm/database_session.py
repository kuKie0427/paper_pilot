"""
SQLAlchemy 异步数据库会话管理
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
    AsyncEngine
)
from configs.settings import PostgresConfig
from src.utils import logger


class DatabaseSession:
    """数据库会话管理类"""
    
    def __init__(self, config: PostgresConfig | None = None):
        """
        初始化数据库会话管理器
        
        Args:
            config: PostgreSQL 配置，None 时使用默认配置
        """
        self.config = config or PostgresConfig()
        self.engine: AsyncEngine | None = None
        self.async_session_maker: async_sessionmaker[AsyncSession] | None = None
        self._initialized = False
    
    def initialize(self) -> None:
        """初始化数据库引擎和会话工厂"""
        if self._initialized:
            return
        
        try:
            # 使用 asyncpg 作为异步驱动
            # 将 postgresql+psycopg:// 替换为 postgresql+asyncpg://
            sqlalchemy_url = self.config.sqlalchemy_url.replace(
                "postgresql+psycopg://",
                "postgresql+asyncpg://"
            )
            
            self.engine = create_async_engine(
                sqlalchemy_url,
                echo=False,  # 设置为 True 可以查看 SQL 日志
                pool_pre_ping=True,  # 连接池预检查
                pool_size=10,
                max_overflow=20,
            )
            
            self.async_session_maker = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False,
            )
            
            self._initialized = True
            logger.info("SQLAlchemy 异步引擎初始化成功")
            
        except Exception as e:
            logger.error(f"初始化 SQLAlchemy 引擎失败: {e}")
            raise
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        获取异步数据库会话（上下文管理器）
        
        Yields:
            AsyncSession: 异步数据库会话
        """
        if not self._initialized:
            self.initialize()
        
        if self.async_session_maker is None:
            raise RuntimeError("数据库会话工厂未初始化")
        
        async with self.async_session_maker() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
    
    async def close(self) -> None:
        """关闭数据库引擎"""
        if self.engine:
            await self.engine.dispose()
            self._initialized = False
            logger.info("SQLAlchemy 引擎已关闭")


# 全局数据库会话管理器实例
_db_session: DatabaseSession | None = None


def get_db_session(config: PostgresConfig | None = None) -> DatabaseSession:
    """
    获取全局数据库会话管理器实例（单例模式）
    
    Args:
        config: PostgreSQL 配置，仅在首次调用时生效
        
    Returns:
        DatabaseSession: 数据库会话管理器实例
    """
    global _db_session
    if _db_session is None:
        _db_session = DatabaseSession(config)
        _db_session.initialize()
    return _db_session

