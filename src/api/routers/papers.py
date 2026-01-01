"""
论文管理 API 路由
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from typing import List
from pathlib import Path

from ..schemas import (
    PaperResponse,
    PaperListResponse,
    PaperUploadRequest,
    BatchUploadResponse,
    BatchUploadItemResponse,
    MessageResponse,
    ErrorResponse,
)
from ..dependencies import get_paper_service
from ...core import PaperService

router = APIRouter()


@router.post("/upload-files", response_model=BatchUploadResponse)
async def upload_papers_batch(
    files: List[UploadFile] = File(...),
    service: PaperService = Depends(get_paper_service)
):
    """
    批量上传 PDF 文件并解析

    Args:
        files: 上传的 PDF 文件列表
        service: 论文服务实例（依赖注入）

    Returns:
        批量上传结果
    """
    results = []
    success_count = 0
    failure_count = 0

    # 创建上传目录
    upload_dir = Path("data/papers")
    upload_dir.mkdir(parents=True, exist_ok=True)

    for file in files:
        try:
            # 保存上传的文件
            file_path = upload_dir / file.filename
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)

            # 处理论文
            paper = await service.process_paper(
                pdf_path=str(file_path),
                store_metadata=True,
                store_vectors=True,
                skip_existing=True,
            )

            # 创建成功响应
            paper_response = PaperResponse(
                paper_id=paper.paper_id,
                title=paper.title,
                authors=paper.authors,
                abstract=paper.abstract,
                page_count=paper.page_count,
                language=paper.language,
                figures_count=len(paper.figures),
                tables_count=len(paper.tables),
            )

            results.append(BatchUploadItemResponse(
                filename=file.filename,
                success=True,
                paper=paper_response,
                error=None
            ))
            success_count += 1

        except Exception as e:
            # 创建失败响应
            results.append(BatchUploadItemResponse(
                filename=file.filename,
                success=False,
                paper=None,
                error=str(e)
            ))
            failure_count += 1

    return BatchUploadResponse(
        success_count=success_count,
        failure_count=failure_count,
        total_count=len(files),
        results=results
    )


@router.get("/", response_model=PaperListResponse)
async def list_papers(
    limit: int = 100,
    offset: int = 0,
    service: PaperService = Depends(get_paper_service)
):
    """
    获取论文列表
    
    Args:
        limit: 返回数量限制
        offset: 偏移量
        service: 论文服务实例（依赖注入）
    
    Returns:
        论文列表
    """
    try:
        papers = await service.list_papers(limit=limit, offset=offset)
        
        # 转换为响应格式
        processed_papers = []
        for paper in papers:
            processed_papers.append(PaperResponse(
                paper_id=paper.paper_id,
                title=paper.title,
                authors=paper.authors,
                abstract=paper.abstract,
                source=paper.source,
                doi=paper.doi,
                page_count=paper.page_count,
                language=paper.language,
                figures_count=len(paper.figures),
                tables_count=len(paper.tables),
            ))
        
        return PaperListResponse(papers=processed_papers, total=len(processed_papers))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{paper_id}", response_model=PaperResponse)
async def get_paper(
    paper_id: str,
    service: PaperService = Depends(get_paper_service)
):
    """
    获取论文详情
    
    Args:
        paper_id: 论文ID
        service: 论文服务实例（依赖注入）
    
    Returns:
        论文信息
    """
    try:
        paper = await service.get_paper(paper_id)
        if not paper:
            raise HTTPException(status_code=404, detail=f"论文不存在: {paper_id}")
        
        return PaperResponse(
            paper_id=paper.paper_id,
            title=paper.title,
            authors=paper.authors,
            abstract=paper.abstract,
            source=paper.source,
            doi=paper.doi,
            page_count=paper.page_count,
            language=paper.language,
            figures_count=len(paper.figures),
            tables_count=len(paper.tables),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{paper_id}", response_model=MessageResponse)
async def delete_paper(
    paper_id: str,
    service: PaperService = Depends(get_paper_service)
):
    """
    删除论文
    
    Args:
        paper_id: 论文ID
        service: 论文服务实例（依赖注入）
    
    Returns:
        删除结果
    """
    try:
        success = await service.delete_paper(paper_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"论文不存在: {paper_id}")
        
        return MessageResponse(message=f"论文 {paper_id} 已删除")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

