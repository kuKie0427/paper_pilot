"""
PDF Parser Module - 论文解析模块
"""

import re
import hashlib
from pathlib import Path
from typing import List, Optional, Tuple
import pymupdf
import numpy as np

from ..models import Paper, Figure, Table
from src.utils.helpers import detect_language
from src.utils.logger import logger


class PDFParser:
    """PDF论文解析器"""
    
    # 图表标题正则模式
    FIGURE_PATTERNS = [
        r'Figure\s+(\d+)[.:：]?\s*(.+)',
        r'Fig\.\s+(\d+)[.:：]?\s*(.+)',
        r'图\s*(\d+)[.:：]?\s*(.+)',
    ]
    
    TABLE_PATTERNS = [
        r'Table\s+(\d+)[.:：]?\s*(.+)',
        r'表\s*(\d+)[.:：]?\s*(.+)',
    ]
    
    def __init__(self, output_dir: str = "data"):
        """
        初始化解析器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.figures_dir = self.output_dir / "figures"
        self.tables_dir = self.output_dir / "tables"
        
        # 创建目录
        self.figures_dir.mkdir(parents=True, exist_ok=True)
        self.tables_dir.mkdir(parents=True, exist_ok=True)
    
    def parse(self, pdf_path: str) -> Paper:
        """
        解析PDF论文
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            Paper对象
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        # 生成paper_id
        paper_id = self._generate_paper_id(pdf_path)
        
        # 打开PDF
        doc = pymupdf.open(pdf_path)
        
        try:
            # 提取基本信息
            title = self._extract_title(doc)
            authors = self._extract_authors(doc)
            abstract = self._extract_abstract(doc)
            full_text = self._extract_full_text(doc)
            language = detect_language(full_text)
            
            # 创建Paper对象
            paper = Paper(
                paper_id=paper_id,
                title=title,
                authors=authors,
                abstract=abstract,
                full_text=full_text,
                page_count=len(doc),
                language=language,
                file_path=str(pdf_path),
            )
            
            
            # 提取图片
            paper.figures = self._extract_figures(doc, paper_id)
            
            # 提取表格
            paper.tables = self._extract_tables(doc, paper_id, full_text)
            
            return paper
            
        finally:
            doc.close()
    
    def _generate_paper_id(self, pdf_path: Path) -> str:
        """生成论文唯一ID"""
        # 使用文件名的hash作为ID
        name = pdf_path.stem
        return hashlib.md5(name.encode()).hexdigest()[:12]
    
    def _extract_full_text(self, doc: pymupdf.Document) -> str:
        """提取全文"""
        full_text = []
        for page in doc:
            text = page.get_text()
            full_text.append(text)
        full_text = "\n".join(full_text)
        full_text = self._clean_text(full_text)
        return full_text
    
    def _extract_title(self, doc: pymupdf.Document) -> str:
        """提取论文标题"""
        
        try:
            page = doc[0]
            height = page.rect.height
            lines, data = self._parse_text_lines(page)
            
            if not lines:
                return "Untitled"
            
            # 动态计算 sigma
            font_sigma = np.std([d[0] for d in data]) if data else 2.0
            position_sigma = height / 10
            
            # 计算得分
            standard_data = self._calculate_line_scores(data, height, font_sigma, position_sigma)
            
            for i, item in enumerate(lines):
                # 字体权重更高
                item['std_score'] = 0.7 * standard_data[i][0] + 0.3 * standard_data[i][1]
            
            lines.sort(key=lambda x: x['std_score'], reverse=True)
            
            # 合并标题行
            title = self._merge_title_lines(lines)
            # 将空格替换为_，并清理文本
            title = title.replace(" ", "_")
            title = self._clean_text(title)
            return title if title else "Untitled"
            
        except Exception as e:
            logger.error(f"标题提取失败: {e}")
            return "Untitled"
    
    def _extract_authors(self, doc: pymupdf.Document) -> List[str]:
        """提取作者列表"""
        metadata = doc.metadata
        if metadata and metadata.get("author"):
            authors_str = metadata["author"].strip()
            if len(authors_str) > 2:
                # 简单分割
                return [a.strip() for a in re.split(r'[,;]', authors_str) if a.strip()]
            else:
                return ["Unknown"]
        
        return ["Unknown"]
    
    def _extract_abstract(self, doc: pymupdf.Document) -> str:
        """提取摘要（优化版）"""
        # 优先从元数据提取
        if doc.metadata and doc.metadata.get('abstract'):
            abstract = doc.metadata['abstract'].strip()
            if len(abstract) > 2:
                return abstract
        
        # 从全文提取
        full_text = self._extract_full_text(doc)
        
        # 改进的正则模式，支持更多格式
        patterns = [
            # 中文摘要：支持 ［摘要］、【摘要】、摘要：等格式
            r'[［【\[]?\s*摘\s*要\s*[］】\]：:]?\s*(.+?)(?=\n\s*[［【\[]?\s*(?:关键词|引\s*言))',
            # 英文摘要
            r'(?i)abstract[-:\s]*(.+?)(?=\n\s*(?:introduction|keywords|index\s*terms))',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, full_text, re.IGNORECASE | re.DOTALL)
            if match:
                abstract = match.group(1).strip()
                # 清理换行
                abstract = re.sub(r'\s+', ' ', abstract)
                abstract = self._clean_text(abstract)
                return abstract
        
        return ""
    
    def _parse_text_lines(self, page) -> Tuple[List[dict], List[List[float]]]:
        """解析页面中的文本行"""
        lines = []
        data = []
        arXiv_id_pattern = re.compile(r'arXiv:\s*')
        length_pattern = re.compile(r'\S{2,}')
        
        for block in page.get_text("dict")["blocks"]:
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                text = ''.join([span.get('text', '') for span in line.get('spans', [])])
                font_size = max([span.get('size', 0) for span in line.get('spans', [])], default=0)
                y_pos = line['bbox'][1]
                
                # 过滤 arXiv ID 和短文本
                if not (arXiv_id_pattern.search(text) and font_size == 20):
                    if length_pattern.search(text):
                        lines.append({
                            'text': text.strip(),
                            'font_size': font_size,
                            'y_pos': y_pos,
                            'bbox': line['bbox']
                        })
                        data.append([font_size, line['bbox'][1]])
        
        return lines, data
    
    def _calculate_line_scores(self, data: List[List[float]], height: float, 
                               font_sigma: float = 2.0, position_sigma: float = 2.0, 
                               y_target: float = 5) -> List[List[float]]:
        """计算每行的标准化得分"""
        if not data:
            return []
        
        standard_data = []
        data_array = np.array(data)
        
        # 字体大小得分
        font_scores = self._gaussian_standardization(
            data_array[:, 0], 
            target=data_array[:, 0].max(), 
            sigma=font_sigma
        )
        
        # 位置得分
        pos_scores = self._gaussian_standardization(
            data_array[:, 1], 
            target=height / y_target, 
            sigma=position_sigma
        )
        
        for font_size_std, y_pos_std in zip(font_scores, pos_scores):
            standard_data.append([font_size_std, y_pos_std])
        
        return standard_data
    
    def _gaussian_standardization(self, data, target, sigma=1.0):
        """使用高斯函数标准化"""
        return np.exp(-0.5 * ((data - target) / sigma) ** 2)
    
    def _merge_title_lines(self, lines: List[dict]) -> str:
        """合并连续的标题行"""
        if not lines:
            return ""
        
        # 找出最大得分的字体大小
        max_score = max([l['std_score'] for l in lines])
        font_of_max_score = next(l['font_size'] for l in lines if l['std_score'] == max_score)
        
        # 筛选行（允许 ±1pt 误差）
        title_candidates = [l for l in lines if abs(l['font_size'] - font_of_max_score) < 1]
        
        # 按 y 位置排序
        title_candidates.sort(key=lambda x: x['y_pos'])
        
        # 合并连续的行
        title_lines = []
        for i, line in enumerate(title_candidates):
            if i == 0:
                title_lines.append(line)
            else:
                prev = title_lines[-1]
                line_height = abs(prev['bbox'][3] - prev['bbox'][1])
                y_gap = line['y_pos'] - prev['bbox'][3]
                
                # 如果间距合理，认为是同一标题的下一行
                if y_gap < line_height * 1.5:
                    title_lines.append(line)
                else:
                    break
        
        # 合并文本
        title = ''.join([l['text'] for l in title_lines])
        return title
    
    def _clean_text(self, text: str) -> str:
        """清理文本"""
        # 处理连字符换行
        text = re.sub(r'-\s*\n\s*', '', text)
        # 处理多余空白
        text = re.sub(r'\s+', ' ', text)
        # 处理多余换行
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()
    
    def _extract_figures(self, doc: pymupdf.Document, paper_id: str) -> List[Figure]:
        """提取图片"""
        figures = []
        figure_counter = 0
        
        for page_num, page in enumerate(doc):
            # 获取页面文本用于查找图片标题
            page_text = page.get_text()
            
            # 提取图片
            image_list = page.get_images()
            
            for img_index, img in enumerate(image_list):
                try:
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    image_ext = base_image["ext"]
                    
                    # 生成图片ID和文件名
                    figure_counter += 1
                    figure_id = f"{paper_id}_fig_{figure_counter}"
                    filename = f"{figure_id}.{image_ext}"
                    filepath = self.figures_dir / filename
                    
                    # 保存图片
                    with open(filepath, "wb") as f:
                        f.write(image_bytes)
                    
                    # 查找图片标题
                    title = self._find_figure_title(page_text, figure_counter)
                    
                    # 获取图片位置
                    bbox = None
                    try:
                        # 尝试获取图片在页面上的位置
                        img_rects = page.get_image_rects(xref)
                        if img_rects:
                            bbox = img_rects[0]
                    except:
                        pass
                    
                    figure = Figure(
                        figure_id=figure_id,
                        paper_id=paper_id,
                        title=title,
                        page=page_num + 1,
                        file_path=str(filepath),
                        bbox=bbox,
                    )
                    figures.append(figure)
                    
                except Exception as e:
                    logger.error(f"提取图片失败 (page {page_num + 1}, img {img_index}): {e}")
                    continue
        
        return figures
    
    def _find_figure_title(self, text: str, fig_num: int) -> str:
        """在文本中查找图片标题"""
        for pattern in self.FIGURE_PATTERNS:
            # 查找特定编号的图片标题
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                num = match.group(1)
                if int(num) == fig_num:
                    caption = match.group(2).strip()
                    # 清理标题
                    caption = re.sub(r'\s+', ' ', caption)
                    return f"Figure{num}:{self._clean_text(caption)}"
        
        return f"Figure {fig_num}"
    
    def _extract_tables(self, doc: pymupdf.Document, paper_id: str, full_text: str) -> List[Table]:
        """提取表格"""
        tables = []
        table_counter = 0
        
        for page_num, page in enumerate(doc):
            # 获取页面文本
            page_text = page.get_text()
            
            try:
                page_tables = page.find_tables()
                
                for table in page_tables:
                    try:
                        table_counter += 1
                        table_id = f"{paper_id}_tab_{table_counter}"
                        
                        # 转换为 Pandas DataFrame
                        df = table.to_pandas()
                        
                        # 转换为 Markdown
                        markdown = self._dataframe_to_markdown(df)
                        
                        # 转换为 JSON
                        json_data = df.to_dict('records')
                        
                        # 查找表格标题
                        title = self._find_table_title(page_text, table_counter)
                        
                        # 获取表格位置
                        bbox = table.bbox if hasattr(table, 'bbox') else None
                        
                        table_obj = Table(
                            table_id=table_id,
                            paper_id=paper_id,
                            title=title,
                            page=page_num + 1,
                            content_markdown=markdown,
                            content_json=json_data,
                            bbox=bbox,
                        )
                        tables.append(table_obj)
                        
                    except Exception as e:
                        logger.error(f"处理表格失败 (page {page_num + 1}, table {table_counter}): {e}")
                        continue
                        
            except AttributeError:
                logger.warning("当前 PyMuPDF 版本不支持表格检测，请升级")
                break
            except Exception as e:
                logger.error(f"提取表格失败 (page {page_num + 1}): {e}")
                continue
        
        return tables
    
    def _find_table_title(self, text: str, table_num: int) -> str:
        """在文本中查找表格标题"""
        for pattern in self.TABLE_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                num = match.group(1)
                if int(num) == table_num:
                    caption = match.group(2).strip()
                    caption = re.sub(r'\s+', ' ', caption)
                    return f"Table{num}:{self._clean_text(caption)}"
        
        return f"Table{table_num}"
    
    def _dataframe_to_markdown(self, df) -> str:
        """将 DataFrame 转换为 Markdown 表格"""
        try:
            import pandas as pd
            if isinstance(df, pd.DataFrame):
                return df.to_markdown(index=False)
        except:
            pass
        
        # 手动构造 Markdown
        if df.empty:
            return ""
        
        # 表头
        headers = df.columns.tolist()
        markdown = "| " + " | ".join(str(h) for h in headers) + " |\n"
        markdown += "| " + " | ".join(["---"] * len(headers)) + " |\n"
        
        # 表格内容
        for _, row in df.iterrows():
            markdown += "| " + " | ".join(str(v) for v in row) + " |\n"
        
        return markdown

