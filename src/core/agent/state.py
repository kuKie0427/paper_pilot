"""
Agent 状态定义与工具返回结构
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum
from langchain_core.messages import AnyMessage


class TaskType(str, Enum):
    """任务类型枚举"""
    SEARCH = "search"  # 论文搜索
    SUMMARIZE = "summarize"  # 论文总结
    RAG_QA = "rag_qa"  # 知识库问答
    MIXED = "mixed"  # 混合任务


class ClarificationReason(str, Enum):
    """澄清原因"""
    MISSING_PAPER_IDS = "missing_paper_ids"  # 缺少论文 ID
    MISSING_QUERY = "missing_query"  # 缺少查询文本
    MISSING_STYLE = "missing_style"  # 缺少样式/格式
    MISSING_LENGTH = "missing_length"  # 缺少长度指示
    MISSING_COUNT = "missing_count"  # 缺少数量


@dataclass
class SourceInfo:
    """来源信息（用于追溯）"""
    paper_id: str
    page: Optional[int] = None
    chunk_index: Optional[int] = None
    score: Optional[float] = None  # 相关性分数
    source_type: Optional[str] = None  # vector/bm25/hybrid/rerank


@dataclass
class ToolResult:
    """工具执行结果的统一格式"""
    success: bool
    data: Any = None  # 工具实际输出
    sources: List[SourceInfo] = field(default_factory=list)  # 关键信息来源
    error: Optional[str] = None  # 错误信息
    metadata: Dict[str, Any] = field(default_factory=dict)  # 附加信息
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "success": self.success,
            "data": self.data,
            "sources": [
                {
                    "paper_id": src.paper_id,
                    "page": src.page,
                    "chunk_index": src.chunk_index,
                    "score": src.score,
                    "source_type": src.source_type,
                }
                for src in self.sources
            ],
            "error": self.error,
            "metadata": self.metadata,
        }


@dataclass
class ClarificationRequest:
    """澄清请求"""
    reason: ClarificationReason
    question: str  # 澄清问题（如"请选择其中一篇论文"）
    options: Optional[List[str]] = None  # 可选项


@dataclass
class PlanStep:
    """执行计划中的一步"""
    tool_name: str  # 要调用的工具名
    args: Dict[str, Any]  # 工具参数
    description: str  # 步骤描述


class AgentState:
    """
    LangGraph Agent 的状态定义
    
    这里使用 TypedDict 风格来定义状态。
    由于 LangGraph 对状态的要求，我们用字典格式存储。
    """
    
    @staticmethod
    def create_initial() -> Dict[str, Any]:
        """创建初始状态"""
        return {
            "session_id": "",
            "messages": [],  # LangChain Message list
            "task_type": None,  # TaskType
            "selected_paper_ids": [],  # 用户选定的论文 ID 列表
            "pending_clarification": None,  # 待追问的 ClarificationRequest，为空则无
            "plan": [],  # PlanStep 列表
            "executed_steps": [],  # 已执行步骤的结果
            "tool_results_cache": {},  # 可选：缓存减少重复调用
            "final_response": None,  # 最终回复文本
            "final_sources": [],  # 最终回复附带的来源
        }
    
    @staticmethod
    def validate_state(state: Dict[str, Any]) -> bool:
        """验证状态完整性"""
        required_keys = {
            "session_id", "messages", "task_type", "selected_paper_ids",
            "pending_clarification", "plan", "executed_steps"
        }
        return all(key in state for key in required_keys)

