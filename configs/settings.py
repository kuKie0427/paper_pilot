"""
配置文件
"""
import os
from dataclasses import dataclass, field
from typing import List, Set

from dotenv import load_dotenv
load_dotenv()

@dataclass
class PostgresConfig:
    """PostgreSQL 数据库配置"""
    host: str = os.getenv("PG_HOST", "localhost")
    port: int = int(os.getenv("PG_PORT", "5432"))
    user: str = os.getenv("PG_USER", "postgres")
    password: str = os.getenv("PG_PASSWORD", "postgres")
    db_name: str = os.getenv("PG_DB", "paper_pilot")
    
    @property
    def connection_string(self) -> str:
        """psycopg 标准连接字符串"""
        return f"host={self.host} port={self.port} dbname={self.db_name} user={self.user} password={self.password}"
    
    @property
    def sqlalchemy_url(self) -> str:
        """SQLAlchemy 格式连接字符串"""
        return f"postgresql+psycopg://{self.user}:{self.password}@{self.host}:{self.port}/{self.db_name}"


@dataclass
class EmbeddingConfig:
    """嵌入模型配置"""
    model: str = os.getenv("EMBEDDING_MODEL", "bge-m3:567m")
    base_url: str = os.getenv("EMBEDDING_BASE_URL", "http://localhost:11434")


@dataclass
class LLMConfig:
    """LLM 配置"""
    provider: str = os.getenv("LLM_PROVIDER", "")  
    model: str = os.getenv("LLM_MODEL", "")
    api_key: str = os.getenv("LLM_API_KEY", "")
    base_url: str = os.getenv("LLM_BASE_URL", "")
    temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "2000"))


@dataclass
class StopwordConfig:
    """停用词配置"""
    use_stopwords: bool = True
    
    @property
    def stopwords(self) -> Set[str]:
        """获取停用词集合"""
        try:
            import nltk
            try:
                nltk.data.find('corpora/stopwords')
            except LookupError:
                nltk.download('stopwords', quiet=True)
            
            from nltk.corpus import stopwords
            return set(stopwords.words('english'))
        except ImportError:
            # 如果没有 nltk，返回基础停用词列表
            return {
                'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
                'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
                'to', 'was', 'will', 'with', 'the', 'this', 'but', 'they', 'have',
                'had', 'what', 'said', 'each', 'which', 'their', 'time', 'if',
                'up', 'out', 'many', 'then', 'them', 'these', 'so', 'some', 'her',
                'would', 'make', 'like', 'into', 'him', 'has', 'two', 'more',
                'very', 'after', 'words', 'long', 'than', 'first', 'been', 'call',
                'who', 'oil', 'sit', 'now', 'find', 'down', 'day', 'did', 'get',
                'come', 'made', 'may', 'part'
            }

