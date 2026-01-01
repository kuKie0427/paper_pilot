

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.retrieval.bm25_retriever import BM25Retriever
from src.core.storage.vector_store import VectorDataBase

def test():
    vector_db = VectorDataBase()
    bm25_retriever = BM25Retriever(vector_db)
    document_texts = bm25_retriever._get_document_texts()
    if document_texts[0].get('metadata'):
        print(document_texts[0].get('metadata'))
    else:
        print("No metadata")

if __name__ == "__main__":
    test()