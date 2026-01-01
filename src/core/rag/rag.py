"""
RAG 问答管道模块
整合检索和生成，实现检索增强生成功能
"""

from typing import List, Optional, Dict, Any
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from ..retrieval.hybrid_retriever import HybridRetriever
from ..storage.vector_store import VectorDataBase
from src.services.llm import get_chat_model, translate_query_to_english
from src.utils.exceptions import raise_if_llm_auth_error
from configs.settings import LLMConfig


class RAGPipeline:
    """RAG 问答管道"""
    
    def __init__(
        self,
        vector_db: VectorDataBase,
        retriever: Optional[HybridRetriever] = None,
        llm: Optional[Any] = None,
        use_hybrid_retrieval: bool = True,
        retrieval_k: int = 5,
    ):
        """
        初始化 RAG 管道
        
        Args:
            vector_db: 向量数据库实例
            retriever: 检索器实例，None 时自动创建
            llm: LLM 实例，None 时自动创建
            use_hybrid_retrieval: 是否使用混合检索
            retrieval_k: 检索文档数量
        """
        self.vector_db = vector_db
        self.retrieval_k = retrieval_k
        
        # 创建 LLM
        if llm is None:
            config = LLMConfig()
            self.llm = get_chat_model(
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        else:
            self.llm = llm
        
        # 创建翻译器函数
        def translator(query: str) -> str:
            return translate_query_to_english(query, self.llm)
        
        # 创建检索器
        if retriever is None:
            self.retriever = HybridRetriever(
                vector_db=vector_db,
                use_bm25=use_hybrid_retrieval,
                use_rerank=True,
                translator=translator,
            )
        else:
            self.retriever = retriever
        
        # 创建输出解析器
        self.output_parser = StrOutputParser()
        
        # 创建提示模板
        self.prompt_template = ChatPromptTemplate.from_messages([
            ("system", """你是一个专业的学术论文助手。请基于提供的论文内容回答问题。
回答要求：
1. 基于提供的上下文内容回答，不要编造信息
2. 如果上下文中没有相关信息，请明确说明
3. 回答要准确、简洁、专业
4. 如果引用了具体内容，请标注来源（论文标题或章节）"""),
            ("human", """论文内容：
{context}

问题：{question}

请基于上述论文内容回答问题："""),
        ])
    
    def ask(
        self,
        question: str,
        paper_ids: Optional[List[str]] = None,
        retrieval_mode: str = "hybrid",
        k: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        回答问题
        
        Args:
            question: 用户问题
            paper_ids: 限制检索的论文ID列表，None 表示检索所有论文
            retrieval_mode: 检索模式 (hybrid/keyword_only/vector_only)
            k: 检索文档数量，None 时使用默认值
        
        Returns:
            包含答案和引用的字典
        """
        # 确定检索数量
        retrieval_k = k if k is not None else self.retrieval_k
        
        # 构建过滤条件
        filter_meta = None
        if paper_ids:
            if len(paper_ids) == 1:
                filter_meta = {"paper_id": paper_ids[0]}
            else:
                # 多个论文ID的情况，需要在检索后过滤
                filter_meta = None
        
        # 检索相关文档
        retrieved_docs = self.retriever.retrieve(
            query=question,
            k=retrieval_k,
            filter_meta=filter_meta,
            mode=retrieval_mode,
        )
        
        # 如果指定了多个论文ID，进行后过滤
        if paper_ids and len(paper_ids) > 1:
            retrieved_docs = [
                doc for doc in retrieved_docs
                if doc.metadata.get("paper_id") in paper_ids
            ]
        
        if not retrieved_docs:
            return {
                "answer": "抱歉，没有找到相关的论文内容来回答这个问题。",
                "sources": [],
                "retrieved_docs": [],
            }
        
        # 构建上下文
        context_parts = []
        sources = []
        seen_papers = set()
        
        for doc in retrieved_docs:
            paper_id = doc.metadata.get("paper_id", "unknown")
            paper_title = doc.metadata.get("title", "未知论文")
            chunk_type = doc.metadata.get("chunk_type", "content")
            
            # 添加来源信息
            source_info = {
                "paper_id": paper_id,
                "title": paper_title,
                "chunk_type": chunk_type,
                "content_preview": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
            }
            sources.append(source_info)
            
            # 构建上下文片段
            context_part = f"[来源: {paper_title}]\n{doc.page_content}"
            context_parts.append(context_part)
            
            if paper_id not in seen_papers:
                seen_papers.add(paper_id)
        
        context = "\n\n---\n\n".join(context_parts)
        
        # 生成答案
        try:
            chain = self.prompt_template | self.llm | self.output_parser
            answer = chain.invoke({
                "context": context,
                "question": question,
            })
        except Exception as e:
            raise_if_llm_auth_error(e, "LLM 服务")
            # 其他错误直接抛出
            raise
        
        return {
            "answer": answer,
            "sources": sources,
            "retrieved_docs": [
                {
                    "content": doc.page_content[:500],
                    "metadata": doc.metadata,
                }
                for doc in retrieved_docs[:5]  # 只返回前5个
            ],
        }
    
    def ask_multi(
        self,
        question: str,
        paper_ids: List[str],
        retrieval_mode: str = "hybrid",
        k: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        基于多篇论文回答问题
        
        Args:
            question: 用户问题
            paper_ids: 论文ID列表
            retrieval_mode: 检索模式
            k: 检索文档数量
        
        Returns:
            包含答案和引用的字典
        """
        return self.ask(
            question=question,
            paper_ids=paper_ids,
            retrieval_mode=retrieval_mode,
            k=k,
        )

