"""
数据库使用示例
使用 SQLAlchemy 2.0 异步 ORM (SQLAlchemyDatabase)
"""

import asyncio
from src.core import PDFParser, Database, Paper, Figure, Table


async def main():
    """主函数示例"""
    
    # 1. 初始化数据库（SQLAlchemyDatabase 自动管理连接）
    # 注意: SQLAlchemyDatabase 不需要手动 connect/disconnect
    # 数据库配置从环境变量读取: PG_DB, PG_USER, PG_PASSWORD, PG_HOST, PG_PORT
    db = Database()  # Database 是 SQLAlchemyDatabase 的别名
    
    try:
        # 2. SQLAlchemy 使用初始化脚本管理表结构
        # 首次使用前需要运行: python scripts/sqlalchemy_init.py
        # SQLAlchemyDatabase 的 create_tables() 是空方法（通过初始化脚本管理）
        
        # 3. 解析PDF论文
        parser = PDFParser(output_dir="data")
        paper = parser.parse("example.pdf")  # 替换为实际PDF路径
        
        # 4. 插入完整论文数据（自动插入论文、图片和表格）
        paper_id = await db.insert_paper_complete(paper)
        print(f"论文ID: {paper_id}")
        
        # 5. 查询示例
        
        # 根据论文ID获取论文信息
        paper_data = await db.get_paper(paper_id)
        if paper_data:
            print(f"论文标题: {paper_data['title']}")
            print(f"作者: {paper_data['authors']}")
        
        # 根据标题搜索论文
        papers = await db.get_papers_by_title("机器学习")
        print(f"找到 {len(papers)} 篇相关论文")
        
        # 获取论文的所有图片
        figures = await db.get_figures_by_paper(paper_id)
        print(f"论文包含 {len(figures)} 张图片")
        for figure in figures:
            print(f"  - {figure['title']} (第{figure['page']}页)")
        
        # 获取论文的所有表格
        tables = await db.get_tables_by_paper(paper_id)
        print(f"论文包含 {len(tables)} 个表格")
        for table in tables:
            print(f"  - {table['title']} (第{table['page']}页)")
        
        # 6. 删除示例（可选）
        # await db.delete_paper(paper_id)
        
    except Exception as e:
        print(f"操作失败: {e}")
    finally:
        # SQLAlchemyDatabase 需要手动断开连接
        await db.disconnect()


async def manual_insert_example():
    """手动插入数据示例"""
    
    # SQLAlchemyDatabase 自动管理连接
    db = Database()  # Database 是 SQLAlchemyDatabase 的别名
    # 首次使用前需要运行: python scripts/sqlalchemy_init.py
    
    try:
        # 创建论文对象
        paper = Paper(
            paper_id="paper_001",
            title="深度学习在图像识别中的应用",
            authors=["张三", "李四"],
            abstract="本文研究了深度学习技术在图像识别领域的应用...",
            source="IEEE",
            doi="10.1109/example.2024.123456",
            full_text="完整的论文文本...",
            page_count=10,
            language="zh"
        )
        
        # 插入论文
        paper_id = await db.insert_paper(paper)
        
        # 创建图片对象
        figure = Figure(
            figure_id="paper_001_fig_1",
            paper_id=paper_id,
            title="Figure 1: 模型架构图",
            page=3,
            file_path="data/figures/paper_001_fig_1.png",
            bbox=(100, 200, 400, 500),
            description="这是一个深度学习模型的架构示意图"
        )
        
        # 插入图片
        await db.insert_figure(figure)
        
        # 创建表格对象
        table = Table(
            table_id="paper_001_tab_1",
            paper_id=paper_id,
            title="Table 1: 性能对比",
            page=5,
            content_markdown="| 模型 | 准确率 |\n|------|--------|\n| CNN | 95.2% |\n| ResNet | 97.8% |",
            content_json=[
                {"模型": "CNN", "准确率": "95.2%"},
                {"模型": "ResNet", "准确率": "97.8%"}
            ],
            bbox=(50, 300, 450, 500)
        )
        
        # 插入表格
        await db.insert_table(table)
        
        print(f"手动插入完成，论文ID: {paper_id}")
    finally:
        # SQLAlchemyDatabase 需要手动断开连接
        await db.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
    # asyncio.run(manual_insert_example())
