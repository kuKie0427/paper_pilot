"""
简化的重构验证测试
只测试重构相关的核心功能，不依赖外部包
"""

import sys
import ast
import os

def check_file_syntax(filepath):
    """检查文件语法是否正确"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code)
        return True, None
    except SyntaxError as e:
        return False, str(e)


def check_file_contains(filepath, patterns):
    """检查文件是否包含指定的模式"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        results = {}
        for name, pattern in patterns.items():
            results[name] = pattern in content
        return results
    except Exception as e:
        return None


def main():
    print("=" * 60)
    print("重构验证测试（简化版）")
    print("=" * 60)
    
    base_path = "/Users/lanf/pra/learn/forwork/agent/paper-pilot"
    all_passed = True
    
    # 测试1: 验证所有重构文件语法正确
    print("\n1. 验证文件语法...")
    files_to_check = [
        "src/api/dependencies.py",
        "src/utils/exceptions.py",
        "src/utils/helpers.py",
        "src/core/storage/document_repository.py",
        "src/core/storage/vector_store.py",
        "src/core/retrieval/bm25_retriever.py",
        "src/core/retrieval/hybrid_retriever.py",
    ]
    
    for file in files_to_check:
        filepath = os.path.join(base_path, file)
        if os.path.exists(filepath):
            success, error = check_file_syntax(filepath)
            if success:
                print(f"  ✓ {file}")
            else:
                print(f"  ✗ {file}: {error}")
                all_passed = False
        else:
            print(f"  ✗ {file}: 文件不存在")
            all_passed = False
    
    # 测试2: 验证 dependencies.py 包含所需函数
    print("\n2. 验证 dependencies.py...")
    deps_file = os.path.join(base_path, "src/api/dependencies.py")
    patterns = {
        "get_database": "def get_database",
        "get_vector_db": "def get_vector_db",
        "get_paper_service": "def get_paper_service",
        "get_rag_pipeline": "def get_rag_pipeline",
        "lru_cache": "@lru_cache",
    }
    results = check_file_contains(deps_file, patterns)
    if results:
        for name, found in results.items():
            if found:
                print(f"  ✓ {name} 存在")
            else:
                print(f"  ✗ {name} 不存在")
                all_passed = False
    
    # 测试3: 验证 exceptions.py 包含所需类和函数
    print("\n3. 验证 exceptions.py...")
    exc_file = os.path.join(base_path, "src/utils/exceptions.py")
    patterns = {
        "LLMAuthenticationError": "class LLMAuthenticationError",
        "check_llm_auth_error": "def check_llm_auth_error",
        "raise_if_llm_auth_error": "def raise_if_llm_auth_error",
    }
    results = check_file_contains(exc_file, patterns)
    if results:
        for name, found in results.items():
            if found:
                print(f"  ✓ {name} 存在")
            else:
                print(f"  ✗ {name} 不存在")
                all_passed = False
    
    # 测试4: 验证 helpers.py 包含新增函数
    print("\n4. 验证 helpers.py...")
    helpers_file = os.path.join(base_path, "src/utils/helpers.py")
    patterns = {
        "parse_authors": "def parse_authors",
        "detect_language": "def detect_language",
        "is_chinese": "def is_chinese",
    }
    results = check_file_contains(helpers_file, patterns)
    if results:
        for name, found in results.items():
            if found:
                print(f"  ✓ {name} 存在")
            else:
                print(f"  ✗ {name} 不存在")
                all_passed = False
    
    # 测试5: 验证 DocumentRepository 存在
    print("\n5. 验证 DocumentRepository...")
    doc_repo_file = os.path.join(base_path, "src/core/storage/document_repository.py")
    patterns = {
        "DocumentRepository": "class DocumentRepository",
        "get_document_by_text": "def get_document_by_text",
        "check_document_exists": "def check_document_exists",
        "get_document_count": "def get_document_count",
        "get_all_documents": "def get_all_documents",
    }
    results = check_file_contains(doc_repo_file, patterns)
    if results:
        for name, found in results.items():
            if found:
                print(f"  ✓ {name} 存在")
            else:
                print(f"  ✗ {name} 不存在")
                all_passed = False
    
    # 测试6: 验证 VectorDataBase 使用 DocumentRepository
    print("\n6. 验证 VectorDataBase 重构...")
    vec_store_file = os.path.join(base_path, "src/core/storage/vector_store.py")
    patterns = {
        "import_DocumentRepository": "from .document_repository import DocumentRepository",
        "doc_repository": "self.doc_repository = DocumentRepository",
    }
    results = check_file_contains(vec_store_file, patterns)
    if results:
        for name, found in results.items():
            if found:
                print(f"  ✓ {name} 存在")
            else:
                print(f"  ✗ {name} 不存在")
                all_passed = False
    
    # 测试7: 验证 BM25Retriever 延迟初始化
    print("\n7. 验证 BM25Retriever 优化...")
    bm25_file = os.path.join(base_path, "src/core/retrieval/bm25_retriever.py")
    patterns = {
        "_index_built": "self._index_built",
        "_ensure_index": "def _ensure_index",
        "refresh": "def refresh",
        "_build_index": "def _build_index",
    }
    results = check_file_contains(bm25_file, patterns)
    if results:
        for name, found in results.items():
            if found:
                print(f"  ✓ {name} 存在")
            else:
                print(f"  ✗ {name} 不存在")
                all_passed = False
    
    # 测试8: 验证 HybridRetriever translator 参数
    print("\n8. 验证 HybridRetriever 解耦...")
    hybrid_file = os.path.join(base_path, "src/core/retrieval/hybrid_retriever.py")
    patterns = {
        "translator_param": "translator: Optional[Callable",
        "self_translator": "self.translator = translator",
        "refresh_bm25": "def refresh_bm25",
    }
    results = check_file_contains(hybrid_file, patterns)
    if results:
        for name, found in results.items():
            if found:
                print(f"  ✓ {name} 存在")
            else:
                print(f"  ✗ {name} 不存在")
                all_passed = False
    
    # 测试9: 验证没有 print() 调用
    print("\n9. 验证 logger 使用...")
    files_to_check = [
        "src/core/storage/vector_store.py",
        "src/core/retrieval/bm25_retriever.py",
        "src/core/retrieval/hybrid_retriever.py",
    ]
    has_print = False
    for file in files_to_check:
        filepath = os.path.join(base_path, file)
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            if 'print(' in content:
                # 排除注释和字符串中的 print
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    stripped = line.strip()
                    if 'print(' in stripped and not stripped.startswith('#'):
                        print(f"  ✗ {file} 第 {i+1} 行仍使用 print()")
                        has_print = True
    
    if not has_print:
        print("  ✓ 没有 print() 调用")
    else:
        all_passed = False
    
    # 总结
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有验证通过！重构成功！")
        print("=" * 60)
        return 0
    else:
        print("✗ 部分验证失败")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
