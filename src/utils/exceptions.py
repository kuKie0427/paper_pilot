"""
异常处理模块
"""


class PaperPilotException(Exception):
    """基础异常类"""
    pass


class PaperNotFoundError(PaperPilotException):
    """论文不存在异常"""
    pass


class PDFParseError(PaperPilotException):
    """PDF 解析异常"""
    pass


class VectorStoreError(PaperPilotException):
    """向量存储异常"""
    pass


class RetrievalError(PaperPilotException):
    """检索异常"""
    pass


class LLMError(PaperPilotException):
    """LLM 调用异常"""
    pass


class LLMAuthenticationError(LLMError):
    """LLM 认证异常"""
    pass


def check_llm_auth_error(error_msg: str) -> bool:
    """
    检查错误消息是否为 LLM 认证错误
    
    Args:
        error_msg: 错误消息字符串
    
    Returns:
        是否为认证错误
    """
    auth_keywords = [
        "authentication",
        "governor",
        "401",
        "403",
        "unauthorized",
        "forbidden",
        "api key",
        "api_key",
    ]
    
    error_lower = error_msg.lower()
    return any(keyword in error_lower for keyword in auth_keywords)


def raise_if_llm_auth_error(error: Exception, context: str = "LLM 服务"):
    """
    检查异常是否为 LLM 认证错误，如果是则抛出 LLMAuthenticationError
    
    Args:
        error: 原始异常
        context: 错误上下文描述
    
    Raises:
        LLMAuthenticationError: 如果是认证错误
    """
    error_msg = str(error)
    if check_llm_auth_error(error_msg):
        raise LLMAuthenticationError(
            f"{context}认证失败: {error_msg}。"
            "请检查 LLM_API_KEY 或 DEEPSEEK_API_KEY 环境变量是否正确设置。"
        ) from error

