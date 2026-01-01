"""
数据模型定义
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class Figure:
    """图片数据模型"""
    figure_id: str  # paper_001_fig_1
    paper_id: str
    title: str  # Figure 1: Model Architecture
    page: int
    file_path: str  # data/figures/paper_001_fig_1.png
    bbox: Optional[tuple] = None  # (x0, y0, x1, y1) 位置信息
    description: Optional[str] = None  # VLM生成的描述
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "figure_id": self.figure_id,
            "paper_id": self.paper_id,
            "title": self.title,
            "page": self.page,
            "file_path": self.file_path,
            "bbox": self.bbox,
            "description": self.description,
        }


@dataclass
class Table:
    """表格数据模型"""
    table_id: str  # paper_001_tab_1
    paper_id: str
    title: str  # Table 1: Performance Comparison
    page: int
    content_markdown: str  # Markdown格式的表格内容
    content_json: Optional[List[Dict]] = None  # JSON格式的表格数据
    bbox: Optional[tuple] = None  # (x0, y0, x1, y1) 位置信息
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "table_id": self.table_id,
            "paper_id": self.paper_id,
            "title": self.title,
            "page": self.page,
            "content_markdown": self.content_markdown,
            "content_json": self.content_json,
            "bbox": self.bbox,
        }


@dataclass
class Paper:
    """论文数据模型"""
    paper_id: str  # 唯一标识
    title: str
    authors: List[str] = field(default_factory=list)
    abstract: str = ""
    source: Optional[str] = None  # arXiv, IEEE, ACM, etc.
    doi: Optional[str] = None
    
    # 内容
    figures: List[Figure] = field(default_factory=list)
    tables: List[Table] = field(default_factory=list)
    
    # 原始数据
    full_text: str = ""
    page_count: int = 0
    language: str = "en"  # en, zh
    
    # 文件信息
    file_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "paper_id": self.paper_id,
            "title": self.title,
            "authors": self.authors,
            "abstract": self.abstract,
            "source": self.source,
            "doi": self.doi,
            "figures": [f.to_dict() for f in self.figures],
            "tables": [t.to_dict() for t in self.tables],
            "full_text": self.full_text,
            "page_count": self.page_count,
            "language": self.language,
            "file_path": self.file_path,
        }
    
