"""
测试 SQLAlchemy ORM 集成
"""

import sys
import asyncio
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.storage.orm.database import SQLAlchemyDatabase
from src.core.models import Paper, Figure, Table


async def test_sqlalchemy_orm(paper_id: str) -> None:
    """测试 SQLAlchemy ORM 集成"""
    db = SQLAlchemyDatabase()
    paper = await db.get_paper(paper_id)
    if paper:
        if paper.get('tables'):
            for table in paper.get('tables'):
                print(f"表格: {table.get('title')}")
                print(f"页面: {table.get('page')}")
                print(f"内容: \n{table.get('content_json')}")
        else:
            print("没有表格")
        # if paper.get('figures'):
        #     for figure in paper.get('figures'):
        #             print(f"图片: {figure.get('title')}")
        #             print(f"内容: {figure.get('description')}")
        # else:
        #     print("没有图片")
    
    await db.disconnect()


if __name__ == "__main__":
    asyncio.run(test_sqlalchemy_orm("7d40d7815403"))
