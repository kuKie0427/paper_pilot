"""
基于 SQLAlchemy 2.0 异步 ORM 的数据库操作类
提供与原有 Database 类兼容的接口（异步版本）
"""

from typing import List, Dict, Any, Optional
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from .sqlalchemy_models import Paper as PaperModel, Figure as FigureModel, Table as TableModel, Base
from .database_session import get_db_session
from ...models import Paper, Figure, Table
from src.utils.helpers import parse_authors
from configs.settings import PostgresConfig


class SQLAlchemyDatabase:
    """基于 SQLAlchemy 异步 ORM 的数据库操作类"""
    
    def __init__(self, config: Optional[PostgresConfig] = None):
        """
        初始化数据库
        
        Args:
            config: PostgreSQL 配置，None 时使用默认配置
        """
        self.db_session = get_db_session(config)
    
    async def connect(self):
        """连接数据库（SQLAlchemy 自动管理连接）"""
        pass
    
    async def disconnect(self):
        """断开数据库连接"""
        await self.db_session.close()
    
    def create_tables(self):
        """创建数据库表（通过初始化脚本）"""
        pass
    
    async def insert_paper(self, paper: Paper) -> str:
        """
        插入论文记录
        
        Args:
            paper: Paper 对象
            
        Returns:
            插入的论文ID
        """
        async with self.db_session.get_session() as session:
            async with session.begin():
                # 检查记录是否存在
                result = await session.execute(
                    select(PaperModel).where(PaperModel.paper_id == paper.paper_id)
                )
                paper_obj = result.scalar_one_or_none()
                
                if paper_obj:
                    # 更新现有记录
                    paper_obj.title = paper.title
                    paper_obj.authors = paper.authors
                    paper_obj.abstract = paper.abstract
                    paper_obj.source = paper.source
                    paper_obj.doi = paper.doi
                    paper_obj.full_text = paper.full_text
                    paper_obj.page_count = paper.page_count
                    paper_obj.language = paper.language
                    paper_obj.file_path = paper.file_path
                else:
                    # 创建新记录
                    paper_obj = PaperModel(
                        paper_id=paper.paper_id,
                        title=paper.title,
                        authors=paper.authors,
                        abstract=paper.abstract,
                        source=paper.source,
                        doi=paper.doi,
                        full_text=paper.full_text,
                        page_count=paper.page_count,
                        language=paper.language,
                        file_path=paper.file_path,
                    )
                    session.add(paper_obj)
                
                return paper_obj.paper_id
    
    async def insert_figure(self, figure: Figure) -> str:
        """
        插入图片记录
        
        Args:
            figure: Figure 对象
            
        Returns:
            插入的图片ID
        """
        async with self.db_session.get_session() as session:
            async with session.begin():
                # 检查论文是否存在
                result = await session.execute(
                    select(PaperModel).where(PaperModel.paper_id == figure.paper_id)
                )
                paper_obj = result.scalar_one_or_none()
                if not paper_obj:
                    raise ValueError(f"论文不存在: {figure.paper_id}")
                
                # 检查图片是否存在
                result = await session.execute(
                    select(FigureModel).where(FigureModel.figure_id == figure.figure_id)
                )
                figure_obj = result.scalar_one_or_none()
                
                if figure_obj:
                    # 更新现有记录
                    figure_obj.paper_id = figure.paper_id
                    figure_obj.title = figure.title
                    figure_obj.page = figure.page
                    figure_obj.file_path = figure.file_path
                    figure_obj.bbox = list(figure.bbox) if figure.bbox else None
                    figure_obj.description = figure.description
                else:
                    # 创建新记录
                    figure_obj = FigureModel(
                        figure_id=figure.figure_id,
                        paper_id=figure.paper_id,
                        title=figure.title,
                        page=figure.page,
                        file_path=figure.file_path,
                        bbox=list(figure.bbox) if figure.bbox else None,
                        description=figure.description,
                    )
                    session.add(figure_obj)
                
                return figure_obj.figure_id
    
    async def insert_table(self, table: Table) -> str:
        """
        插入表格记录
        
        Args:
            table: Table 对象
            
        Returns:
            插入的表格ID
        """
        async with self.db_session.get_session() as session:
            async with session.begin():
                # 检查论文是否存在
                result = await session.execute(
                    select(PaperModel).where(PaperModel.paper_id == table.paper_id)
                )
                paper_obj = result.scalar_one_or_none()
                if not paper_obj:
                    raise ValueError(f"论文不存在: {table.paper_id}")
                
                # 检查表格是否存在
                result = await session.execute(
                    select(TableModel).where(TableModel.table_id == table.table_id)
                )
                table_obj = result.scalar_one_or_none()
                
                if table_obj:
                    # 更新现有记录
                    table_obj.paper_id = table.paper_id
                    table_obj.title = table.title
                    table_obj.page = table.page
                    table_obj.content_markdown = table.content_markdown
                    table_obj.content_json = table.content_json
                    table_obj.bbox = list(table.bbox) if table.bbox else None
                else:
                    # 创建新记录
                    table_obj = TableModel(
                        table_id=table.table_id,
                        paper_id=table.paper_id,
                        title=table.title,
                        page=table.page,
                        content_markdown=table.content_markdown,
                        content_json=table.content_json,
                        bbox=list(table.bbox) if table.bbox else None,
                    )
                    session.add(table_obj)
                
                return table_obj.table_id
    
    async def insert_paper_complete(self, paper: Paper) -> str:
        """
        插入完整的论文数据（包括图片和表格）
        
        Args:
            paper: Paper 对象
            
        Returns:
            插入的论文ID
        """
        # 插入论文
        paper_id = await self.insert_paper(paper)
        
        # 插入图片
        for figure in paper.figures:
            await self.insert_figure(figure)
        
        # 插入表格
        for table in paper.tables:
            await self.insert_table(table)
        
        return paper_id
    
    async def get_paper(self, paper_id: str) -> Optional[Dict[str, Any]]:
        """
        获取论文信息
        
        Args:
            paper_id: 论文ID
            
        Returns:
            论文数据字典
        """
        async with self.db_session.get_session() as session:
            result = await session.execute(
                select(PaperModel)
                .options(
                    selectinload(PaperModel.figures),
                    selectinload(PaperModel.tables)
                )
                .where(PaperModel.paper_id == paper_id)
            )
            paper_obj = result.scalar_one_or_none()
            
            if not paper_obj:
                return None
            
            result_dict = paper_obj.to_dict()
            
            # 确保authors是列表格式
            result_dict['authors'] = parse_authors(result_dict.get('authors'))
            
            # 添加关联的图片和表格
            result_dict['figures'] = [f.to_dict() for f in paper_obj.figures]
            result_dict['tables'] = [t.to_dict() for t in paper_obj.tables]
            
            return result_dict
    
    async def get_papers_by_title(self, title: str) -> List[Dict[str, Any]]:
        """
        根据标题搜索论文
        
        Args:
            title: 论文标题关键词
            
        Returns:
            论文列表
        """
        async with self.db_session.get_session() as session:
            result = await session.execute(
                select(PaperModel)
                .where(PaperModel.title.ilike(f"%{title}%"))
                .order_by(PaperModel.created_at.desc())
            )
            papers = result.scalars().all()
            return [p.to_dict() for p in papers]
    
    async def get_figures_by_paper(self, paper_id: str) -> List[Dict[str, Any]]:
        """
        获取论文的所有图片
        
        Args:
            paper_id: 论文ID
            
        Returns:
            图片列表
        """
        async with self.db_session.get_session() as session:
            result = await session.execute(
                select(FigureModel)
                .where(FigureModel.paper_id == paper_id)
                .order_by(FigureModel.page, FigureModel.figure_id)
            )
            figures = result.scalars().all()
            return [f.to_dict() for f in figures]
    
    async def get_tables_by_paper(self, paper_id: str) -> List[Dict[str, Any]]:
        """
        获取论文的所有表格
        
        Args:
            paper_id: 论文ID
            
        Returns:
            表格列表
        """
        async with self.db_session.get_session() as session:
            result = await session.execute(
                select(TableModel)
                .where(TableModel.paper_id == paper_id)
                .order_by(TableModel.page, TableModel.table_id)
            )
            tables = result.scalars().all()
            return [t.to_dict() for t in tables]
    
    async def delete_paper(self, paper_id: str) -> bool:
        """
        删除论文（级联删除相关图片和表格）
        
        Args:
            paper_id: 论文ID
            
        Returns:
            是否删除成功
        """
        async with self.db_session.get_session() as session:
            async with session.begin():
                result = await session.execute(
                    select(PaperModel).where(PaperModel.paper_id == paper_id)
                )
                paper_obj = result.scalar_one_or_none()
                
                if not paper_obj:
                    return False
                
                await session.delete(paper_obj)
                return True
    
    async def list_papers(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """
        获取论文列表
        
        Args:
            limit: 返回数量限制
            offset: 偏移量
            
        Returns:
            论文列表
        """
        async with self.db_session.get_session() as session:
            result = await session.execute(
                select(PaperModel)
                .order_by(PaperModel.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            papers = result.scalars().all()
            results = []
            for p in papers:
                paper_dict = p.to_dict()
                # 确保authors是列表格式
                paper_dict['authors'] = parse_authors(paper_dict.get('authors'))
                results.append(paper_dict)
            return results
