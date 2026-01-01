"""
搜索相关的数据模型
"""
from dataclasses import dataclass
from typing import Optional
from .models import Paper


@dataclass
class PaperSearchHit:
    """
    搜索结果：论文级别的命中信息
    
    用于承载搜索专有字段（分数、预览），避免污染领域模型 Paper
    """
    paper: Paper                          # 论文对象
    relevance_score: float                # 论文级相关性分数（0-1）
    content_preview: Optional[str] = None # 最佳匹配块的内容预览
    
    def to_dict(self):
        """转换为字典"""
        return {
            "paper": self.paper.to_dict(),
            "relevance_score": self.relevance_score,
            "content_preview": self.content_preview,
        }

