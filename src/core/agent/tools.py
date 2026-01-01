"""
LangChain Tools 封装
将现有的 PaperService、RAGPipeline 等包装为工具
"""
from typing import List, Dict, Any, Optional
from langchain_core.tools import tool
from langchain_core.documents import Document

from ..services.paper_service import PaperService
from ..rag.rag import RAGPipeline
from .state import ToolResult, SourceInfo


def create_agent_tools(
    paper_service: PaperService,
    rag_pipeline: RAGPipeline,
    llm: Any,
) -> List:
    """
    创建并返回所有工具（作为闭包函数）
    
    Args:
        paper_service: 论文服务实例
        rag_pipeline: RAG 管道实例
        llm: LLM 实例
    
    Returns:
        工具列表
    """
    
    @tool
    def paper_search_tool(query: str, k: int = 10, mode: str = "hybrid") -> Dict[str, Any]:
        """
        论文级相关性搜索
        
        Args:
            query: 搜索查询文本
            k: 返回论文数量（默认 10）
            mode: 检索模式（hybrid/keyword_only/vector_only，默认 hybrid）
        
        Returns:
            包含论文列表和来源信息的结果字典
        """
        try:
            hits = paper_service.search_papers_with_scores(
                query=query,
                k=k,
                retrieval_mode=mode
            )
            
            papers = []
            sources = []
            
            for hit in hits:
                papers.append({
                    "paper_id": hit.paper.paper_id,
                    "title": hit.paper.title,
                    "authors": hit.paper.authors,
                    "relevance_score": hit.relevance_score,
                    "page_count": hit.paper.page_count,
                    "language": hit.paper.language,
                    "preview": hit.content_preview,
                })
                sources.append(SourceInfo(
                    paper_id=hit.paper.paper_id,
                    score=hit.relevance_score,
                    source_type="paper_search"
                ))
            
            # 若无结果也返回至少一条来源（使用哨兵值）
            if not sources:
                sources.append(SourceInfo(
                    paper_id="__query__",
                    score=0.0,
                    source_type="paper_search"
                ))
            
            result = ToolResult(
                success=True,
                data={"papers": papers, "query": query, "mode": mode},
                sources=sources,
            )
            return result.to_dict()
        except Exception as e:
            # 失败时也返回至少一条来源
            sources = [SourceInfo(
                paper_id="__query__",
                source_type="paper_search_error"
            )]
            return ToolResult(
                success=False,
                error=str(e),
                sources=sources
            ).to_dict()
    
    @tool
    def paper_get_tool(paper_id: str) -> Dict[str, Any]:
        """
        获取论文详情
        
        Args:
            paper_id: 论文 ID
        
        Returns:
            论文元数据和来源信息
        """
        try:
            paper = paper_service.get_paper(paper_id)
            if not paper:
                return ToolResult(
                    success=False,
                    error=f"论文不存在: {paper_id}",
                    sources=[SourceInfo(
                        paper_id=paper_id,
                        source_type="paper_get_error"
                    )]
                ).to_dict()
            
            result = ToolResult(
                success=True,
                data={
                    "paper_id": paper.paper_id,
                    "title": paper.title,
                    "authors": paper.authors,
                    "abstract": paper.abstract,
                    "page_count": paper.page_count,
                    "language": paper.language,
                    "source": paper.source,
                    "doi": paper.doi,
                    "figures_count": len(paper.figures),
                    "tables_count": len(paper.tables),
                },
                sources=[SourceInfo(paper_id=paper_id, source_type="paper_get")]
            )
            return result.to_dict()
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                sources=[SourceInfo(
                    paper_id=paper_id,
                    source_type="paper_get_error"
                )]
            ).to_dict()
    
    @tool
    def kb_rag_answer_tool(question: str, paper_ids: Optional[List[str]] = None, k: int = 5) -> Dict[str, Any]:
        """
        基于知识库/向量库回答问题（使用 RAG）
        
        Args:
            question: 问题文本
            paper_ids: 限制搜索的论文 ID 列表（可选）
            k: 检索的文档块数量（默认 5）
        
        Returns:
            答案和来源信息
        """
        try:
            # 调用 RAG 管道
            result = rag_pipeline.ask(
                question=question,
                paper_ids=paper_ids,
                retrieval_mode="hybrid",
                k=k
            )
            
            # 提取来源
            sources = []
            for source in result.get("sources", []):
                sources.append(SourceInfo(
                    paper_id=source.get("paper_id"),
                    source_type="rag_qa"
                ))
            
            # 若无来源也返回哨兵
            if not sources:
                sources.append(SourceInfo(
                    paper_id="__question__",
                    source_type="rag_qa"
                ))
            
            tool_result = ToolResult(
                success=True,
                data={
                    "answer": result.get("answer", ""),
                    "question": question,
                },
                sources=sources,
            )
            return tool_result.to_dict()
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                sources=[SourceInfo(
                    paper_id="__question__",
                    source_type="rag_qa_error"
                )]
            ).to_dict()
    
    @tool
    def paper_summarize_tool(
        paper_id: str,
        style: str = "structured",
        length: str = "medium"
    ) -> Dict[str, Any]:
        """
        对论文生成总结
        
        Args:
            paper_id: 论文 ID
            style: 总结风格（structured/narrative，默认 structured）
            length: 长度（short/medium/long，默认 medium）
        
        Returns:
            总结文本和来源信息
        """
        try:
            # 首先获取论文全文
            paper = paper_service.get_paper(paper_id)
            if not paper:
                return ToolResult(
                    success=False,
                    error=f"论文不存在: {paper_id}",
                    sources=[SourceInfo(
                        paper_id=paper_id,
                        source_type="paper_summarize_error"
                    )]
                ).to_dict()
            
            # 调用 LLM 生成总结
            from langchain_core.messages import HumanMessage
            
            length_hints = {
                "short": "200字左右",
                "medium": "500字左右",
                "long": "1000字以上"
            }
            
            prompt = f"""请对以下论文生成{length_hints.get(length, length_hints['medium'])}的总结（{style}风格）:

标题: {paper.title}
作者: {', '.join(paper.authors)}
摘要: {paper.abstract}

请使用{style}格式组织总结（如果是 structured，请包括背景/方法/贡献/局限/要点等部分）。"""
            
            summary_result = llm.invoke([HumanMessage(content=prompt)])
            summary_text = summary_result.content
            
            tool_result = ToolResult(
                success=True,
                data={
                    "summary": summary_text,
                    "paper_id": paper_id,
                    "style": style,
                    "length": length,
                },
                sources=[SourceInfo(paper_id=paper_id, source_type="paper_summarize")]
            )
            return tool_result.to_dict()
        except Exception as e:
            return ToolResult(
                success=False,
                error=str(e),
                sources=[SourceInfo(
                    paper_id=paper_id,
                    source_type="paper_summarize_error"
                )]
            ).to_dict()
    
    # 返回工具列表
    return [
        paper_search_tool,
        paper_get_tool,
        kb_rag_answer_tool,
        paper_summarize_tool,
    ]

