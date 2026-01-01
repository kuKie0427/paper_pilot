"""
辅助工具函数
"""

from pathlib import Path
from typing import List, Optional, Union
import re
import json


def ensure_dir(path: str) -> Path:
    """
    确保目录存在
    
    Args:
        path: 目录路径
    
    Returns:
        Path 对象
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def clean_text(text: str) -> str:
    """
    清理文本
    
    Args:
        text: 原始文本
    
    Returns:
        清理后的文本
    """
    if not text:
        return ""
    
    # 移除NUL字符
    text = text.replace('\x00', '')
    # 移除空行
    text = re.sub(r'\n{2,}', '\n', text)
    # 移除前后空白
    text = text.strip()
    return text


def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    """
    截断文本
    
    Args:
        text: 原始文本
        max_length: 最大长度
        suffix: 后缀
    
    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小
    
    Args:
        size_bytes: 字节数
    
    Returns:
        格式化后的字符串
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


def get_file_extension(file_path: str) -> str:
    """
    获取文件扩展名
    
    Args:
        file_path: 文件路径
    
    Returns:
        扩展名（不含点）
    """
    return Path(file_path).suffix.lstrip('.').lower()


def is_pdf_file(file_path: str) -> bool:
    """
    检查是否为 PDF 文件
    
    Args:
        file_path: 文件路径
    
    Returns:
        是否为 PDF
    """
    return get_file_extension(file_path) == 'pdf'


def parse_authors(authors: Union[str, List[str], None]) -> List[str]:
    """
    解析作者字段，统一转换为列表格式
    
    Args:
        authors: 作者数据，可能是字符串、列表或 None
    
    Returns:
        作者列表
    """
    if authors is None:
        return []
    
    if isinstance(authors, list):
        return authors
    
    if isinstance(authors, str):
        # 尝试解析 JSON 字符串
        try:
            parsed = json.loads(authors)
            if isinstance(parsed, list):
                return parsed
        except (json.JSONDecodeError, TypeError):
            pass
        
        # 如果不是 JSON，返回空列表
        return []
    
    return []


def detect_language(text: str) -> str:
    """
    检测文本语言
    
    Args:
        text: 文本内容
    
    Returns:
        语言代码 ('zh' 或 'en')
    """
    if not text:
        return "en"
    
    # 计算中文字符比例
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    total_chars = len(text)
    
    if total_chars > 0 and chinese_chars / total_chars > 0.3:
        return "zh"
    return "en"


def is_chinese(text: str) -> bool:
    """
    简单检测文本是否包含中文
    
    Args:
        text: 文本内容
    
    Returns:
        是否包含中文
    """
    return any('\u4e00' <= char <= '\u9fff' for char in text)

