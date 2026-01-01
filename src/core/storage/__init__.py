"""
存储模块 - 数据库和向量存储
使用 SQLAlchemy 2.0 异步 ORM 作为数据库访问层
"""
from .vector_store import VectorDataBase
from .document_repository import DocumentRepository

# 导入 SQLAlchemyDatabase
from .orm.database import SQLAlchemyDatabase

Database = SQLAlchemyDatabase

__all__ = [
    'Database',  # SQLAlchemyDatabase
    'SQLAlchemyDatabase',  # SQLAlchemy 异步 ORM 数据库类
    'VectorDataBase',  # 向量数据库
    'DocumentRepository',  # 文档仓库
]
