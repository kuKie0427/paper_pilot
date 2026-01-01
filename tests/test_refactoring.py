"""
测试重构后的代码
验证所有重构是否成功且功能正常
"""

import sys
sys.path.insert(0, '/Users/lanf/pra/learn/forwork/agent/paper-pilot')

def test_imports():
    """测试所有模块是否能正常导入"""
    print("测试导入...")
    
    # 测试 dependencies
    try:
        from src.api.dependencies import (
            get_database, 
            get_vector_db, 
            get_paper_service, 
            get_rag_pipeline
        )
        print("✓ dependencies 导入成功")
    except Exception as e:
        print(f"✗ dependencies 导入失败: {e}")
        return False
    
    # 测试 exceptions
    try:
        from src.utils.exceptions import (
            LLMAuthenticationError,
            check_llm_auth_error,
            raise_if_llm_auth_error
        )
        print("✓ exceptions 导入成功")
    except Exception as e:
        print(f"✗ exceptions 导入失败: {e}")
        return False
    
    # 测试 helpers
    try:
        from src.utils.helpers import (
            parse_authors,
            detect_language,
            is_chinese
        )
        print("✓ helpers 导入成功")
    except Exception as e:
        print(f"✗ helpers 导入失败: {e}")
        return False
    
    # 测试 storage
    try:
        from src.core.storage import (
            VectorDataBase,
            DocumentRepository,
            Database
        )
        print("✓ storage 导入成功")
    except Exception as e:
        print(f"✗ storage 导入失败: {e}")
        return False
    
    # 测试 retrieval
    try:
        from src.core.retrieval import (
            BM25Retriever,
            HybridRetriever
        )
        print("✓ retrieval 导入成功")
    except Exception as e:
        print(f"✗ retrieval 导入失败: {e}")
        return False
    
    return True


def test_helper_functions():
    """测试辅助函数"""
    print("\n测试辅助函数...")
    from src.utils.helpers import parse_authors, detect_language, is_chinese
    
    # 测试 parse_authors
    assert parse_authors(None) == []
    assert parse_authors([]) == []
    assert parse_authors(["author1", "author2"]) == ["author1", "author2"]
    assert parse_authors('["author1", "author2"]') == ["author1", "author2"]
    print("✓ parse_authors 测试通过")
    
    # 测试 detect_language
    assert detect_language("This is English") == "en"
    assert detect_language("这是中文") == "zh"
    print("✓ detect_language 测试通过")
    
    # 测试 is_chinese
    assert is_chinese("中文") == True
    assert is_chinese("English") == False
    print("✓ is_chinese 测试通过")
    
    return True


def test_exception_functions():
    """测试异常处理函数"""
    print("\n测试异常处理...")
    from src.utils.exceptions import check_llm_auth_error
    
    # 测试认证错误检测
    assert check_llm_auth_error("401 Unauthorized") == True
    assert check_llm_auth_error("Authentication failed") == True
    assert check_llm_auth_error("Normal error") == False
    print("✓ check_llm_auth_error 测试通过")
    
    return True


def test_document_repository():
    """测试 DocumentRepository"""
    print("\n测试 DocumentRepository...")
    try:
        from src.core.storage import DocumentRepository
        from configs.settings import PostgresConfig
        
        # 创建实例（不执行实际数据库操作）
        repo = DocumentRepository()
        assert repo is not None
        assert hasattr(repo, 'get_connection')
        assert hasattr(repo, 'get_document_by_text')
        assert hasattr(repo, 'check_document_exists')
        assert hasattr(repo, 'get_document_count')
        assert hasattr(repo, 'get_all_documents')
        print("✓ DocumentRepository 结构正确")
        return True
    except Exception as e:
        print(f"✗ DocumentRepository 测试失败: {e}")
        return False


def test_vector_database():
    """测试 VectorDataBase"""
    print("\n测试 VectorDataBase...")
    try:
        from src.core.storage import VectorDataBase
        
        # 创建实例（不执行实际数据库操作）
        # 注意：这会尝试连接数据库，如果数据库不可用会失败
        # 但至少可以验证类结构正确
        print("  注意：跳过实例化测试（需要数据库连接）")
        print("✓ VectorDataBase 导入成功")
        return True
    except Exception as e:
        print(f"✗ VectorDataBase 测试失败: {e}")
        return False


def test_bm25_retriever():
    """测试 BM25Retriever"""
    print("\n测试 BM25Retriever...")
    try:
        from src.core.retrieval import BM25Retriever
        
        # 验证类结构
        assert hasattr(BM25Retriever, '__init__')
        assert hasattr(BM25Retriever, 'retrieve')
        assert hasattr(BM25Retriever, 'refresh')
        assert hasattr(BM25Retriever, '_ensure_index')
        assert hasattr(BM25Retriever, '_build_index')
        assert hasattr(BM25Retriever, '_get_document_count')
        print("✓ BM25Retriever 结构正确")
        return True
    except Exception as e:
        print(f"✗ BM25Retriever 测试失败: {e}")
        return False


def test_hybrid_retriever():
    """测试 HybridRetriever"""
    print("\n测试 HybridRetriever...")
    try:
        from src.core.retrieval import HybridRetriever
        
        # 验证类结构
        assert hasattr(HybridRetriever, '__init__')
        assert hasattr(HybridRetriever, 'retrieve')
        assert hasattr(HybridRetriever, 'refresh_bm25')
        assert hasattr(HybridRetriever, 'translate_query')
        print("✓ HybridRetriever 结构正确")
        return True
    except Exception as e:
        print(f"✗ HybridRetriever 测试失败: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("重构验证测试")
    print("=" * 60)
    
    all_passed = True
    
    # 运行测试
    all_passed &= test_imports()
    all_passed &= test_helper_functions()
    all_passed &= test_exception_functions()
    all_passed &= test_document_repository()
    all_passed &= test_vector_database()
    all_passed &= test_bm25_retriever()
    all_passed &= test_hybrid_retriever()
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有测试通过！")
        print("=" * 60)
        sys.exit(0)
    else:
        print("✗ 部分测试失败")
        print("=" * 60)
        sys.exit(1)
