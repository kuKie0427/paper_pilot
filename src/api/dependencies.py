"""
API 依赖注入模块
统一管理服务实例的创建和依赖注入
"""

from functools import lru_cache
from ..core import Database, VectorDataBase, PaperService, RAGPipeline, HybridRetriever
from ..core.agent import create_agent_graph
from langchain.chat_models import init_chat_model
import os
from configs.settings import LLMConfig


# 使用 lru_cache 实现单例模式
@lru_cache()
def get_database() -> Database:
    """获取数据库实例"""
    return Database()


@lru_cache()
def get_vector_db() -> VectorDataBase:
    """获取向量数据库实例"""
    return VectorDataBase()


@lru_cache()
def get_hybrid_retriever() -> HybridRetriever:
    """获取混合检索器实例"""
    vector_db = get_vector_db()
    return HybridRetriever(vector_db=vector_db)

@lru_cache()
def get_paper_service() -> PaperService:
    """获取论文服务实例"""
    db = get_database()
    vector_db = get_vector_db()
    hybrid_retriever = get_hybrid_retriever()
    return PaperService(db=db, vector_db=vector_db, retriever=hybrid_retriever)


@lru_cache()
def get_rag_pipeline() -> RAGPipeline:
    """获取 RAG 管道实例"""
    vector_db = get_vector_db()
    return RAGPipeline(vector_db=vector_db)


@lru_cache()
def get_llm():
    """获取 LLM 实例"""
    provider = LLMConfig.provider
    model = LLMConfig.model
    api_key = LLMConfig.api_key
    base_url = LLMConfig.base_url
    temperature = LLMConfig.temperature
    
    params = {
        "model": model,
        "model_provider": provider,
        "temperature": temperature,
    }
    
    if api_key:
        params["api_key"] = api_key
    if base_url:
        params["base_url"] = base_url
    
    return init_chat_model(**params)


@lru_cache()
def get_agent_graph() -> any:
    """获取 Agent 编排图实例"""
    llm = get_llm()
    paper_service = get_paper_service()
    rag_pipeline = get_rag_pipeline()
    
    return create_agent_graph(llm, paper_service, rag_pipeline)


def clear_all_caches():
    """清除所有缓存的服务实例"""
    get_database.cache_clear()
    get_vector_db.cache_clear()
    get_hybrid_retriever.cache_clear()
    get_paper_service.cache_clear()
    get_rag_pipeline.cache_clear()
    get_llm.cache_clear()
    get_agent_graph.cache_clear()
