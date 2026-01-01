# Core 模块重构完成

## 新的目录结构

```
src/core/
├── __init__.py              # 统一导出接口
├── models/                  # 数据模型
│   ├── __init__.py
│   └── models.py           # Paper, Figure, Table
│
├── parsing/                 # 解析相关
│   ├── __init__.py
│   ├── parser.py           # PDF 解析器
│   └── chunker.py          # 文本分块器
│
├── storage/                 # 存储相关
│   ├── __init__.py
│   ├── database.py         # PostgreSQL 数据库操作
│   └── vector_store.py     # 向量存储 (pgvector)
│
├── retrieval/               # 检索相关
│   ├── __init__.py
│   ├── bm25_retriever.py   # BM25 检索器
│   └── hybrid_retriever.py # 混合检索器
│
├── rag/                     # RAG 管道
│   ├── __init__.py
│   └── rag.py              # RAG 问答管道
│
└── services/                # 业务服务
    ├── __init__.py
    └── service.py          # 论文处理服务
```

## 导入方式

### 推荐方式（统一导入）
```python
from src.core import (
    Paper, PDFParser, Database, VectorDataBase,
    RAGPipeline, PaperService
)
```

### 子模块导入（如果需要）
```python
from src.core.models import Paper, Figure, Table
from src.core.parsing import PDFParser, PaperChunker
from src.core.storage import Database, VectorDataBase
from src.core.retrieval import BM25Retriever, HybridRetriever
from src.core.rag import RAGPipeline
from src.core.services import PaperService
```

## 已更新的文件

### Core 模块内部
- ✅ 所有子模块的 `__init__.py` 已创建
- ✅ 所有相对导入路径已更新
- ✅ 主 `__init__.py` 已更新，统一导出所有类

### API 路由
- ✅ `src/api/routers/qa.py`
- ✅ `src/api/routers/papers.py`
- ✅ `src/api/routers/search.py`

### 测试文件
- ✅ `tests/test_rag.py`
- ✅ `tests/test_chunker.py`
- ✅ `tests/test_parser.py`
- ✅ `tests/integration/test_pipeline.py`

### 脚本文件
- ✅ `scripts/init_db.py`
- ✅ `database_example.py`

## 优势

1. **清晰的职责划分**：每个子模块专注于特定功能
2. **易于维护**：相关代码集中在一起
3. **便于扩展**：新增功能时知道放在哪里
4. **符合单一职责原则**：每个模块只做一件事
5. **向后兼容**：通过 `__init__.py` 统一导出，外部代码无需修改

## 注意事项

- 所有导入路径已更新，但建议使用统一的 `from src.core import ...` 方式
- 如果遇到导入错误，检查是否正确安装了所有依赖
- 模块间的相对导入使用 `..` 表示上级目录

