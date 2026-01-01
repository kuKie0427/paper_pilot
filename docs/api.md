# API 文档

## 基础信息

- **Base URL**: `http://localhost:8000`
- **API 版本**: v0.1.0
- **文档地址**: http://localhost:8000/docs

## 认证

当前版本不需要认证，生产环境建议添加 API Key 认证。

## 论文管理 API

### 上传论文（文件路径）

```http
POST /api/papers/upload
Content-Type: application/json

{
  "file_path": "data/papers/example.pdf"
}
```

**响应**:
```json
{
  "paper_id": "abc123",
  "title": "论文标题",
  "authors": ["作者1", "作者2"],
  "abstract": "摘要内容",
  "page_count": 10,
  "language": "en",
  "figures_count": 5,
  "tables_count": 2
}
```

### 上传论文（文件上传）

```http
POST /api/papers/upload-file
Content-Type: multipart/form-data

file: <PDF文件>
```

### 获取论文列表

```http
GET /api/papers/?limit=100&offset=0
```

### 获取论文详情

```http
GET /api/papers/{paper_id}
```

### 删除论文

```http
DELETE /api/papers/{paper_id}
```

## 问答 API

### 提问

```http
POST /api/qa/ask
Content-Type: application/json

{
  "question": "这篇论文的主要贡献是什么？",
  "paper_ids": ["paper_id_1"],  // 可选，不提供则检索所有论文
  "retrieval_mode": "hybrid",   // hybrid/keyword_only/vector_only
  "k": 5                        // 检索文档数量
}
```

**响应**:
```json
{
  "answer": "答案内容...",
  "sources": [
    {
      "paper_id": "abc123",
      "title": "论文标题",
      "chunk_type": "abstract",
      "content_preview": "内容预览..."
    }
  ],
  "retrieved_docs": [...]
}
```

### 多论文问答

```http
POST /api/qa/ask-multi
Content-Type: application/json

{
  "question": "对比这两篇论文的方法",
  "paper_ids": ["paper_id_1", "paper_id_2"],
  "retrieval_mode": "hybrid",
  "k": 5
}
```

## 检索 API

### 语义检索

```http
POST /api/search/semantic
Content-Type: application/json

{
  "query": "machine learning",
  "k": 10,
  "retrieval_mode": "hybrid"
}
```

**响应**:
```json
{
  "results": [
    {
      "paper_id": "abc123",
      "title": "论文标题",
      "authors": ["作者1"],
      "relevance_score": 0.95
    }
  ],
  "total": 10
}
```

## 错误响应

```json
{
  "error": "错误信息",
  "detail": "详细错误信息"
}
```

常见错误码：
- `400`: 请求参数错误
- `404`: 资源不存在
- `500`: 服务器内部错误

