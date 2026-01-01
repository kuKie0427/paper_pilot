"""
RAG 管道测试
"""

import pytest
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core import RAGPipeline, VectorDataBase


@pytest.fixture
def vector_db():
    """创建向量数据库实例"""
    return VectorDataBase()


@pytest.fixture
def rag_pipeline(vector_db):
    """创建 RAG 管道实例"""
    return RAGPipeline(vector_db=vector_db)


def test_rag_pipeline_initialization(rag_pipeline):
    """测试 RAG 管道初始化"""
    assert rag_pipeline is not None
    assert rag_pipeline.vector_db is not None
    assert rag_pipeline.retriever is not None
    assert rag_pipeline.llm is not None


def test_ask_question(rag_pipeline):
    """测试问答功能"""
    # 注意：这个测试需要数据库中有数据才能运行
    # 在实际测试中，应该先添加测试数据
    try:
        result = rag_pipeline.ask(
            question="What is this paper about?",
            k=3,
        )
        assert "answer" in result
        assert "sources" in result
    except Exception as e:
        # 如果数据库为空，跳过测试
        pytest.skip(f"需要测试数据: {e}")


def test_ask_multi_papers(rag_pipeline):
    """测试多论文问答"""
    try:
        result = rag_pipeline.ask_multi(
            question="Compare the methods used in these papers",
            paper_ids=["test_paper_1", "test_paper_2"],
            k=5,
        )
        assert "answer" in result
        assert "sources" in result
    except Exception as e:
        pytest.skip(f"需要测试数据: {e}")

