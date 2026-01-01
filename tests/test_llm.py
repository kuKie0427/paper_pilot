"""
LLM 服务测试
"""

import pytest
import sys
from pathlib import Path
import os

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.llm import get_chat_model


def test_get_chat_model():
    """测试 get_chat_model 函数"""
    try:
        model = get_chat_model()
        print(model)
    except Exception as e:
        print(f"测试失败: {e}")

if __name__ == "__main__":
    test_get_chat_model()