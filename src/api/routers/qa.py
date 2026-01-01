"""
问答 API 路由
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List
from asgiref.sync import sync_to_async

from ..schemas import QuestionRequest, AnswerResponse, SourceInfo
from ..dependencies import get_rag_pipeline, get_paper_service
from ...core import PaperService, RAGPipeline
from ...utils.exceptions import LLMAuthenticationError

router = APIRouter()


@router.post("/ask", response_model=AnswerResponse)
async def ask_question(
    request: QuestionRequest,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline)
):
    """
    单篇或多篇论文问答
    
    Args:
        request: 问题请求
        rag_pipeline: RAG 管道实例（依赖注入）
    
    Returns:
        答案和来源
    """
    try:
        # 使用 sync_to_async 包装同步调用
        result = await sync_to_async(rag_pipeline.ask)(
            question=request.question,
            paper_ids=request.paper_ids,
            retrieval_mode=request.retrieval_mode,
            k=request.k,
        )
        
        # 转换来源信息
        sources = [
            SourceInfo(
                paper_id=s["paper_id"],
                title=s["title"],
                chunk_type=s["chunk_type"],
                content_preview=s["content_preview"],
            )
            for s in result["sources"]
        ]
        
        return AnswerResponse(
            answer=result["answer"],
            sources=sources,
            retrieved_docs=result.get("retrieved_docs", []),
        )
    except LLMAuthenticationError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


@router.post("/ask-multi", response_model=AnswerResponse)
async def ask_multi_papers(
    request: QuestionRequest,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline)
):
    """
    多篇论文问答
    
    Args:
        request: 问题请求，必须包含 paper_ids
        rag_pipeline: RAG 管道实例（依赖注入）
    
    Returns:
        答案和来源
    """
    if not request.paper_ids or len(request.paper_ids) < 1:
        raise HTTPException(status_code=400, detail="至少需要指定一篇论文")
    
    try:
        # 使用 sync_to_async 包装同步调用
        result = await sync_to_async(rag_pipeline.ask_multi)(
            question=request.question,
            paper_ids=request.paper_ids,
            retrieval_mode=request.retrieval_mode,
            k=request.k,
        )
        
        # 转换来源信息
        sources = [
            SourceInfo(
                paper_id=s["paper_id"],
                title=s["title"],
                chunk_type=s["chunk_type"],
                content_preview=s["content_preview"],
            )
            for s in result["sources"]
        ]
        
        return AnswerResponse(
            answer=result["answer"],
            sources=sources,
            retrieved_docs=result.get("retrieved_docs", []),
        )
    except LLMAuthenticationError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


@router.get("/history")
async def get_qa_history(limit: int = 20):
    """
    获取问答历史（暂未实现）
    
    Args:
        limit: 返回数量限制
    
    Returns:
        问答历史列表
    """
    # TODO: 实现问答历史存储和查询
    return {"history": [], "total": 0}

