# 架构设计文档

## 系统架构

### 整体架构

```
┌─────────────┐
│  Streamlit  │  前端界面
│    Frontend │
└──────┬──────┘
       │ HTTP
       ▼
┌─────────────┐
│   FastAPI   │  RESTful API
│    Server   │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│         核心业务层                    │
│  ┌──────────┐  ┌──────────┐        │
│  │ Paper    │  │   RAG    │        │
│  │ Service  │  │ Pipeline │        │
│  └────┬─────┘  └────┬─────┘        │
│       │             │               │
│       ▼             ▼               │
│  ┌──────────────────────┐          │
│  │  Hybrid Retriever    │          │
│  │  (BM25 + Vector)     │          │
│  └──────────────────────┘          │
└─────────────────────────────────────┘
       │                    │
       ▼                    ▼
┌─────────────┐    ┌─────────────┐
│ PostgreSQL  │    │  pgvector   │
│  (Metadata) │    │  (Vectors)  │
└─────────────┘    └─────────────┘
```

## 核心模块

### 1. PDF 解析模块 (`src/core/parser.py`)

- **功能**: 解析 PDF 文件，提取标题、摘要、正文、图片、表格
- **技术**: PyMuPDF, pdfplumber
- **输出**: `Paper` 对象

### 2. 文本分块模块 (`src/core/chunker.py`)

- **功能**: 将论文文本分割成适合向量化的块
- **策略**: RecursiveCharacterTextSplitter
- **特点**: 支持按章节、段落、句子分割

### 3. 向量存储模块 (`src/core/vector_store.py`)

- **功能**: 管理向量数据的存储和检索
- **技术**: PostgreSQL + pgvector
- **特点**: 支持元数据过滤、相似度搜索

### 4. 检索模块

#### BM25 检索器 (`src/core/bm25_retriever.py`)
- **功能**: 基于 BM25 算法的关键词检索
- **特点**: 支持停用词过滤、词形还原

#### 混合检索器 (`src/core/hybrid_retriever.py`)
- **功能**: 融合 BM25 和向量检索
- **流程**: 
  1. BM25 关键词召回
  2. 向量语义召回
  3. RRF 融合
  4. Cross-Encoder 重排

### 5. RAG 管道 (`src/core/rag.py`)

- **功能**: 整合检索和生成
- **流程**:
  1. 用户提问
  2. 混合检索相关文档
  3. 构建上下文
  4. LLM 生成答案
  5. 返回答案和来源

### 6. 论文服务 (`src/core/service.py`)

- **功能**: 统一管理论文处理流程
- **流程**: 解析 → 分块 → 向量化 → 存储

## 数据流

### 论文处理流程

```
PDF 文件
  ↓
PDFParser.parse()
  ↓
Paper 对象
  ↓
PaperChunker.chunk_paper()
  ↓
Chunks (List[Dict])
  ↓
转换为 Document 对象
  ↓
VectorDataBase.add_documents()
  ↓
存储到 pgvector
```

### 问答流程

```
用户问题
  ↓
RAGPipeline.ask()
  ↓
HybridRetriever.retrieve()
  ├─ BM25 检索
  ├─ 向量检索
  ├─ RRF 融合
  └─ Rerank 重排
  ↓
检索到的文档
  ↓
构建上下文
  ↓
LLM 生成答案
  ↓
返回答案和来源
```

## 技术选型

### 为什么选择 pgvector？

1. **生产级**: PostgreSQL 是成熟的关系型数据库
2. **统一存储**: 元数据和向量数据存储在同一数据库
3. **事务支持**: 支持 ACID 事务
4. **扩展性**: 支持复杂的查询和过滤

### 为什么使用混合检索？

1. **BM25**: 擅长精确关键词匹配
2. **向量检索**: 擅长语义相似度匹配
3. **融合**: 结合两者优势，提高检索质量
4. **重排**: 使用 Cross-Encoder 进行精确排序

## 性能优化

1. **批量处理**: 支持批量上传和处理论文
2. **异步处理**: API 支持异步处理（FastAPI）
3. **缓存**: 可以考虑添加 Redis 缓存
4. **索引**: PostgreSQL 和 pgvector 都支持索引优化

## 扩展性

### 水平扩展

- API 服务器可以水平扩展（无状态）
- PostgreSQL 可以使用主从复制
- 可以考虑使用消息队列处理批量任务

### 功能扩展

- 支持更多 LLM 提供商
- 支持更多嵌入模型
- 添加用户认证和权限管理
- 添加论文推荐功能

