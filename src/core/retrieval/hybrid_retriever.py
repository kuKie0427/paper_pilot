"""
混合检索器模块 - 方案B：BM25 + Embedding + Rerank + RRF

架构：
    1. 关键词检索：BM25
    2. 向量检索：Bi-Encoder 
    3. 融合：RRF (Reciprocal Rank Fusion)
    4. 重排：Cross-Encoder Rerank

"""

from typing import List, Dict, Optional, Any, Tuple, Callable
from langchain_core.documents import Document
from ..storage.vector_store import VectorDataBase
from .bm25_retriever import BM25Retriever
import re
from collections import defaultdict
from ...utils import logger


class HybridRetriever:
    """
    混合检索器：BM25 + Embedding + Rerank + RRF
    
    三阶段架构：
    1. 关键词召回 (BM25)：基于词频和文档长度的统计检索
    2. 向量召回（粗排 Bi-Encoder)：快速语义匹配，从海量文档中筛选候选
    3. 融合 (RRF)：融合 BM25 和向量两路结果
    4. 重排 (Cross-Encoder Rerank)：深度语义理解，精确排序 Top-K
    """
    
    def __init__(
        self, 
        vector_db: VectorDataBase,
        use_bm25: bool = True,
        use_rerank: bool = True,
        vector_weight: float = 0.7,
        keyword_weight: float = 0.3,
        translator: Optional[Callable[[str], str]] = None
    ):
        """
        初始化混合检索器
        
        Args:
            vector_db: 向量数据库实例
            use_bm25: 是否启用 BM25 关键词检索
            use_rerank: 是否启用 Cross-Encoder 重排
            vector_weight: 向量检索权重
            keyword_weight: 关键词检索权重
            translator: 可选的翻译器函数，用于将中文查询翻译为英文
        """
        self.vector_db = vector_db
        self.use_bm25 = use_bm25
        self.use_rerank = use_rerank
        self.vector_weight = vector_weight
        self.keyword_weight = keyword_weight
        self.translator = translator
        
        if self.use_bm25:
            self.bm25_retriever = BM25Retriever(vector_db=self.vector_db)
    
        from sentence_transformers import CrossEncoder
        self.reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
    
    def refresh_bm25(self, force: bool = False) -> bool:
        """
        刷新 BM25 索引
        
        Args:
            force: 是否强制重建索引
        
        Returns:
            是否执行了刷新
        """
        if self.use_bm25 and self.bm25_retriever:
            return self.bm25_retriever.refresh(force=force)
        return False
    
    def retrieve(
        self, 
        query: str, 
        k: int = 5,
        filter_meta: Optional[Dict[str, Any]] = None,
        mode: str = "hybrid",
        vector_weight: Optional[float] = None,
        keyword_weight: Optional[float] = None
    ) -> List[Document]:
        """
        混合检索主入口
        
        Args:
            query: 查询文本
            k: 返回文档数量
            filter_meta: 元数据过滤条件
            mode: 检索模式 (hybrid/keyword_only/vector_only)
            vector_weight: 向量检索权重(仅hybrid模式),为None时使用实例默认值
            keyword_weight: 关键词检索权重(仅hybrid模式),为None时使用实例默认值

        Returns:
            List[Document]: 检索结果
        """

        if mode == "keyword_only":
            return self._bm25_search(query, k, filter_meta)
        
        elif mode == "vector_only":
            return self._rerank(query, self._vector_search(query, k, filter_meta), k)
        
        elif mode == "hybrid":
            # 混合模式：两路召回 + RRF 融合
            vector_recall_k = k * 10 if self.use_rerank else k * 4
            bm25_recall_k = k * 5 if self.use_rerank else k * 4
            rrf_fusion_k = k * 6 if self.use_rerank else k * 1
            
            # 两路并行召回
            vector_results = self._vector_search(query, vector_recall_k, filter_meta, is_hybrid=True)
            keyword_results = self._bm25_search(query, bm25_recall_k, filter_meta)
            
            # RRF 融合(使用动态权重或默认权重)
            if vector_results and keyword_results:
                fused_results = self._rrf_fusion(
                    vector_results, 
                    keyword_results, 
                    rrf_fusion_k,
                    vector_weight=vector_weight if vector_weight is not None else self.vector_weight,
                    keyword_weight=keyword_weight if keyword_weight is not None else self.keyword_weight
                )
            elif vector_results:
                fused_results = vector_results[:rrf_fusion_k]
            elif keyword_results:
                fused_results = keyword_results[:rrf_fusion_k]
            else:
                return []
            
            if self.use_rerank:
                # Rerank
                final_results = self._rerank(query, fused_results, k)
                return final_results
            else:
                return fused_results
        
        else:
            raise ValueError(f"不支持的检索模式: {mode}")
    
    def _bm25_search(
        self, 
        query: str, 
        k: int,
        filter_meta: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """
        BM25 关键词检索
        """
        
        try:
            return self.bm25_retriever.retrieve(query, k, filter_meta)
        except Exception as e:
            logger.error(f"BM25 检索失败: {e}")
            return []
    

    def _vector_search(
        self, 
        query: str, 
        k: int,
        filter_meta: Optional[Dict[str, Any]] = None,
        is_hybrid: bool = True
    ) -> List[Document]:
        """
        向量检索
        """
        try:
            candidate_k = k * 10 if not is_hybrid else k
            
            # 调用向量数据库搜索
            results = self.vector_db.vector_store.similarity_search_with_score(
                query=query,
                k=candidate_k,
                filter=filter_meta
            )
            
            if not results:
                return []

            candidates = []

            for doc, score in results:
                doc.metadata['score'] = float(score)
                doc.metadata['source_type'] = 'vector'
                candidates.append(doc)
            
            return candidates
            
        except Exception as e:
            logger.error(f"向量检索失败: {e}")
            return []
    
    def _rrf_fusion(
        self, 
        vector_results: List[Document],
        keyword_results: List[Document],
        k: int,
        rrf_constant: int = 60,
        vector_weight: Optional[float] = None,
        keyword_weight: Optional[float] = None
    ) -> List[Document]:
        """
        RRF (Reciprocal Rank Fusion) 融合算法
        结合向量检索和关键词检索结果，计算 RRF 分数并排序
        
        Args:
            vector_results: 向量检索结果
            keyword_results: 关键词检索结果
            k: 返回文档数量
            rrf_constant: RRF常数
            vector_weight: 向量权重(为None时使用实例默认值)
            keyword_weight: 关键词权重(为None时使用实例默认值)
        """
        # 使用传入的权重或实例默认权重
        v_weight = vector_weight if vector_weight is not None else self.vector_weight
        k_weight = keyword_weight if keyword_weight is not None else self.keyword_weight
        
        # 构建文档 ID 映射
        doc_scores = defaultdict(float)
        doc_map = {}  # 存储文档对象
        
        # 处理向量检索结果
        for rank, doc in enumerate(vector_results, start=1):
            doc_id = hash(doc.page_content)
            doc_scores[doc_id] += v_weight * (1.0 / (rrf_constant + rank))
            if doc_id not in doc_map:
                doc_map[doc_id] = doc
        
        # 处理关键词检索结果
        for rank, doc in enumerate(keyword_results, start=1):
            doc_id = hash(doc.page_content)
            doc_scores[doc_id] += k_weight * (1.0 / (rrf_constant + rank))
            if doc_id not in doc_map:
                doc_map[doc_id] = doc
        
        # 按 RRF 分数降序排序
        sorted_doc_ids = sorted(
            doc_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:k]
        
        # 构建结果列表
        results = []
        for doc_id, score in sorted_doc_ids:
            doc = doc_map[doc_id]
            doc.metadata['rrf_score'] = float(score)
            doc.metadata['source_type'] = 'hybrid'
            results.append(doc)
        
        return results
    
    def _rerank(self,query:str, candidates:List[Document], k:int) -> List[Document]:
        '''
        通用rerank
        '''
        if not candidates:
            return []
        
        # 如果候选数量少于 k，直接返回所有候选（但仍需计算分数）
        # 如果不计算分数，metadata 中就没有 rerank_score
        
        try:
            pairs = [(query,doc.page_content) for doc in candidates]
            scores = self.reranker.predict(pairs)

            # 组合文档和分数
            doc_scores = zip(candidates, scores)
            
            # 排序
            reranked = sorted(
                doc_scores,
                key=lambda x:x[1],
                reverse=True
            )[:k]

            results = []
            for doc,score in reranked:
                doc.metadata['rerank_score']=float(score)
                results.append(doc) 
            
            return results
        except Exception as e:
            logger.error(f"Rerank 失败: {e}")
            return candidates[:k]

    # ================
    # 辅助方法
    # ================
    def _extract_keywords(self, query: str) -> List[str]:
        """
        从查询中提取关键词
        
        """
        # 步骤1: 跨语言处理 - 检测并翻译中文查询
 
        
        # 步骤2: 英文分词（简单实现）
        import re 
        tokens = re.findall(r'\w+', query.lower())
        
        # 步骤3: 停用词过滤
        from configs.settings import StopwordConfig
        swconfig = StopwordConfig()
        stopwords = swconfig.stopwords
        
        keywords = [token for token in tokens if token not in stopwords and len(token) >= 2]
        
        return keywords  
    
    def translate_query(self, query: str) -> str:
        """
        翻译中文查询为英文
        
        如果没有提供翻译器，返回原查询
        """
        if self.translator is None:
            logger.debug("未提供翻译器，跳过翻译")
            return query
        
        try:
            translation = self.translator(query)
            logger.debug(f"查询翻译: {query} -> {translation}")
            return translation
        except Exception as e:
            logger.warning(f"翻译失败: {e}，使用原查询")
            return query   

    def retrieve_with_scores(
        self, 
        query: str, 
        k: int = 5,
        filter_meta: Optional[Dict[str, Any]] = None,
        mode: str = "hybrid"
    ) -> List[Tuple[Document, float]]:
        """
        带分数的检索（用于调试和评估）
        
        返回 (Document, score) 元组列表
        分数来源：
        - vector: cosine similarity (0-1)
        - keyword: BM25 score (unbounded)
        - hybrid: RRF score (0-1 范围)
        
        实现策略：
            1. 调用对应的检索方法
            2. 从 metadata 中提取分数：
                - doc.metadata["bm25_score"]
                - doc.metadata["rerank_score"]
                - doc.metadata["rrf_score"]
            3. 返回 [(doc, score), ...] 列表
        
        提示：
            用于评估和可视化检索质量
        """
        # TODO: 实现带分数检索
        return []  # 待实现


def create_retriever(
    vector_db: VectorDataBase,
    use_bm25: bool = True,
    use_rerank: bool = True
) -> HybridRetriever:
    """
    工厂函数：创建混合检索器实例
    
    Args:
        vector_db: 向量数据库实例
        use_bm25: 是否启用 BM25
        use_rerank: 是否启用重排
    
    Returns:
        配置好的 HybridRetriever 实例
    """
    return HybridRetriever(
        vector_db=vector_db,
        use_bm25=use_bm25,
        use_rerank=use_rerank
    )
