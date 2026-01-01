"""
测试 PDF Parser
"""
import sys
from pathlib import Path
import os
import pymupdf

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core import PDFParser


def main(pdf_path: str) -> None:
    """测试解析器"""
    

    
    # 创建解析器
    parser = PDFParser(output_dir="data")
    
    # 解析 PDF
    paper = parser.parse(pdf_path)
    
    # 打印基本信息
    print(f"\n📄 论文信息")
    print(f"  ID: {paper.paper_id}")
    print(f"  标题: {paper.title}")
    print(f"  作者: {', '.join(paper.authors) if paper.authors else '未识别'}")
    print(f"  语言: {paper.language}")
    print(f"  页数: {paper.page_count}")
    
    # 打印摘要
    print(f"\n📝 摘要")
    if paper.abstract:
        abstract_preview = paper.abstract[:200] + "..." if len(paper.abstract) > 200 else paper.abstract
        print(f"  {abstract_preview}")
    else:
        print("  未识别到摘要")
    
    # 打印章节
    print(f"\n📚 章节结构 (共 {len(paper.sections)} 个)")
    for i, section in enumerate(paper.sections[:], 1):
        content_preview = section.content[:80] + "..." if len(section.content) > 80 else section.content
        print(f"  {i}. {section.title}")
        print(f"     {content_preview}")
    
    # 打印图片
    print(f"\n🖼️  图片 (共 {len(paper.figures)} 个)")
    for i, figure in enumerate(paper.figures[:5], 1):
        print(f"  {i}. {figure.title}")
        print(f"     位置: 第{figure.page}页")
        print(f"     文件: {figure.file_path}")
    
    # 打印表格
    print(f"\n📊 表格 (共 {len(paper.tables)} 个)")
    for i, table in enumerate(paper.tables[:5], 1):
        print(f"  {i}. {table.title}")
        print(f"     位置: 第{table.page}页")
        if table.content_markdown:
            lines = table.content_markdown.split('\n')
            preview = '\n     '.join(lines[:4])
            print(f"     预览:\n     {preview}")
    
    # 打印全文预览
    print(f"\n📄 全文预览")
    full_text_preview = paper.full_text[:300] + "..." if len(paper.full_text) > 300 else paper.full_text
    print(f"  {full_text_preview}")
    
    print("\n" + "=" * 60)
    print("解析完成!")
    print("=" * 60)
    
    return 


if __name__ == "__main__":
    print("=" * 60)
    print("开始解析 PDF...")
    print("=" * 60)
    path = os.path.join(os.getcwd(), "fortest")
    pdf_files = [f for f in os.listdir(path) if f.endswith('.pdf')]
    for pdf_file in pdf_files:
        full_path = os.path.join(path, pdf_file)
        print(f"\n正在解析文件: {pdf_file}")
        main(full_path)

