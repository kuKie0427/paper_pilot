# 📚 Paper-Pilot

> 智能论文阅读助手 - 帮助科研新手快速理解、检索、对比学术论文的AI助手

## ✨ 功能特性

- 📄 **论文解析** - 自动解析PDF论文，提取标题、摘要、图片、表格
- 💬 **智能问答** - 基于RAG的论文内容问答，支持单篇和多篇论文
- 🔍 **语义检索** - 混合检索（BM25 + 向量 + Rerank），支持中英跨语言检索
- 🎨 **现代化界面** - Streamlit 多页面交互界面
- 🔌 **RESTful API** - FastAPI 提供完整的 API 接口

## 🚀 快速开始

### 1. 环境准备

```bash
# Python 3.13+
python --version

# 克隆项目
git clone <repository-url>
cd paper-pilot

# 使用设置脚本（推荐）
bash scripts/setup.sh

# 或手动安装
pip install -e .

# 开发环境（含测试工具）
pip install -e ".[dev]"
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的配置
vim .env
```

必需的配置项：
- `PG_HOST`, `PG_PORT`, `PG_USER`, `PG_PASSWORD`, `PG_DB` - PostgreSQL 数据库配置
- `DEEPSEEK_API_KEY` - DeepSeek API 密钥（或其他 LLM 提供商）
- `EMBEDDING_MODEL`, `EMBEDDING_BASE_URL` - 嵌入模型配置（Ollama）

### 3. 初始化数据库

```bash
# 方式 1: 使用原始 SQL（推荐用于快速开始）
python scripts/init_db.py

# 方式 2: 使用 SQLAlchemy 初始化脚本（推荐用于生产环境）
python scripts/sqlalchemy_init.py
```

### 4. 运行应用

```bash
# 启动 FastAPI 后端（端口 8000）
python main.py

# 或使用 uvicorn
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# 启动 Streamlit 前端（端口 8501）
streamlit run frontend/app.py
```

访问：
- API 文档: http://localhost:8000/docs
- Streamlit 界面: http://localhost:8501

## 📁 项目结构

```
paper-pilot/
├── src/
│   ├── core/              # 核心业务逻辑
│   │   ├── models/        # 数据模型
│   │   ├── parsing/       # 解析模块（PDFParser, PaperChunker）
│   │   ├── storage/       # 存储模块
│   │   │   ├── database.py # PostgreSQL 数据库操作
│   │   │   ├── vector_store.py # 向量存储（pgvector）
│   │   │   └── orm/       # SQLAlchemy ORM
│   │   │       ├── sqlalchemy_models.py # SQLAlchemy 模型
│   │   │       └── database.py # SQLAlchemyDatabase
│   │   ├── retrieval/     # 检索模块（BM25, Hybrid）
│   │   ├── rag/           # RAG 管道
│   │   └── services/      # 业务服务（PaperService）
│   ├── api/               # API 接口
│   │   ├── main.py        # FastAPI 主应用
│   │   ├── routers/       # API 路由
│   │   │   ├── papers.py # 论文管理
│   │   │   ├── qa.py     # 问答接口
│   │   │   └── search.py # 检索接口
│   │   └── schemas.py    # API 数据模型
│   ├── services/          # 服务模块
│   │   └── llm.py        # LLM 服务
│   └── utils/             # 工具函数
│       ├── logger.py      # 日志系统
│       ├── exceptions.py  # 异常处理
│       └── helpers.py     # 辅助函数
├── frontend/              # Streamlit 前端
│   ├── app.py            # 主应用
│   └── pages/            # 页面模块
│       ├── papers_page.py # 论文管理
│       ├── qa_page.py    # 智能问答
│       └── search_page.py # 语义检索
├── configs/               # 配置文件
│   └── settings.py       # 配置管理
├── scripts/               # 脚本
│   ├── init_db.py        # 数据库初始化
│   └── setup.sh          # 环境设置
├── tests/                 # 测试代码
│   ├── test_parser.py    # 解析器测试
│   ├── test_rag.py       # RAG 测试
│   ├── test_api.py      # API 测试
│   └── integration/      # 集成测试
├── data/                  # 数据存储
│   ├── papers/           # PDF 文件
│   ├── figures/          # 提取的图片
│   ├── tables/           # 提取的表格
│   └── vectordb/         # 向量数据库
├── main.py               # 主入口文件
├── pyproject.toml        # 项目配置
└── README.md             # 项目文档
```

## 🛠️ 技术栈

### 后端
- **框架**: LangChain, FastAPI
- **ORM**: SQLAlchemy 2.0 异步 ORM（推荐）
- **向量数据库**: PostgreSQL + pgvector
- **嵌入模型**: BAAI/bge-m3 (通过 Ollama)
- **检索**: BM25 + 向量检索 + Cross-Encoder Rerank + RRF 融合
- **LLM**: DeepSeek / OpenAI（可配置）
- **PDF解析**: PyMuPDF, pdfplumber
- **数据库**: PostgreSQL

### 前端
- **框架**: Streamlit
- **UI组件**: Streamlit 原生组件

### 开发工具
- **测试**: pytest, pytest-cov
- **代码格式化**: black, ruff
- **类型检查**: mypy

## 📖 API 文档

### 论文管理

- `POST /api/papers/upload` - 上传并解析 PDF（通过文件路径）
- `POST /api/papers/upload-file` - 上传并解析 PDF（通过文件上传）
- `GET /api/papers/` - 获取论文列表
- `GET /api/papers/{paper_id}` - 获取论文详情
- `DELETE /api/papers/{paper_id}` - 删除论文

### 智能问答

- `POST /api/qa/ask` - 单篇或多篇论文问答
- `POST /api/qa/ask-multi` - 多篇论文问答
- `GET /api/qa/history` - 获取问答历史

### 检索

- `POST /api/search/semantic` - 语义检索

详细 API 文档请访问: http://localhost:8000/docs

## 🏗️ 架构设计

### 检索架构

项目采用混合检索架构，结合多种检索技术：

1. **关键词检索 (BM25)**: 基于词频和文档长度的统计检索
2. **向量检索**: 使用嵌入模型进行语义匹配
3. **融合 (RRF)**: 使用 Reciprocal Rank Fusion 融合两种检索结果
4. **重排 (Rerank)**: 使用 Cross-Encoder 对融合结果进行精确排序

### 数据流程

1. **论文上传** → PDF 解析 → 文本分块 → 向量化 → 存储
2. **用户提问** → 混合检索 → 上下文构建 → LLM 生成答案

## 🧪 测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_rag.py

# 运行测试并生成覆盖率报告
pytest --cov=src --cov-report=html
```

## 📝 开发计划

- [x] 项目初始化
- [x] PDF解析模块
- [x] 向量化存储（pgvector）
- [x] BM25 和混合检索器
- [x] RAG问答Pipeline
- [x] FastAPI 后端
- [x] Streamlit 前端
- [ ] 阅读笔记生成
- [ ] 性能优化
- [ ] 部署配置

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 License

MIT
