"""
检索 API 路由
"""

from fastapi import APIRouter, HTTPException, Depends

from ..schemas import (
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from ..dependencies import get_paper_service
from ...core import PaperService

router = APIRouter()


@router.post("/semantic", response_model=SearchResponse)
async def semantic_search(
    request: SearchRequest,
    service: PaperService = Depends(get_paper_service)
):
    """
    语义检索（论文级相关性）
    
    Args:
        request: 搜索请求
        service: 论文服务实例（依赖注入）
    
    Returns:
        搜索结果（按论文级相关性排序）
    """
    try:
        # 使用服务进行论文级搜索（带分数聚合）
        hits = await service.search_papers_with_scores(
            query=request.query,
            k=request.k,
            retrieval_mode=request.retrieval_mode,
        )
        
        # 转换为响应格式
        search_results = [
            SearchResult(
                paper_id=hit.paper.paper_id,
                title=hit.paper.title,
                authors=hit.paper.authors,
                relevance_score=hit.relevance_score,
                content_preview=hit.content_preview,
            )
            for hit in hits
        ]
        
        return SearchResponse(
            results=search_results,
            total=len(search_results),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

