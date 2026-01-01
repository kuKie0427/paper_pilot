# PDF Parser 使用说明

## 快速开始

### 1. 基础用法

```python
from src.core.parser import PDFParser

# 创建解析器
parser = PDFParser(output_dir="data")

# 解析 PDF
paper = parser.parse("path/to/paper.pdf")

# 访问解析结果
print(f"标题: {paper.title}")
print(f"作者: {paper.authors}")
print(f"摘要: {paper.abstract}")
print(f"章节数: {len(paper.sections)}")
print(f"图片数: {len(paper.figures)}")
print(f"表格数: {len(paper.tables)}")
```

### 2. 数据结构

#### Paper 对象

```python
paper.paper_id       # 唯一ID
paper.title          # 标题
paper.authors        # 作者列表
paper.abstract       # 摘要
paper.year           # 年份（可选）
paper.source         # 来源（可选）
paper.sections       # 章节列表
paper.figures        # 图片列表
paper.tables         # 表格列表
paper.full_text      # 全文
paper.page_count     # 页数
paper.language       # 语言 (en/zh)
paper.file_path      # 原文件路径
```

#### Section 对象

```python
section.title        # 章节标题
section.content      # 章节内容
section.level        # 层级
section.page_start   # 起始页
section.page_end     # 结束页
```

#### Figure 对象

```python
figure.figure_id     # 图片ID
figure.paper_id      # 所属论文ID
figure.title         # 图片标题
figure.page          # 页码
figure.file_path     # 图片文件路径
figure.section       # 所属章节
figure.bbox          # 位置信息
figure.description   # VLM描述（待实现）
```

#### Table 对象

```python
table.table_id           # 表格ID
table.paper_id           # 所属论文ID
table.title              # 表格标题
table.page               # 页码
table.content_markdown   # Markdown格式
table.content_json       # JSON格式
table.section            # 所属章节
table.bbox               # 位置信息
```

## 测试

运行测试脚本：

```bash
# 使用 uv
uv run python tests/test_parser.py

# 使用 pytest
uv run pytest tests/test_parser.py -v
```

## 输出文件

解析后会在以下目录生成文件：

```
data/
├── figures/              # 提取的图片
│   ├── {paper_id}_fig_1.png
│   ├── {paper_id}_fig_2.jpeg
│   └── ...
└── tables/               # 表格数据（预留）
```

## 功能特性

### 已实现 ✅

- [x] PDF 文本提取
- [x] 标题、作者、摘要识别
- [x] 章节结构解析
- [x] 图片提取和存储
- [x] 表格提取和 Markdown 转换
- [x] 中英文语言检测
- [x] 文本清洗

### 待实现 🚧

- [ ] VLM 图片描述生成
- [ ] 更精确的元数据提取（DOI、年份、来源）
- [ ] 章节层级识别
- [ ] 参考文献解析
- [ ] 跨页表格处理
- [ ] 公式识别和保留

## 注意事项

1. **PyMuPDF 版本**: 表格提取需要 PyMuPDF >= 1.24.0
2. **图片质量**: 提取的图片格式和质量取决于原始 PDF
3. **标题识别**: 当前使用启发式规则，对非标准格式论文可能不准确
4. **表格检测**: 依赖 PyMuPDF 的表格检测算法，复杂表格可能识别不完整

## 下一步

查看分块策略文档：`docs/chunking-strategy.md`
