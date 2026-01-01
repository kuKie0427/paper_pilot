# Paper-Pilot AI 编码指南

## 核心编码规范

> **必须（MUST）遵循高内聚低耦合的软件编程规范**

- **高内聚**：每个模块/类/函数只负责单一职责，相关功能集中在一起
- **低耦合**：模块间通过清晰的接口通信，避免直接依赖内部实现
- **依赖注入**：优先通过构造函数或参数传递依赖，而非硬编码实例化
- **接口隔离**：使用抽象基类（ABC）定义接口，便于替换实现（如切换LLM提供商）

```python
# ✅ 正确示例：高内聚低耦合
class PDFParser(ABC):
    @abstractmethod
    def parse(self, file_path: str) -> Document: ...

class PyMuPDFParser(PDFParser):
    def parse(self, file_path: str) -> Document: ...

class RAGPipeline:
    def __init__(self, parser: PDFParser, embedder: Embedder, llm: BaseLLM):
        self.parser = parser  # 依赖注入，不硬编码具体实现
```

```python
# ❌ 错误示例：紧耦合
class RAGPipeline:
    def __init__(self):
        self.parser = PyMuPDFParser()  # 硬编码依赖，难以替换
```

> **不要使用emoji符号**

## 项目概述

Paper-Pilot 是一个基于 RAG (检索增强生成) 的智能论文阅读助手，帮助科研新手快速理解和检索学术论文。核心技术栈：**LangChain + ChromaDB + FastAPI/Streamlit**。

## 架构原则

### 分层结构
- `src/core/` - 核心业务逻辑（PDF解析、RAG Pipeline、向量化）
- `src/api/` - FastAPI REST接口
- `src/utils/` - 通用工具函数（日志、配置加载）
- `frontend/` - Streamlit 用户界面
- `data/papers/` - PDF论文存储
- `data/vectordb/` - ChromaDB 持久化向量数据库

### 关键设计决策
- **配置管理**: 所有配置通过 `.env` 文件管理（参考 `.env.example`），使用 `python-dotenv` + `pydantic-settings` 加载
- **双前端架构**: 支持 FastAPI (API服务) 和 Streamlit (交互界面) 两种运行模式
- **向量存储**: ChromaDB 本地持久化在 `./data/vectordb`，collection名称通过环境变量 `CHROMA_COLLECTION_NAME` 配置

## 开发工作流

### 环境设置
```bash
# 安装开发依赖
pip install -e ".[dev]"

# 配置API密钥（必须）
cp .env.example .env
# 编辑 .env 填入 OPENAI_API_KEY 等
```

### 运行应用
```bash
# Streamlit前端
streamlit run frontend/app.py

# FastAPI后端（当main.py存在时）
python main.py
```

### 测试与代码质量
```bash
# 运行测试（带覆盖率）
pytest  # 配置在 pyproject.toml [tool.pytest.ini_options]

# 代码格式化
black src/ tests/ frontend/

# 代码检查
ruff check src/ tests/ frontend/

# 类型检查
mypy src/
```

## 项目特定约定

### 中文优先
- 日志、注释、文档字符串优先使用中文
- 配置项描述使用中文（见 `.env.example`）
- 变量/函数名使用英文，但避免生僻缩写

### RAG 参数配置
在 `.env` 中调整关键参数：
- `CHUNK_SIZE=500` / `CHUNK_OVERLAP=50` - 文本分块参数
- `TOP_K=5` / `SIMILARITY_THRESHOLD=0.7` - 检索参数
- `TEMPERATURE=0.7` / `MAX_TOKENS=1000` - LLM生成参数

### LLM 提供商配置

**主要使用 DeepSeek**（性价比高，中文效果好）：
```python
# LangChain 集成示例
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com"),
    temperature=0.7,
)
```

**DeepSeek 模型选择**：
- `deepseek-chat` - 通用对话（推荐用于RAG问答）
- `deepseek-coder` - 代码相关任务
- `deepseek-reasoner` - 复杂推理任务

**Embedding 方案**（DeepSeek暂无Embedding API）：
```python
# 使用开源BGE模型（推荐，免费）
from langchain_community.embeddings import HuggingFaceBgeEmbeddings

embeddings = HuggingFaceBgeEmbeddings(
    model_name="BAAI/bge-small-zh-v1.5",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)
```

**备选LLM提供商**（通过环境变量切换）：
- OpenAI: `OPENAI_API_KEY` + `OPENAI_MODEL`
- 阿里通义千问: `DASHSCOPE_API_KEY` + `QWEN_MODEL`
- 智谱GLM: `ZHIPUAI_API_KEY` + `GLM_MODEL`

### PDF解析策略
- 主解析器: `PyMuPDF` (高性能，优先用于文本提取)
- 备用解析器: `pdfplumber` (用于表格/复杂布局)
- 存储路径: `data/papers/*.pdf`（gitignore已排除）

### 依赖管理
- 使用 `pyproject.toml` 的 `[project.dependencies]` 管理生产依赖
- `[project.optional-dependencies.dev]` 管理开发工具
- 安装: `pip install -e .` 或 `pip install -e ".[dev]"`

## 当前开发状态

项目处于早期阶段，以下模块**尚未实现**：
- `src/core/parser.py` 为空（PDF解析待开发）
- `src/api/` 为空（FastAPI路由待开发）
- `src/utils/` 为空（工具函数待开发）
- `frontend/` 为空（Streamlit界面待开发）
- `tests/` 为空（测试用例待开发）

**优先级任务**（见 README.md）:
1. PDF解析模块（`src/core/parser.py`）
2. 向量化存储（`src/core/vectorstore.py`）
3. RAG问答Pipeline（`src/core/rag.py`）
4. Streamlit前端（`frontend/app.py`）

## 关键集成点

### LangChain Pipeline
典型RAG流程（待实现示例）：
```python
# 1. 加载文档 → 2. 分块 → 3. Embedding → 4. 存储到ChromaDB
# 5. 用户提问 → 6. 检索相关chunks → 7. LLM生成答案
```

### ChromaDB组织策略

**推荐方案：单Collection + Metadata过滤**
```python
# 所有论文存储在统一collection中，通过metadata区分
collection = client.get_or_create_collection(
    name="papers",  # 来自 CHROMA_COLLECTION_NAME
    metadata={"description": "所有论文的统一向量库"}
)

# 添加论文chunk时携带metadata
collection.add(
    documents=["chunk内容..."],
    metadatas=[{
        "paper_id": "arxiv_2301.12345",  # 论文唯一标识
        "title": "论文标题",
        "authors": "作者列表",
        "year": 2023,
        "section": "Introduction",  # 章节信息
        "page": 1,
        "chunk_index": 0
    }],
    ids=["arxiv_2301.12345_chunk_0"]
)

# 检索时通过where过滤特定论文
results = collection.query(
    query_texts=["用户问题"],
    n_results=5,
    where={"paper_id": "arxiv_2301.12345"}  # 限定单篇论文
    # 或 where={"year": {"$gte": 2020}}  # 跨论文检索
)
```

**优点**：
- ✅ 支持跨论文检索（对比分析、综述生成）
- ✅ 统一的Embedding空间便于相似度对比
- ✅ 简化管理（无需动态创建/删除collection）
- ✅ Metadata灵活扩展（标签、领域、引用关系等）

**替代方案：多Collection隔离**
```python
# 每篇论文独立collection
collection_name = f"paper_{paper_id}"
collection = client.get_or_create_collection(name=collection_name)
```
**适用场景**：
- 论文数量极大（>10万篇）时分片管理
- 需要完全隔离的权限控制
- 不同论文使用不同Embedding模型

**实现建议**：
- 持久化目录: `CHROMA_PERSIST_DIR` (.env中配置)
- Embedding模型: 默认 `text-embedding-ada-002`，可替换为 `BAAI/bge-small-zh-v1.5`
- `paper_id` 生成规则: `arxiv_<id>` | `doi_<doi>` | `local_<hash>`
- 必需metadata字段: `paper_id`, `title`, `chunk_index`
- 可选metadata: `authors`, `year`, `section`, `page`, `keywords`

## 避免的陷阱

- **不要硬编码API密钥** - 一律从环境变量读取
- **不要提交PDF文件/向量数据库** - 已在 `.gitignore` 排除
- **日志文件路径** - 使用 `.env` 中的 `LOG_FILE` 配置，不硬编码
- **测试覆盖率** - pytest配置要求测试覆盖 `src/` 目录（见 `pyproject.toml`）
