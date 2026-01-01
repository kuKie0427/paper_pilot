"""
论文处理服务模块
统一管理论文的解析、存储、检索流程
"""

from pathlib import Path
from typing import List, Optional, Dict, Any
from collections import defaultdict
from langchain_core.documents import Document

from ..parsing.parser import PDFParser
from ..parsing.chunker import PaperChunker, create_simple_chunker
from ..retrieval.hybrid_retriever import HybridRetriever
from ..storage import Database 
from ..storage.vector_store import VectorDataBase
from ..models import Paper, Figure, Table, PaperSearchHit
from configs.settings import PostgresConfig
from src.utils import logger


class PaperService:
    """论文处理服务"""
    
    def __init__(
        self,
        db: Optional[Database] = None,
        vector_db: Optional[VectorDataBase] = None,
        retriever: Optional[HybridRetriever] = None,
        parser: Optional[PDFParser] = None,
        chunker: Optional[PaperChunker] = None,
    ):
        """
        初始化论文服务
        
        Args:
            db: 数据库实例（SQLAlchemyDatabase），None 时自动创建
            vector_db: 向量数据库实例，None 时自动创建
            retriever: 混合检索器实例，None 时自动创建
            parser: PDF 解析器，None 时自动创建
            chunker: 文本分块器，None 时自动创建
        """
        self.db = db or Database()
        self.vector_db = vector_db or VectorDataBase()
        self.parser = parser or PDFParser(output_dir="data")
        self.chunker = chunker or create_simple_chunker(chunk_size=512, chunk_overlap=50)
        self.retriever = retriever or HybridRetriever(vector_db=self.vector_db)
    
    async def process_paper(
        self,
        pdf_path: str,
        store_metadata: bool = True,
        store_vectors: bool = True,
        skip_existing: bool = True,
    ) -> Paper:
        """
        处理单篇论文：解析、存储元数据、向量化
        
        Args:
            pdf_path: PDF 文件路径
            store_metadata: 是否存储元数据到 PostgreSQL
            store_vectors: 是否存储向量到向量数据库
            skip_existing: 是否跳过已存在的论文
        
        Returns:
            处理后的论文对象
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        # 1. 解析 PDF
        paper = self.parser.parse(str(pdf_path))
        
        # 2. 存储元数据
        if store_metadata:
            try:
                await self.db.insert_paper_complete(paper)
            except Exception as e:
                logger.error(f"存储元数据失败: {e}")
        
        # 3. 向量化存储
        if store_vectors:
            try:
                # 分块
                chunks = self.chunker.chunk_paper(paper)
                
                # 转换为 Document 对象
                documents = []
                for chunk in chunks:
                    doc = Document(
                        page_content=chunk["content"],
                        metadata=chunk["metadata"],
                    )
                    documents.append(doc)
                
                # 存储到向量数据库
                if documents:
                    self.vector_db.add_documents(
                        documents=documents,
                        skip_existing=skip_existing,
                    )
            except Exception as e:
                logger.error(f"向量化存储失败: {e}")
        
        return paper
    
    async def process_papers(
        self,
        pdf_paths: List[str],
        store_metadata: bool = True,
        store_vectors: bool = True,
        skip_existing: bool = True,
    ) -> List[Paper]:
        """
        批量处理论文
        
        Args:
            pdf_paths: PDF 文件路径列表
            store_metadata: 是否存储元数据
            store_vectors: 是否存储向量
            skip_existing: 是否跳过已存在的论文
        
        Returns:
            处理后的论文对象列表
        """
        papers = []
        for pdf_path in pdf_paths:
            try:
                paper = await self.process_paper(
                    pdf_path=pdf_path,
                    store_metadata=store_metadata,
                    store_vectors=store_vectors,
                    skip_existing=skip_existing,
                )
                papers.append(paper)
            except Exception as e:
                logger.error(f"处理论文失败 {pdf_path}: {e}")
        
        return papers
    
    async def get_paper(self, paper_id: str) -> Optional[Paper]:
        """
        获取论文信息
        
        Args:
            paper_id: 论文ID
        
        Returns:
            论文对象，未找到时返回 None
        """
        paper_data = await self.db.get_paper(paper_id)
        if not paper_data:
            return None
        
        # 转换 figures 字典列表为 Figure 对象
        figures = []
        for fig_data in paper_data.get("figures", []):
            figures.append(Figure(
                figure_id=fig_data.get("figure_id", ""),
                paper_id=fig_data.get("paper_id", ""),
                title=fig_data.get("title", ""),
                page=fig_data.get("page", 0),
                file_path=fig_data.get("file_path", ""),
                bbox=fig_data.get("bbox"),
                description=fig_data.get("description"),
            ))
        
        # 转换 tables 字典列表为 Table 对象
        tables = []
        for tbl_data in paper_data.get("tables", []):
            tables.append(Table(
                table_id=tbl_data.get("table_id", ""),
                paper_id=tbl_data.get("paper_id", ""),
                title=tbl_data.get("title", ""),
                page=tbl_data.get("page", 0),
                content_markdown=tbl_data.get("content_markdown", ""),
                content_json=tbl_data.get("content_json"),
                bbox=tbl_data.get("bbox"),
            ))
        
        # 将字典数据转换为 Paper 对象
        paper = Paper(
            paper_id=paper_data.get("paper_id", ""),
            title=paper_data.get("title", ""),
            authors=paper_data.get("authors", []),
            abstract=paper_data.get("abstract", ""),
            source=paper_data.get("source"),
            doi=paper_data.get("doi"),
            full_text=paper_data.get("full_text", ""),
            page_count=paper_data.get("page_count", 0),
            language=paper_data.get("language", "en"),
            file_path=paper_data.get("file_path"),
            figures=figures,
            tables=tables,
        )
        
        return paper
    
    async def list_papers(self, limit: int = 100, offset: int = 0) -> List[Paper]:
        """
        获取论文列表
        
        Args:
            limit: 返回数量限制
            offset: 偏移量
        
        Returns:
            论文对象列表
        """
        papers_data = await self.db.list_papers(limit=limit, offset=offset)
        
        # 将字典列表转换为 Paper 对象列表
        papers = []
        for paper_data in papers_data:
            # 转换 figures 字典列表为 Figure 对象
            figures = []
            for fig_data in paper_data.get("figures", []):
                figures.append(Figure(
                    figure_id=fig_data.get("figure_id", ""),
                    paper_id=fig_data.get("paper_id", ""),
                    title=fig_data.get("title", ""),
                    page=fig_data.get("page", 0),
                    file_path=fig_data.get("file_path", ""),
                    bbox=fig_data.get("bbox"),
                    description=fig_data.get("description"),
                ))
            
            # 转换 tables 字典列表为 Table 对象
            tables = []
            for tbl_data in paper_data.get("tables", []):
                tables.append(Table(
                    table_id=tbl_data.get("table_id", ""),
                    paper_id=tbl_data.get("paper_id", ""),
                    title=tbl_data.get("title", ""),
                    page=tbl_data.get("page", 0),
                    content_markdown=tbl_data.get("content_markdown", ""),
                    content_json=tbl_data.get("content_json"),
                    bbox=tbl_data.get("bbox"),
                ))
            
            paper = Paper(
                paper_id=paper_data.get("paper_id", ""),
                title=paper_data.get("title", ""),
                authors=paper_data.get("authors", []),
                abstract=paper_data.get("abstract", ""),
                source=paper_data.get("source"),
                doi=paper_data.get("doi"),
                full_text=paper_data.get("full_text", ""),
                page_count=paper_data.get("page_count", 0),
                language=paper_data.get("language", "en"),
                file_path=paper_data.get("file_path"),
                figures=figures,
                tables=tables,
            )
            papers.append(paper)
        
        return papers
    
    async def delete_paper(self, paper_id: str) -> bool:
        """
        删除论文
        
        Args:
            paper_id: 论文ID
        
        Returns:
            是否删除成功
        """
        return await self.db.delete_paper(paper_id)
    
    async def search_papers(self, query: str, k: int = 10, mode: str = "vector_only") -> List[Paper]:
        """
        搜索论文
        
        Args:
            query: 搜索查询
            k: 返回数量
            mode: 检索模式
        
        Returns:
            搜索到的论文对象列表
        """
        # 使用混合检索器搜索
        docs = self.retriever.retrieve(query=query, k=k, mode=mode)
        
        # 转换为论文对象，去重保留唯一的论文
        papers = []
        seen_paper_ids = set()
        
        for doc in docs:
            paper_id = doc.metadata.get("paper_id")
            if paper_id and paper_id not in seen_paper_ids:
                seen_paper_ids.add(paper_id)
                
                # 构建 Paper 对象
                paper = Paper(
                    paper_id=paper_id,
                    title=doc.metadata.get("title", "未知"),
                    authors=doc.metadata.get("authors", []),
                    abstract=doc.metadata.get("abstract", ""),
                    source=doc.metadata.get("source"),
                    doi=doc.metadata.get("doi"),
                    language=doc.metadata.get("language", "en"),
                    page_count=doc.metadata.get("page_count", 0),
                    # 搜索结果中可能没有这些信息
                    full_text="",
                    file_path=doc.metadata.get("file_path"),
                )
                papers.append(paper)
        
        return papers
    
    async def search_papers_with_scores(
        self, 
        query: str, 
        k: int = 10, 
        retrieval_mode: str = "vector_only",
        candidate_k: Optional[int] = None,
        per_paper_chunk_cap: int = 5,
        rrf_constant: int = 60
    ) -> List[PaperSearchHit]:
        """
        搜索论文（论文级聚合，带相关性分数）
        
        先召回更多候选文档块，按论文分组并用 RRF 聚合分数，
        返回论文级的搜索结果（避免一篇论文对应多条结果）。
        
        Args:
            query: 搜索查询
            k: 最终返回论文数量
            retrieval_mode: 检索模式（hybrid/keyword_only/vector_only）
            candidate_k: 初期召回的候选块数（None 时自动设为 max(k*10, 50)）
            per_paper_chunk_cap: 每篇论文最多使用的块数量参与聚合（防止长论文占优）
            rrf_constant: RRF 常数（默认 60）
        
        Returns:
            论文级搜索结果列表，按论文相关性分数降序排列
        """
        # 自动设置候选块数
        if candidate_k is None:
            candidate_k = max(k * 10, 50)
        
        # 召回更多候选块
        docs = self.retriever.retrieve(
            query=query, 
            k=candidate_k, 
            mode=retrieval_mode
        )
        
        if not docs:
            return []
        
        # 按论文 ID 分组候选块
        paper_chunks = defaultdict(list) 
        for rank, doc in enumerate(docs, start=1):
            paper_id = doc.metadata.get("paper_id")
            if paper_id:
                paper_chunks[paper_id].append((rank, doc))
        
        # 对每篇论文做 RRF 分数聚合
        paper_scores = {}  # paper_id -> score
        paper_best_doc = {}  # paper_id -> (best_rank, best_doc)
        
        for paper_id, chunks_with_rank in paper_chunks.items():
            # 只取该论文的 Top-N 块参与聚合
            top_chunks = chunks_with_rank[:per_paper_chunk_cap]
            
            # RRF 分数累加：score += 1/(C + rank)
            score = sum(1.0 / (rrf_constant + rank) for rank, _ in top_chunks)
            paper_scores[paper_id] = score
            
            # 记录最佳块（rank 最小）用于生成预览
            best_rank, best_doc = min(top_chunks, key=lambda x: x[0])
            paper_best_doc[paper_id] = best_doc
        
        # 按分数降序排列，取前 k 篇论文
        sorted_papers = sorted(
            paper_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:k]
        
        # 构建结果
        results = []
        for paper_id, score in sorted_papers:
            best_doc = paper_best_doc[paper_id]
            
            # 构建论文对象
            paper = Paper(
                paper_id=paper_id,
                title=best_doc.metadata.get("title", "未知"),
                authors=best_doc.metadata.get("authors", []),
                abstract=best_doc.metadata.get("abstract", ""),
                source=best_doc.metadata.get("source"),
                doi=best_doc.metadata.get("doi"),
                language=best_doc.metadata.get("language", "en"),
                page_count=best_doc.metadata.get("page_count", 0),
                full_text="",
                file_path=best_doc.metadata.get("file_path"),
            )
            
            # 生成内容预览（取最佳块的前 200 字）
            content_preview = best_doc.page_content[:200] if best_doc.page_content else ""
            
            # 归一化分数到 0-1 范围
            normalized_score = min(float(score), 1.0)
            
            results.append(PaperSearchHit(
                paper=paper,
                relevance_score=normalized_score,
                content_preview=content_preview
            ))
        
        return results

