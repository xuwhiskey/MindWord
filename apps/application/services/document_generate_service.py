"""
文档生成节点服务 —— 将 Markdown 格式的表格/文本转换为 Word(.docx) 和 Excel(.xlsx) 文件

生成的文件保存到 OSS uploads 目录，返回可通过 /oss/file/ 访问的 URL。
"""

import os
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from openpyxl import Workbook

# OSS uploads 目录（与 oss/routes.py 保持一致）
_UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "oss" / "uploads"


def run_document_generate_node(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    chat_id: str = "",
) -> Dict[str, Any]:
    """
    执行文档生成节点。

    1. 从 context 中通过 content_ref 获取 Markdown 内容
    2. 按 ``## 文件N：`` 标题拆分为多个段落
    3. 对每个段落：含表格数据 → xlsx，纯文本声明 → docx
    4. 文件保存到 OSS uploads 目录，返回 /oss/file/ URL
    5. 返回 {document_paths: [...], status: "success"}
    """
    content_ref = node_data.get("content_ref", [])
    output_formats = node_data.get("output_formats", ["docx", "xlsx"])
    filename_prefix = node_data.get("filename_prefix", "")

    # ---- 从 context 解析引用内容 ----
    markdown_content = _resolve_ref(content_ref, context)
    if not markdown_content:
        return {"document_paths": [], "status": "error", "message": "no content"}

    # ---- 确保 OSS uploads 目录存在 ----
    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # ---- 拆分段落 ----
    sections = _split_sections(markdown_content)

    document_paths: List[str] = []
    document_files: List[Dict[str, str]] = []
    for title, body in sections:
        safe_title = re.sub(r'[\\/:*?"<>|]', "_", title).strip() or f"section_{len(document_paths)+1}"
        if filename_prefix:
            safe_title = f"{filename_prefix}_{safe_title}"

        has_table = _has_markdown_table(body)

        if has_table and "xlsx" in output_formats:
            url = _generate_xlsx(safe_title, body)
            document_paths.append(url)
            document_files.append({"path": url, "name": f"{safe_title}.xlsx"})
        elif "docx" in output_formats:
            url = _generate_docx(safe_title, body)
            document_paths.append(url)
            document_files.append({"path": url, "name": f"{safe_title}.docx"})
        else:
            url = _generate_docx(safe_title, body)
            document_paths.append(url)
            document_files.append({"path": url, "name": f"{safe_title}.docx"})

    return {"document_paths": document_paths, "document_files": document_files, "status": "success"}


# ------------------------------------------------------------------
# 内部辅助函数
# ------------------------------------------------------------------


def _save_to_oss(file_path: Path, original_name: str, content_type: str) -> str:
    """
    将生成的文件存入 OSS uploads 目录，返回 /oss/file/ URL。
    模拟 oss/routes.py 中 upload_chat_file 的存储方式。
    """
    ext = file_path.suffix.lower()
    file_id = str(uuid.uuid4())
    stored_name = f"{file_id}{ext}"

    dest = _UPLOAD_DIR / stored_name
    # 移动或复制文件到 OSS 目录
    import shutil
    shutil.copy2(str(file_path), str(dest))

    # 写入 content_type 文件
    ct_path = _UPLOAD_DIR / f"{file_id}.content_type"
    ct_path.write_text(content_type, encoding="utf-8")

    # 写入 meta 文件（原始文件名 + 存储名）
    meta_path = _UPLOAD_DIR / f"{file_id}.meta"
    meta_path.write_text(f"{original_name}\n{stored_name}", encoding="utf-8")

    # 清理临时文件
    if file_path.exists() and str(file_path) != str(dest):
        file_path.unlink(missing_ok=True)

    return f"/oss/file/{stored_name}"


def _resolve_ref(ref: Any, context: Dict[str, Any]) -> str:
    """通过 [node_id, field] 引用从 context 中获取值。
    同时支持 stepName 别名（由 workflow_runtime 注入）。
    """
    if isinstance(ref, list) and len(ref) >= 2:
        key = f"{ref[0]}.{ref[1]}"
        val = context.get(key, "")
        if val:
            return str(val)
        # fallback: 遍历 context 查找以 .{field} 结尾的键
        field = ref[1]
        for k, v in context.items():
            if k.endswith(f".{field}") and v:
                return str(v)
    if isinstance(ref, str):
        return context.get(ref, "")
    return ""


def _split_sections(md: str) -> List[tuple]:
    """
    按 ``## 文件N：`` 或 ``## `` 二级标题拆分 Markdown 内容。
    返回 [(title, body), ...]
    """
    pattern = re.compile(r"^##\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(md))
    if not matches:
        return [("document", md)]

    sections = []
    for i, m in enumerate(matches):
        title = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(md)
        body = md[start:end].strip()
        sections.append((title, body))
    return sections


def _has_markdown_table(text: str) -> bool:
    """检测文本中是否包含 Markdown 表格（至少两行 | 分隔）"""
    lines = text.strip().splitlines()
    pipe_lines = [l for l in lines if "|" in l and l.strip().startswith("|")]
    return len(pipe_lines) >= 2


def _parse_markdown_table(text: str) -> List[List[str]]:
    """
    解析 Markdown 表格为二维列表。
    跳过分隔行（如 |---|---|）。
    """
    rows: List[List[str]] = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.split("|")]
        if cells and cells[0] == "":
            cells = cells[1:]
        if cells and cells[-1] == "":
            cells = cells[:-1]
        if all(re.match(r"^[-:]+$", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def _generate_xlsx(title: str, body: str) -> str:
    """从 Markdown 表格生成 Excel 文件，保存到 OSS，返回 URL"""
    import tempfile

    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]  # Excel sheet name max 31 chars

    rows = _parse_markdown_table(body)
    for r_idx, row in enumerate(rows, 1):
        for c_idx, cell in enumerate(row, 1):
            ws.cell(row=r_idx, column=c_idx, value=cell)

    # 自动调整列宽
    for col in ws.columns:
        max_len = 0
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        adjusted = min(max_len + 4, 50)
        ws.column_dimensions[col[0].column_letter].width = adjusted

    # 先写到临时文件，再存入 OSS
    tmp = Path(tempfile.mktemp(suffix=".xlsx"))
    wb.save(str(tmp))

    original_name = f"{title}.xlsx"
    content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return _save_to_oss(tmp, original_name, content_type)


def _generate_docx(title: str, body: str) -> str:
    """从 Markdown 文本生成 Word 文件，保存到 OSS，返回 URL"""
    import tempfile

    doc = Document()
    doc.add_heading(title, level=1)

    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("### "):
            doc.add_heading(stripped[4:], level=3)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=2)
        elif stripped.startswith("# "):
            doc.add_heading(stripped[2:], level=1)
        elif stripped.startswith("|"):
            cells = [c.strip() for c in stripped.split("|") if c.strip()]
            if not all(re.match(r"^[-:]+$", c) for c in cells):
                doc.add_paragraph("\t".join(cells))
        else:
            doc.add_paragraph(stripped)

    tmp = Path(tempfile.mktemp(suffix=".docx"))
    doc.save(str(tmp))

    original_name = f"{title}.docx"
    content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return _save_to_oss(tmp, original_name, content_type)
