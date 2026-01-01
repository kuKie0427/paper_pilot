# 分块策略设计文档

> Paper-Pilot 项目的文本分块策略分析与实现方案

## 1. 需求分析

### 1.1 数据类型分析

**论文特点：**
- 📄 长文档（通常 5-30 页）
- 🏗️ 有明确结构：标题、摘要、引言、方法、实验、结论、参考文献
- 📊 包含图表、公式、表格
- 🔢 有章节编号和层级关系
- 🌐 语言：中英双语

### 1.2 嵌入模型特性

**BAAI/bge-m3：**

| 特性 | 说明 |
|------|------|
| 最大长度 | 8192 tokens |
| 最佳区间 | 300-500 tokens |
| 训练数据 | 学术文本、网页、多语言语料 |
| 跨语言能力 | 支持中英跨语言检索 |

### 1.3 用户查询预期

**查询特点：**
- 通常是中文提问
- 长度：10-50 字
- 查询类型：
  - 概念性："什么是 Transformer 的自注意力机制？"
  - 方法性："这篇论文用什么方法解决XX问题？"
  - 比较性："这两篇论文的方法有什么区别？"

### 1.4 检索结果用途

**RAG 问答场景：**
- 需要足够上下文供 LLM 生成回答
- 分块不宜太小（缺乏上下文）
- 分块不宜太大（噪音过多）

---

## 2. 分块方案设计

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────┐
│                    分块策略                          │
├─────────────────────────────────────────────────────┤
│  第一层：按论文章节分割                              │
│    Abstract / Introduction / Method / ...           │
├─────────────────────────────────────────────────────┤
│  第二层：RecursiveCharacterTextSplitter             │
│    chunk_size: 512 tokens                          │
│    chunk_overlap: 50 tokens                        │
│    分隔符: ["\n\n", "\n", "。", ". ", " "]         │
├─────────────────────────────────────────────────────┤
│  元数据保留：                                        │
│    - paper_id / title / section / page_num         │
└─────────────────────────────────────────────────────┘
```

### 2.2 参数配置

| 参数 | 值 | 理由 |
|------|-----|------|
| **chunk_size** | 512 tokens (~300-400 中文字) | bge-m3 最佳效果区间 |
| **chunk_overlap** | 50 tokens | 保持上下文连贯性 |
| **分隔优先级** | 段落 > 句子 > 词 | 保持语义完整性 |

### 2.3 特殊内容处理

| 内容类型 | 处理方式 |
|----------|----------|
| **摘要 (Abstract)** | 独立保留，不分块 |
| **图表标题** | 与描述文字合并 |
| **参考文献** | 单独索引或跳过 |
| **公式** | 保留 LaTeX 格式，与上下文合并 |

---

## 3. 实现代码

### 3.1 基础分块器配置

```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

def create_text_splitter():
    """创建论文文本分块器"""
    return RecursiveCharacterTextSplitter(
        chunk_size=512,           # tokens
        chunk_overlap=50,
        separators=[
            "\n\n",               # 段落
            "\n",                 # 换行
            "。",                 # 中文句号
            ".",                  # 英文句号
            "；", ";",            # 分号
            "，", ",",            # 逗号
            " ",                  # 空格
            ""                    # 字符
        ],
        length_function=len,      # 可替换为 token 计数器
    )
```

### 3.2 论文结构感知分块

```python
from typing import List, Dict, Any

class PaperChunker:
    """论文结构感知分块器"""
    
    # 常见论文章节标题
    SECTION_PATTERNS = [
        r"^#{1,3}\s+",                    # Markdown 标题
        r"^\d+\.?\s+[A-Z]",               # 1. Introduction
        r"^(Abstract|Introduction|Method|Results|Discussion|Conclusion|References)",
        r"^(摘要|引言|方法|实验|结果|讨论|结论|参考文献)",
    ]
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = self._create_splitter()
    
    def _create_splitter(self) -> RecursiveCharacterTextSplitter:
        return RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", "。", ".", "；", ";", "，", ",", " ", ""],
        )
    
    def chunk_paper(self, text: str, metadata: Dict[str, Any] = None) -> List[Dict]:
        """
        对论文进行分块
        
        Args:
            text: 论文全文
            metadata: 论文元数据 (paper_id, title, etc.)
            
        Returns:
            分块列表，每个分块包含 content 和 metadata
        """
        # 1. 识别章节结构
        sections = self._split_by_sections(text)
        
        # 2. 对每个章节进行细分
        chunks = []
        for section in sections:
            section_chunks = self.text_splitter.split_text(section["content"])
            
            for i, chunk_content in enumerate(section_chunks):
                chunk = {
                    "content": chunk_content,
                    "metadata": {
                        **(metadata or {}),
                        "section": section["title"],
                        "chunk_index": i,
                    }
                }
                chunks.append(chunk)
        
        return chunks
    
    def _split_by_sections(self, text: str) -> List[Dict]:
        """按章节分割文本"""
        # 简化实现，实际应使用正则匹配章节标题
        return [{"title": "full_text", "content": text}]
```

### 3.3 Token 计数器（可选）

```python
from transformers import AutoTokenizer

class TokenCounter:
    """基于模型的 Token 计数器"""
    
    def __init__(self, model_name: str = "BAAI/bge-m3"):
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
    
    def count(self, text: str) -> int:
        return len(self.tokenizer.encode(text))


# 使用 Token 计数器的分块器
def create_token_aware_splitter(model_name: str = "BAAI/bge-m3"):
    """创建基于 Token 计数的分块器"""
    counter = TokenCounter(model_name)
    
    return RecursiveCharacterTextSplitter(
        chunk_size=512,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", ".", "；", ";", "，", ",", " ", ""],
        length_function=counter.count,
    )
```

---

## 4. 元数据设计

每个分块应包含以下元数据，用于检索时的过滤和结果展示：

```python
{
    "content": "分块文本内容...",
    "metadata": {
        # 论文级别
        "paper_id": "unique_paper_id",
        "title": "论文标题",
        "authors": ["作者1", "作者2"],
        "year": 2024,
        "source": "arXiv / IEEE / ACM",
        
        # 分块级别
        "section": "Introduction",
        "page_num": 3,
        "chunk_index": 0,
        
        # 语言
        "language": "en",  # en / zh
    }
}
```

---

## 5. 最佳实践

### 5.1 分块质量检查

- ✅ 确保每个分块语义完整
- ✅ 避免在句子中间截断
- ✅ 保留必要的上下文信息
- ✅ 元数据完整可追溯

### 5.2 性能优化

- 📦 批量处理多篇论文
- 💾 缓存已处理的分块结果
- 🔄 增量更新向量库

### 5.3 调优建议

| 场景 | chunk_size | chunk_overlap |
|------|------------|---------------|
| 精确匹配 | 256-384 | 30 |
| 平衡（推荐）| 512 | 50 |
| 长上下文 | 768-1024 | 100 |

---

## 6. 参考资料

- [LangChain Text Splitters](https://python.langchain.com/docs/modules/data_connection/document_transformers/)
- [BAAI/bge-m3 Model Card](https://huggingface.co/BAAI/bge-m3)
- [Chunking Strategies for RAG](https://www.pinecone.io/learn/chunking-strategies/)
