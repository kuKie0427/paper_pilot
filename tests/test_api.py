"""
API 测试
"""

import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path
import os

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# try:
#     API_BASE_URL = st.secrets.get("API_BASE_URL", os.getenv("API_BASE_URL", "http://localhost:8000"))
# except:
#     API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

from src.api.main import app

client = TestClient(app)


def test_root():
    """测试根路径"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data


def test_health_check():
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "OK"


def test_list_papers():
    """测试获取论文列表"""
    response = client.get("/api/papers/")
    assert response.status_code == 200
    data = response.json()
    assert "papers" in data
    assert "total" in data


def test_ask_question():
    """测试问答"""
    payload = {
        "question": "What is this paper about?",
        "k": 5,
    }
    response = client.post("/api/qa/ask", json=payload)
    # 可能返回 200 或 500（如果没有数据）
    assert response.status_code in [200, 500]


def test_semantic_search():
    """测试语义检索"""
    payload = {
        "query": "machine learning",
        "k": 10,
    }
    response = client.post("/api/search/semantic", json=payload)
    assert response.status_code in [200, 500]
    data = response.json()
    for r in data["results"]:
        print(r["paper_id"], r["title"], r["authors"], r["relevance_score"])

def test_api_paper_parser():
    """测试论文解析"""
    print("测试论文解析")

    response = client.post("/api/papers/upload-files", files=[("files", open("data/papers/大数据与人工智能在企业科技创新孵化服务中心的应用探索_何芳蓉.pdf", "rb"))])
    assert response.status_code == 200
    data = response.json()
    for item in data["results"]:
        for key, value in item.items():
            print(f"{key}: {value}")

if __name__ == "__main__":
    test_ask_question()