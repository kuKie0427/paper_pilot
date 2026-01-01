"""
Text Chunking Module - 文本分块模块
"""

from typing import List, Dict, Any, Optional
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.utils.helpers import clean_text
from ..models import Paper
from src.utils.logger import logger


class PaperChunker:
    """论文分块器"""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50, use_token_counter: bool = False):
        """
        初始化分块器
        
        Args:
            chunk_size: 分块大小（tokens 或字符数）
            chunk_overlap: 分块重叠大小
            use_token_counter: 是否使用 token 计数器
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.use_token_counter = use_token_counter
        
        # 创建分块器
        self.text_splitter = self._create_splitter()
    
    def _create_splitter(self) -> RecursiveCharacterTextSplitter:
        """创建文本分块器"""
        # 分隔符优先级：段落 > 换行 > 句子 > 词
        separators = [
            "\n\n",     # 段落
            "\n",       # 换行
            "。",       # 中文句号
            ".",        # 英文句号
            "；", ";",  # 分号
            "，", ",",  # 逗号
            " ",        # 空格
            ""          # 字符
        ]
        
        # 长度计算函数
        length_function = len
        if self.use_token_counter:
            try:
                counter = TokenCounter()
                length_function = counter.count
            except ImportError:
                logger.warning("transformers 未安装，使用字符计数")
        
        return RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=separators,
            length_function=length_function,
        )
    
    def chunk_paper(self, paper: Paper) -> List[Dict[str, Any]]:
        """
        对论文进行分块
        
        Args:
            paper: Paper 对象
            
        Returns:
            分块列表，每个分块包含 content 和 metadata
        """
        chunks = []
        
        # 1. 标题单独保留
        if paper.title:
            chunks.append({
                "content": paper.title,
                "metadata": {
                    "paper_id": paper.paper_id,
                    "title": paper.title,
                    "authors": paper.authors,
                    "language": paper.language,
                    "chunk_type": "title",
                    "chunk_index": 0,
                }
            })

        # 2. 摘要单独保留
        if paper.abstract:
            chunks.append({
                "content": paper.abstract,
                "metadata": {
                    "paper_id": paper.paper_id,
                    "title": paper.title,
                    "authors": paper.authors,
                    "language": paper.language,
                    "chunk_type": "abstract",
                    "chunk_index": 0,
                }
            })
        
        # 3. 全文分块
        if paper.full_text:
            if paper.title:
                # 去掉标题部分，避免重复
                full_text = paper.full_text.replace(paper.title, "", 1).strip()
            if paper.abstract:
                # 去掉摘要部分，避免重复
                full_text = full_text.replace(paper.abstract, "", 1).strip()
            full_text_chunks = self.text_splitter.split_text(full_text)
            
            for i, chunk_content in enumerate(full_text_chunks):
                chunk = {
                    "content": chunk_content,
                    "metadata": {
                        "paper_id": paper.paper_id,
                        "title": paper.title,
                        "authors": paper.authors,
                        "language": paper.language,
                        "chunk_type": "full_text",
                        "chunk_index": i,
                    }
                }
                chunks.append(chunk)
        
        # 3. 图片描述
        for i, figure in enumerate(paper.figures):
            if figure.description:
                description = clean_text(figure.description)
                chunks.append({
                    "content": f"图片描述:{description}",
                    "metadata": {
                        "paper_id": paper.paper_id,
                        "title": paper.title,
                        "authors": paper.authors,
                        "language": paper.language,
                        "chunk_type": "figure",
                        "chunk_index": i,
                        "page": figure.page,
                    }
                })
        
        # 4. 表格内容
        for i, table in enumerate(paper.tables):
            table_text = f"表格: {table.title}\n{table.content_markdown}"
            chunks.append({
                "content": table_text,
                "metadata": {
                    "paper_id": paper.paper_id,
                    "title": paper.title,
                    "authors": paper.authors,
                    "language": paper.language,
                    "chunk_type": "table",
                    "chunk_index": i,
                    "page": table.page,
                }
            })
        
        return chunks
    
    def chunk_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        对纯文本进行分块
        
        Args:
            text: 文本内容
            metadata: 元数据
            
        Returns:
            分块列表
        """
        chunks = []
        text_chunks = self.text_splitter.split_text(text)
        
        base_metadata = metadata or {}
        
        for i, chunk_content in enumerate(text_chunks):
            chunk = {
                "content": chunk_content,
                "metadata": {
                    **base_metadata,
                    "chunk_index": i,
                }
            }
            chunks.append(chunk)
        
        return chunks


class TokenCounter:
    """基于模型的 Token 计数器"""
    
    def __init__(self, model_name: str = "BAAI/bge-m3"):
        """
        初始化 Token 计数器
        
        Args:
            model_name: 模型名称
        """
        try:
            from transformers import AutoTokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        except ImportError:
            raise ImportError(
                "需要安装 transformers: pip install transformers"
            )
    
    def count(self, text: str) -> int:
        """
        计算文本的 token 数量
        
        Args:
            text: 文本内容
            
        Returns:
            token 数量
        """
        return len(self.tokenizer.encode(text))


def create_simple_chunker(chunk_size: int = 512, chunk_overlap: int = 50) -> PaperChunker:
    """
    创建简单分块器
    
    Args:
        chunk_size: 分块大小
        chunk_overlap: 重叠大小
        
    Returns:
        PaperChunker 实例
    """
    return PaperChunker(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        use_token_counter=False
    )


def create_token_aware_chunker(
    chunk_size: int = 512, 
    chunk_overlap: int = 50,
    model_name: str = "BAAI/bge-m3"
) -> PaperChunker:
    """
    创建基于 Token 计数的分块器
    
    Args:
        chunk_size: 分块大小（tokens）
        chunk_overlap: 重叠大小（tokens）
        model_name: 模型名称
        
    Returns:
        PaperChunker 实例
    """
    return PaperChunker(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        use_token_counter=True
    )
