"""
SQLAlchemy 2.0 异步模型定义
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Text, Integer, Float, DateTime, ForeignKey, ARRAY, JSON, Index, func


class Base(DeclarativeBase):
    """SQLAlchemy 基类"""
    pass


class Paper(Base):
    """论文模型"""
    __tablename__ = "papers"
    
    paper_id: Mapped[str] = mapped_column(String(50), primary_key=True, index=True)
    title: Mapped[str] = mapped_column(Text)
    authors: Mapped[List] = mapped_column(JSON, default=list)
    abstract: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    doi: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # 内容
    full_text: Mapped[str] = mapped_column(Text, default="")
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    language: Mapped[str] = mapped_column(String(10), default="en", index=True)
    
    # 文件信息
    file_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
    
    # 关系
    figures: Mapped[List["Figure"]] = relationship(
        back_populates="paper",
        cascade="all, delete-orphan"
    )
    tables: Mapped[List["Table"]] = relationship(
        back_populates="paper",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("idx_papers_title", "title"),
        Index("idx_papers_language", "language"),
    )
    
    def __repr__(self) -> str:
        return f"<Paper(paper_id={self.paper_id!r}, title={self.title[:50]!r})>"
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "paper_id": self.paper_id,
            "title": self.title,
            "authors": self.authors,
            "abstract": self.abstract,
            "source": self.source,
            "doi": self.doi,
            "full_text": self.full_text,
            "page_count": self.page_count,
            "language": self.language,
            "file_path": self.file_path,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Figure(Base):
    """图片模型"""
    __tablename__ = "figures"
    
    figure_id: Mapped[str] = mapped_column(String(50), primary_key=True, index=True)
    paper_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("papers.paper_id", ondelete="CASCADE"),
        index=True
    )
    title: Mapped[str] = mapped_column(Text)
    page: Mapped[int] = mapped_column(Integer, index=True)
    file_path: Mapped[str] = mapped_column(Text)
    bbox: Mapped[Optional[List[float]]] = mapped_column(
        ARRAY(Float, dimensions=1),
        nullable=True
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    
    # 关系
    paper: Mapped["Paper"] = relationship(back_populates="figures")
    
    __table_args__ = (
        Index("idx_figures_paper_page", "paper_id", "page"),
    )
    
    def __repr__(self) -> str:
        return f"<Figure(figure_id={self.figure_id!r}, title={self.title[:50]!r})>"
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "figure_id": self.figure_id,
            "paper_id": self.paper_id,
            "title": self.title,
            "page": self.page,
            "file_path": self.file_path,
            "bbox": list(self.bbox) if self.bbox else None,
            "description": self.description,
        }


class Table(Base):
    """表格模型"""
    __tablename__ = "tables"
    
    table_id: Mapped[str] = mapped_column(String(50), primary_key=True, index=True)
    paper_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("papers.paper_id", ondelete="CASCADE"),
        index=True
    )
    title: Mapped[str] = mapped_column(Text)
    page: Mapped[int] = mapped_column(Integer, index=True)
    content_markdown: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    bbox: Mapped[Optional[List[float]]] = mapped_column(
        ARRAY(Float, dimensions=1),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    
    # 关系
    paper: Mapped["Paper"] = relationship(back_populates="tables")
    
    __table_args__ = (
        Index("idx_tables_paper_page", "paper_id", "page"),
    )
    
    def __repr__(self) -> str:
        return f"<Table(table_id={self.table_id!r}, title={self.title[:50]!r})>"
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "table_id": self.table_id,
            "paper_id": self.paper_id,
            "title": self.title,
            "page": self.page,
            "content_markdown": self.content_markdown,
            "content_json": self.content_json,
            "bbox": list(self.bbox) if self.bbox else None,
        }

