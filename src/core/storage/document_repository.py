"""
文档仓库模块
负责文档的 CRUD 操作和原始 SQL 查询
"""

import psycopg
from psycopg.rows import dict_row
from typing import Optional, List, Dict, Any
from langchain_core.documents import Document
from configs.settings import PostgresConfig
from src.utils import logger


class DocumentRepository:
    """文档仓库类 - 负责文档的数据库操作"""
    
    def __init__(self, config: Optional[PostgresConfig] = None):
        """
        初始化文档仓库
        
        Args:
            config: PostgreSQL 配置
        """
        self.config = config or PostgresConfig()
        self.conn_str = self.config.connection_string
    
    def get_connection(self):
        """获取数据库连接"""
        return psycopg.connect(self.conn_str, row_factory=dict_row)  # type: ignore
    
    def get_document_by_text(
        self, 
        text: str, 
        filter_meta: Optional[Dict[str, Any]] = None
    ) -> Optional[Document]:
        """
        根据文档内容和可选的元数据过滤条件获取 Document 对象
        
        Args:
            text: 文档内容文本
            filter_meta: 可选的元数据过滤条件
            
        Returns:
            Document 对象，如果未找到则返回 None
        """
        try:
            conn = self.get_connection()
            cur = conn.cursor()
            
            # 构建查询 SQL
            if filter_meta:
                # 带元数据过滤的查询
                filter_conditions = []
                params = [text]
                
                for key, value in filter_meta.items():
                    filter_conditions.append(f"cmetadata->>'{key}' = %s")
                    params.append(str(value))  
                
                where_clause = " AND ".join(filter_conditions)
                sql = f"""
                    SELECT document, cmetadata, id 
                    FROM langchain_pg_embedding 
                    WHERE document = %s AND {where_clause}
                    LIMIT 1
                """
            else:
                # 不带过滤条件的查询
                sql = """
                    SELECT document, cmetadata, id 
                    FROM langchain_pg_embedding 
                    WHERE document = %s
                    LIMIT 1
                """
                params = [text]
            
            cur.execute(sql, params)
            result = cur.fetchone()
            
            if result:
                # 正确处理字典和元组类型的返回结果
                if isinstance(result, dict):
                    page_content = result.get('document', '')
                    metadata = result.get('cmetadata', {})
                else:
                    # 元组类型：(document, cmetadata, id)
                    page_content = result[0] if len(result) > 0 else ''
                    metadata = result[1] if len(result) > 1 else {}
                
                return Document(
                    page_content=page_content,
                    metadata=metadata
                )
            
            return None
            
        except Exception as e:
            logger.error(f"获取文档时出错: {e}")
            return None
        finally:
            # 确保资源被正确释放
            try:
                if 'cur' in locals() and cur:
                    cur.close()
            except:
                pass
            
            try:
                if 'conn' in locals() and conn:
                    conn.close()
            except:
                pass
    
    def check_document_exists(
        self, 
        metadata: Dict[str, Any],
        vector_store = None
    ) -> bool:
        """
        检查特定文档是否已存在
        
        Args:
            metadata: 包含 paper_id 和 chunk_index 的元数据
            vector_store: 向量存储实例（用于查询）
            
        Returns:
            bool: 文档是否存在
        """
        try:
            # 验证 metadata 必需字段
            if not metadata or "paper_id" not in metadata:
                return False
            
            # 如果没有提供 vector_store，无法检查
            if vector_store is None:
                return False
            
            # 使用 metadata 过滤查询
            filter_dict = {
                "paper_id": metadata.get("paper_id"),
            }
            
            # 如果提供了 chunk_index，也加入过滤条件
            if "chunk_index" in metadata:
                filter_dict["chunk_index"] = metadata.get("chunk_index")
            
            # 执行过滤查询（只需要1条结果即可判断）
            results = vector_store.similarity_search(
                query="test",  # 查询内容不重要，主要是过滤条件
                k=1,
                filter=filter_dict
            )
            
            return len(results) > 0
            
        except Exception as e:
            # 如果查询失败（如表不存在），认为文档不存在
            logger.error(f"检查文档存在性时出错: {e}")
            return False
    
    def get_document_count(self) -> int:
        """
        获取文档总数
        
        Returns:
            文档数量
        """
        try:
            conn = self.get_connection()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM langchain_pg_embedding")
            result = cur.fetchone()
            return result[0] if result else 0
        except Exception as e:
            logger.error(f"获取文档数量失败: {e}")
            return 0
        finally:
            try:
                if 'cur' in locals() and cur:
                    cur.close()
            except:
                pass
            
            try:
                if 'conn' in locals() and conn:
                    conn.close()
            except:
                pass
    
    def get_all_documents(self) -> List[str]:
        """
        获取所有文档内容（用于 BM25 索引构建）
        
        Returns:
            文档内容列表
        """
        try:
            conn = self.get_connection()
            cur = conn.cursor()
            cur.execute("SELECT document FROM langchain_pg_embedding")
            docs = cur.fetchall()
            return [doc[0] if isinstance(doc, tuple) else doc.get('document', '') for doc in docs]
        except Exception as e:
            logger.error(f"获取所有文档失败: {e}")
            return []
        finally:
            try:
                if 'cur' in locals() and cur:
                    cur.close()
            except:
                pass
            
            try:
                if 'conn' in locals() and conn:
                    conn.close()
            except:
                pass
