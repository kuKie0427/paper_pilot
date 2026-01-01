"""
向量数据库模块
负责创建和配置向量存储实例
"""

from typing import Optional, List
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings
from langchain_postgres import PGVector
from configs.settings import PostgresConfig, EmbeddingConfig
from src.utils import logger
from .document_repository import DocumentRepository


class VectorDataBase:
    """向量数据库封装类 - 专注于向量操作"""
    
    def __init__(self, config: Optional[PostgresConfig] = None):
        """
        初始化向量数据库
        
        Args:
            config: PostgreSQL 配置
        """
        self.config = config or PostgresConfig()
        self.embedding_model = self._get_embedding_model()
        self.vector_store = self._create_vector_store()
        
        # 组合文档仓库（负责 CRUD 操作）
        self.doc_repository = DocumentRepository(config=self.config)

    def get_connection(self):
        """获取数据库连接（委托给文档仓库）"""
        return self.doc_repository.get_connection()
    
    def _get_embedding_model(self, config: Optional[EmbeddingConfig] = None) -> OllamaEmbeddings:
        """
        创建嵌入模型实例
        
        Args:
            config: 嵌入模型配置
            
        Returns:
            嵌入模型实例
        """
        config = config or EmbeddingConfig()
        return OllamaEmbeddings(
            model=config.model,
            base_url=config.base_url
        )

    def _create_vector_store(
        self,
        embedding_model: Optional[OllamaEmbeddings] = None,
        collection_name: str = "knowledge_vectors",
    ) -> PGVector:
        """
        创建并返回 PostgreSQL (pgvector) 向量存储实例
        
        Args:
            embedding_model: 嵌入模型实例
            collection_name: 向量集合名称 (对应 PG 中的表)
            
        Returns:
            PGVector: 向量存储实例
        """
        if embedding_model is None:
            embedding_model = self.embedding_model
        
        # 创建向量存储实例
        vector_store = PGVector(
            embeddings=embedding_model,
            collection_name=collection_name,
            connection=self.config.sqlalchemy_url,
            use_jsonb=True,
        )
        
        return vector_store
    
    def add_documents(self, documents: List[Document], skip_existing: bool = True) -> bool:
        """
        将文档添加到向量数据库
        
        Args:
            documents: 文档列表
            skip_existing: 是否跳过已存在的文档（基于 metadata 判断）
            
        Returns:
            bool: 是否成功添加
        """
        if not documents:
            logger.info("没有文档需要添加")
            return False
        
        # 如果需要检查重复
        if skip_existing and documents:
            # 从第一个文档获取元数据用于检查
            first_doc = documents[0]
            metadata = first_doc.metadata
            
            # 委托给文档仓库检查
            if self.doc_repository.check_document_exists(metadata, self.vector_store):
                paper_id = metadata.get('paper_id', 'unknown')
                chunk_index = metadata.get('chunk_index', 'unknown')
                logger.info(f"文档已存在: paper_id={paper_id}, chunk_index={chunk_index}")
                return False
        
        # 执行插入
        logger.info(f"正在添加 {len(documents)} 个文档...")
        self.vector_store.add_documents(documents)
        logger.info(f"成功添加 {len(documents)} 个文档块！")
        return True
    
    def get_document_by_text(self, text: str, filter_meta: Optional[dict] = None) -> Optional[Document]:
        """
        根据文档内容和可选的元数据过滤条件获取 Document 对象
        （委托给文档仓库）
        
        Args:
            text: 文档内容文本
            filter_meta: 可选的元数据过滤条件
            
        Returns:
            Document 对象，如果未找到则返回 None
        """
        return self.doc_repository.get_document_by_text(text, filter_meta)

    def search(self, query: str, k: int = 5):
        """
        语义搜索
        
        Args:
            query: 查询文本
            k: 返回文档数量
            
        Returns:
            检索到的文档列表
        """
        return self.vector_store.similarity_search(query, k=k)