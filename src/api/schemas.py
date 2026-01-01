"""
API 数据模型定义
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# 论文相关模型
class PaperUploadRequest(BaseModel):
    """
    论文上传请求
    
    Args:
    file_path: str = Field(..., description="PDF文件路径")
    """
    file_path: str = Field(..., description="PDF文件路径")


class PaperResponse(BaseModel):
    """
    论文响应
    
    Args:
    paper_id: 论文ID
    title: 论文标题
    authors: 论文作者
    abstract: 论文摘要
    source: 论文来源
    doi: 论文DOI
    page_count: 论文页数
    language: 论文语言
    figures_count: 论文图片数量
    tables_count: 论文表格数量
    """
    paper_id: str
    title: str
    authors: List[str] = []
    abstract: str = ""
    source: Optional[str] = None
    doi: Optional[str] = None
    page_count: int = 0
    language: str = "en"
    figures_count: int = 0
    tables_count: int = 0


class PaperListResponse(BaseModel):
    """
    论文列表响应
    
    Args:
    papers: 论文列表
    total: 论文总数
    """
    papers: List[PaperResponse]
    total: int


class BatchUploadItemResponse(BaseModel):
    """
    批量上传单项响应
    
    Args:
    filename: 上传的文件名
    success: 是否处理成功
    paper: 成功时返回的论文信息
    error: 失败时的错误信息
    """
    filename: str = Field(..., description="上传的文件名")
    success: bool = Field(..., description="是否处理成功")
    paper: Optional[PaperResponse] = Field(None, description="成功时返回的论文信息")
    error: Optional[str] = Field(None, description="失败时的错误信息")


class BatchUploadResponse(BaseModel):
    """
    批量上传响应
    
    Args:
    success_count: 成功处理的论文数量
    failure_count: 失败的论文数量
    total_count: 总上传论文数量
    results: 每个文件的处理结果
    """
    success_count: int = Field(..., description="成功处理的论文数量")
    failure_count: int = Field(..., description="失败的论文数量")
    total_count: int = Field(..., description="总上传论文数量")
    results: List[BatchUploadItemResponse] = Field(..., description="每个文件的处理结果")


# 问答相关模型
class QuestionRequest(BaseModel):
    """
    问题请求
    
    Args:
    question: 用户问题
    paper_ids: 限制检索的论文ID列表
    retrieval_mode: 检索模式: hybrid/keyword_only/vector_only
    k: 检索文档数量
    """
    question: str = Field(..., description="用户问题")
    paper_ids: Optional[List[str]] = Field(None, description="限制检索的论文ID列表")
    retrieval_mode: str = Field("hybrid", description="检索模式: hybrid/keyword_only/vector_only")
    k: Optional[int] = Field(5, description="检索文档数量")


class SourceInfo(BaseModel):
    """
    来源信息
    
    Args:
    paper_id: str = Field(..., description="论文ID")
    title: str = Field(..., description="论文标题")
    chunk_type: str = Field(..., description="块类型")
    content_preview: str = Field(..., description="内容预览")
    """
    paper_id: str
    title: str
    chunk_type: str
    content_preview: str


class AnswerResponse(BaseModel):
    """
    答案响应
    
    Args:
    answer: str = Field(..., description="答案")
    sources: List[SourceInfo] = Field(..., description="来源信息")
    retrieved_docs: List[Dict[str, Any]] = Field([], description="检索文档")
    """
    answer: str
    sources: List[SourceInfo]
    retrieved_docs: List[Dict[str, Any]] = []


# 检索相关模型
class SearchRequest(BaseModel):
    """
    搜索请求
    
    Args:
    query: str = Field(..., description="搜索查询")
    k: int = Field(10, description="返回数量")
    retrieval_mode: str = Field("hybrid", description="检索模式")
    """
    query: str = Field(..., description="搜索查询")
    k: int = Field(10, description="返回数量")
    retrieval_mode: str = Field("hybrid", description="检索模式")


class SearchResult(BaseModel):
    """
    搜索结果
    
    Args:
    paper_id: str = Field(..., description="论文ID")
    title: str = Field(..., description="论文标题")
    authors: List[str] = Field(..., description="论文作者")
    relevance_score: float = Field(0.0, description="相关性得分")
    content_preview: Optional[str] = Field(None, description="内容预览")
    """
    paper_id: str
    title: str
    authors: List[str] = []
    relevance_score: float = 0.0
    content_preview: Optional[str] = None


class SearchResponse(BaseModel):
    """
    搜索响应
    
    Args:
    results: List[SearchResult] = Field(..., description="搜索结果")
    total: int = Field(..., description="总数")
    """
    results: List[SearchResult]
    total: int


# 通用响应
class MessageResponse(BaseModel):
    """
    消息响应
    
    Args:
    message: str = Field(..., description="消息")
    success: bool = Field(..., description="是否成功")
    """
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    """
    错误响应
    
    Args:
    error: str = Field(..., description="错误信息")
    detail: Optional[str] = Field(None, description="详细信息")
    """
    error: str
    detail: Optional[str] = None


# Agent 相关模型
class AgentSourceInfo(BaseModel):
    """
    Agent 工具结果中的来源信息
    """
    paper_id: str = Field(..., description="论文 ID")
    page: Optional[int] = Field(None, description="页码")
    chunk_index: Optional[int] = Field(None, description="块索引")
    score: Optional[float] = Field(None, description="相关性分数")
    source_type: Optional[str] = Field(None, description="来源类型")


class AgentChatRequest(BaseModel):
    """
    Agent 聊天请求
    """
    session_id: Optional[str] = Field(None, description="会话 ID（首次可不提供）")
    message: str = Field(..., description="用户消息")


class AgentChatResponse(BaseModel):
    """
    Agent 聊天响应
    """
    session_id: str = Field(..., description="会话 ID")
    response_type: str = Field(..., description="响应类型：final|clarify")
    text: str = Field(..., description="回复文本")
    sources: List[AgentSourceInfo] = Field(default=[], description="来源信息列表")


class AgentStreamEvent(BaseModel):
    """
    Agent SSE 流式事件
    """
    event_type: str = Field(..., description="事件类型：token|tool_call|tool_result|final|clarify")
    content: str = Field(..., description="事件内容")
    data: Optional[Dict[str, Any]] = Field(None, description="附加数据")


