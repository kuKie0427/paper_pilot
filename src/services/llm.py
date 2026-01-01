"""
LLM 服务模块
提供统一的 LLM 接口和查询翻译功能
"""

from typing import Optional
from langchain.chat_models import init_chat_model
from configs.settings import LLMConfig
from src.utils.logger import logger


def get_chat_model(
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None
) -> init_chat_model:
    """
    获取配置的 LLM 实例
    
    Args:
        temperature: 温度参数，None 时使用配置默认值
        max_tokens: 最大 token 数，None 时使用配置默认值
        model: 模型名称，None 时使用配置默认值
        api_key: API 密钥，None 时使用配置默认值
        base_url: API 基础 URL，None 时使用配置默认值
    
    Returns:
        BaseChatModel: LLM 实例
    """
    config = LLMConfig()

    
    # 使用参数值或配置默认值
    final_temperature = temperature if temperature is not None else config.temperature
    final_max_tokens = max_tokens if max_tokens is not None else config.max_tokens
    final_model = model if model is not None else config.model
    final_api_key = api_key if api_key is not None else config.api_key
    final_base_url = base_url if base_url is not None else config.base_url
    
    # 验证 API key
    if not final_api_key:
        raise ValueError(
            "LLM API key 未设置。请设置环境变量 DEEPSEEK_API_KEY 或 LLM_API_KEY。"
        )
    
    # 根据 provider 创建对应的 LLM 实例
    
    return init_chat_model(
        model=final_model,
        api_key=final_api_key,
        base_url=final_base_url,
        temperature=final_temperature,
        max_tokens=final_max_tokens,
    )


def translate_query_to_english(query: str, llm: Optional[init_chat_model] = None) -> str:
    """
    将中文查询翻译为英文
    
    Args:
        query: 中文查询文本
        llm: LLM 实例，None 时自动创建
    
    Returns:
        str: 英文翻译结果
    """
    if llm is None:
        llm = get_chat_model(temperature=0)
    
    # 构建翻译提示
    prompt = f"""请将以下中文查询翻译为英文，只返回英文翻译结果，不要添加任何解释：

{query}

英文翻译："""
    
    try:
        response = llm.invoke(prompt)
        # 提取回复内容
        if hasattr(response, 'content'):
            translation = response.content.strip()
        else:
            translation = str(response).strip()
        
        # 如果翻译失败或返回空，返回原查询
        if not translation or len(translation) < 2:
            return query
        
        return translation
    except Exception as e:
        # 如果翻译失败，返回原查询
        logger.warning(f"翻译查询失败: {e}")
        return query

