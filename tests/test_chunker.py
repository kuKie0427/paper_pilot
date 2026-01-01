"""
Test Chunker Module - 测试分块模块
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core import PaperChunker, create_simple_chunker, create_token_aware_chunker, PDFParser


def test_basic_chunking():
    """测试基础分块功能"""
    print("=" * 60)
    print("测试 1: 基础文本分块")
    print("=" * 60)
    
    chunker = create_simple_chunker(chunk_size=100, chunk_overlap=20)
    
    text = """这是一个测试文本。它包含多个段落。

第二段内容在这里。这段也有一些内容。

第三段内容继续。我们需要测试分块是否正确工作。
希望分块器能够正确处理中文和英文混合的文本。"""
    
    chunks = chunker.chunk_text(text, metadata={"test": "basic"})
    
    print(f"\n原始文本长度: {len(text)} 字符")
    print(f"分块数量: {len(chunks)}")
    print("\n分块结果:")
    
    for i, chunk in enumerate(chunks):
        print(f"\n--- Chunk {i + 1} ---")
        print(f"长度: {len(chunk['content'])} 字符")
        print(f"内容: {chunk['content'][:50]}...")
        print(f"元数据: {chunk['metadata']}")


def test_paper_chunking():
    """测试论文对象分块"""
    print("\n" + "=" * 60)
    print("测试 2: 论文对象分块")
    print("=" * 60)
    
    # 查找测试 PDF
    fortest_dir = project_root / "fortest"
    if not fortest_dir.exists():
        print("\n⚠️  fortest 目录不存在，跳过此测试")
        return
    
    pdf_files = list(fortest_dir.glob("*.pdf"))
    if not pdf_files:
        print("\n⚠️  未找到测试 PDF 文件，跳过此测试")
        return
    
    # 使用第一个 PDF 测试
    test_pdf = pdf_files[0]
    print(f"\n测试文件: {test_pdf.name}")
    
    # 解析论文
    parser = PDFParser(output_dir="data")
    paper = parser.parse(str(test_pdf))
    
    print(f"\n论文信息:")
    print(f"  标题: {paper.title}")
    print(f"  作者: {paper.authors}")
    print(f"  摘要长度: {len(paper.abstract)} 字符")
    print(f"  全文长度: {len(paper.full_text)} 字符")
    print(f"  图片数: {len(paper.figures)}")
    print(f"  表格数: {len(paper.tables)}")
    
    # 分块
    chunker = create_token_aware_chunker()
    chunks = chunker.chunk_paper(paper)
    
    print(f"\n分块统计:")
    print(f"  总分块数: {len(chunks)}")
    
    chunk_types = {}
    for chunk in chunks:
        chunk_type = chunk['metadata'].get('chunk_type', 'unknown')
        chunk_types[chunk_type] = chunk_types.get(chunk_type, 0) + 1
    
    for chunk_type, count in chunk_types.items():
        print(f"  - {chunk_type}: {count}")
    
    # 显示前几个分块
    print("\n前 3 个分块预览:")
    for i, chunk in enumerate(chunks[:10]):
        print(f"\n--- Chunk {i + 1} ({chunk['metadata']['chunk_type']}) ---")
        content = chunk['content']
        preview = content[:100] + "..." if len(content) > 100 else content
        print(f"内容: {preview}")


def test_chunk_sizes():
    """测试不同分块大小"""
    print("\n" + "=" * 60)
    print("测试 3: 不同分块大小对比")
    print("=" * 60)
    
    text = "这是测试文本。" * 100  # 重复 100 次
    
    configs = [
        (256, 30, "精确匹配"),
        (512, 50, "平衡（推荐）"),
        (1024, 100, "长上下文"),
    ]
    
    print(f"\n原始文本长度: {len(text)} 字符\n")
    
    for chunk_size, chunk_overlap, desc in configs:
        chunker = create_simple_chunker(chunk_size, chunk_overlap)
        chunks = chunker.chunk_text(text)
        
        avg_length = sum(len(c['content']) for c in chunks) / len(chunks)
        
        print(f"{desc}:")
        print(f"  配置: chunk_size={chunk_size}, overlap={chunk_overlap}")
        print(f"  分块数: {len(chunks)}")
        print(f"  平均长度: {avg_length:.1f} 字符")
        print()


def test_metadata_preservation():
    """测试元数据保留"""
    print("\n" + "=" * 60)
    print("测试 4: 元数据保留")
    print("=" * 60)
    
    chunker = create_simple_chunker(chunk_size=100, chunk_overlap=20)
    
    metadata = {
        "paper_id": "test_123",
        "title": "测试论文",
        "authors": ["作者1", "作者2"],
        "language": "zh",
    }
    
    text = "这是一个测试。" * 20
    chunks = chunker.chunk_text(text, metadata=metadata)
    
    print(f"\n分块数: {len(chunks)}")
    print("\n第一个分块的元数据:")
    for key, value in chunks[0]['metadata'].items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    print("\n🧪 分块器测试开始\n")
    
    try:
        # test_basic_chunking()
        # test_chunk_sizes()
        # test_metadata_preservation()
        test_paper_chunking()
        
        print("\n" + "=" * 60)
        print("✅ 所有测试完成")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
