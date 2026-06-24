"""文件上传解析工具：解析 PDF / Excel 文件为结构化文本。

供前期拓展 Agent 使用，从上传的文件中提取项目信息。
"""

from __future__ import annotations

from pathlib import Path


def parse_pdf(file_path: str) -> str:
    """解析 PDF 文件，提取文本内容。

    参数:
        file_path: PDF 文件路径

    返回:
        提取的文本内容（前 5000 字符）
    """
    path = Path(file_path)
    if not path.exists():
        return f"[ERROR] 文件不存在: {file_path}"
    if path.suffix.lower() != ".pdf":
        return f"[ERROR] 不是 PDF 文件: {file_path}"

    try:
        from PyPDF2 import PdfReader

        reader = PdfReader(str(path))
        text_parts: list[str] = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        full_text = "\n".join(text_parts)
        return full_text[:5000]
    except ImportError:
        return f"[WARN] PyPDF2 未安装，无法解析 PDF: {file_path}"
    except Exception as e:
        return f"[ERROR] PDF 解析失败: {e}"


def parse_excel(file_path: str) -> str:
    """解析 Excel 文件（.xlsx/.xls），提取表格内容为 Markdown 文本。

    参数:
        file_path: Excel 文件路径

    返回:
        Markdown 格式的表格文本（前 5000 字符）
    """
    path = Path(file_path)
    if not path.exists():
        return f"[ERROR] 文件不存在: {file_path}"
    if path.suffix.lower() not in (".xlsx", ".xls"):
        return f"[ERROR] 不是 Excel 文件: {file_path}"

    try:
        import openpyxl

        wb = openpyxl.load_workbook(str(path), data_only=True)
        text_parts: list[str] = []
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            text_parts.append(f"\n## Sheet: {sheet_name}\n")
            for row in ws.iter_rows(values_only=True):
                row_text = " | ".join(str(cell) if cell is not None else "" for cell in row)
                text_parts.append(row_text)
        full_text = "\n".join(text_parts)
        return full_text[:5000]
    except ImportError:
        return f"[WARN] openpyxl 未安装，无法解析 Excel: {file_path}"
    except Exception as e:
        return f"[ERROR] Excel 解析失败: {e}"


def parse_file(file_path: str) -> str:
    """自动检测文件类型并解析。

    参数:
        file_path: 文件路径

    返回:
        提取的文本内容
    """
    suffix = Path(file_path).suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(file_path)
    if suffix in (".xlsx", ".xls"):
        return parse_excel(file_path)
    if suffix in (".txt", ".md"):
        try:
            return Path(file_path).read_text(encoding="utf-8")[:5000]
        except Exception as e:
            return f"[ERROR] 文本文件读取失败: {e}"
    return f"[WARN] 不支持的文件类型: {suffix}"