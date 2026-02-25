"""
文件内容提取工具：从 OSS 存储中读取文件并提取文本内容。
支持常见文本格式：txt, md, csv, html, pdf, docx, xlsx, xls, json
"""
import os
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

# OSS 上传目录（与 oss/routes.py 中的 _UPLOAD_DIR 一致）
UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"


def _resolve_file_path(url: str, name: str = "") -> Optional[str]:
    """从文件 URL 中解析出本地文件路径。
    URL 格式: /oss/file/{stored_name}  或  /admin/api/oss/file/{stored_name}
    """
    if not url:
        return None
    # 提取 stored_name：取 URL 最后一段
    stored_name = url.rstrip("/").rsplit("/", 1)[-1]
    if not stored_name:
        return None
    # 直接在 uploads 目录下查找
    full_path = UPLOAD_DIR / stored_name
    if full_path.is_file():
        return str(full_path)
    # 兜底：无扩展名的 file_id 直接匹配
    if UPLOAD_DIR.is_dir():
        for f in UPLOAD_DIR.iterdir():
            if f.name.startswith(stored_name) and f.is_file() and not f.name.endswith((".content_type", ".meta")):
                return str(f)
    return None


def read_text_file(file_path: str, encoding: str = "utf-8") -> str:
    """读取纯文本文件"""
    try:
        with open(file_path, "r", encoding=encoding) as f:
            return f.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="gbk") as f:
            return f.read()


def read_pdf_file(file_path: str) -> str:
    """读取 PDF 文件"""
    try:
        import pdfplumber
        texts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    texts.append(text)
        return "\n\n".join(texts)
    except ImportError:
        pass
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(file_path)
        texts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
        return "\n\n".join(texts)
    except ImportError:
        return f"[PDF file: {os.path.basename(file_path)} - PDF library not available]"


def read_docx_file(file_path: str) -> str:
    """读取 DOCX 文件"""
    try:
        from docx import Document
        doc = Document(file_path)
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())
    except ImportError:
        return f"[DOCX file: {os.path.basename(file_path)} - python-docx not available]"


def read_csv_file(file_path: str) -> str:
    """读取 CSV 文件"""
    import csv
    rows = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                rows.append(",".join(row))
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="gbk") as f:
            reader = csv.reader(f)
            for row in reader:
                rows.append(",".join(row))
    return "\n".join(rows[:500])


def read_xlsx_file(file_path: str) -> str:
    """读取 XLSX/XLS 文件"""
    try:
        from openpyxl import load_workbook
        wb = load_workbook(file_path, read_only=True)
        texts = []
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            texts.append(f"[Sheet: {sheet}]")
            for row in ws.iter_rows(max_row=500, values_only=True):
                row_text = ",".join(str(c) if c is not None else "" for c in row)
                texts.append(row_text)
        wb.close()
        return "\n".join(texts)
    except ImportError:
        return f"[XLSX file: {os.path.basename(file_path)} - openpyxl not available]"


def extract_file_content(file_info: Dict[str, Any]) -> str:
    """
    从文件信息中提取文本内容。
    file_info: {name: str, url: str, file_id?: str}
    """
    name = file_info.get("name", "")
    url = file_info.get("url", "")

    file_path = _resolve_file_path(url, name)
    if not file_path:
        return f"[File: {name} - cannot resolve path from url: {url}]"

    # 优先用原始文件名的扩展名判断类型
    ext = os.path.splitext(name)[1].lower() if name else ""
    if not ext:
        ext = os.path.splitext(file_path)[1].lower()

    try:
        if ext in (".txt", ".md", ".log"):
            return read_text_file(file_path)
        elif ext == ".pdf":
            return read_pdf_file(file_path)
        elif ext == ".docx":
            return read_docx_file(file_path)
        elif ext == ".csv":
            return read_csv_file(file_path)
        elif ext in (".xlsx", ".xls"):
            return read_xlsx_file(file_path)
        elif ext == ".html":
            content = read_text_file(file_path)
            import re
            return re.sub(r"<[^>]+>", "", content)
        elif ext == ".json":
            return read_text_file(file_path)
        else:
            return f"[File: {name} - unsupported format '{ext}']"
    except Exception as e:
        logger.warning(f"Failed to extract content from {name}: {e}")
        return f"[File: {name} - extraction error: {str(e)}]"


def extract_files_content(file_list: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """批量提取文件内容。返回: [{name, url, content}]"""
    results = []
    for f in (file_list or []):
        content = extract_file_content(f)
        results.append({
            "name": f.get("name", ""),
            "url": f.get("url", ""),
            "content": content,
        })
    return results
