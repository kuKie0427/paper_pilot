"""
端到端流程测试
"""

import pytest
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core import PaperService, Database, VectorDataBase


@pytest.fixture
def paper_service():
    """创建论文服务实例（使用 SQLAlchemyDatabase）"""
    db = Database()  # Database 是 SQLAlchemyDatabase 的别名
    vector_db = VectorDataBase()
    return PaperService(db=db, vector_db=vector_db)


def test_paper_processing_pipeline(paper_service, tmp_path):
    """测试论文处理流程"""
    # 这个测试需要实际的 PDF 文件
    # 在实际测试中，应该使用测试 PDF 文件
    pytest.skip("需要测试 PDF 文件")


def test_end_to_end_qa(paper_service):
    """测试端到端问答流程"""
    # 这个测试需要数据库中有数据
    pytest.skip("需要测试数据")

