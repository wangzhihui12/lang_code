"""文档解析与文本切分工具。

支持 txt / md / pdf / docx，先把文档提取为纯文本，再按 chunk_size 切分。
"""

from __future__ import annotations

import re
from io import BytesIO

from langchain_text_splitters import RecursiveCharacterTextSplitter

# 支持的扩展名 -> 类型
SUPPORTED_EXTENSIONS = {
    ".txt": "txt",
    ".md": "markdown",
    ".pdf": "pdf",
    ".docx": "docx",
}

DEFAULT_CHUNK_SIZE = 300
DEFAULT_OVERLAP = 50


def get_file_type(filename: str) -> str:
    """返回文件类型（txt/pdf/docx...），不支持返回 None。"""
    lower = (filename or "").lower()
    for ext, file_type in SUPPORTED_EXTENSIONS.items():
        if lower.endswith(ext):
            return file_type
    return None


def _decode_text(data: bytes) -> str:
    """优先 UTF-8，失败则尝试 GBK，最后宽松解码。"""
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def extract_text(file_bytes: bytes, filename: str) -> str:
    """把上传文件提取为纯文本。"""
    file_type = get_file_type(filename)
    if not file_type:
        raise ValueError("不支持的文件类型，仅支持 txt / md / pdf / docx")

    if file_type in ("txt", "markdown"):
        return _decode_text(file_bytes)

    if file_type == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(file_bytes))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)

    if file_type == "docx":
        import docx

        document = docx.Document(BytesIO(file_bytes))
        return "\n".join(p.text for p in document.paragraphs)

    raise ValueError(f"暂不支持解析类型：{file_type}")


def chunk_text(
    text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_OVERLAP
) -> list[str]:
    """把文本切成带重叠的 chunk，按自然分隔符递归断开。"""
    text = re.sub(r"\r\n?", "\n", text or "").strip()
    if not text:
        return []
    if chunk_size <= 0:
        return [text]

    overlap = max(0, min(overlap, chunk_size - 1))
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        length_function=len,
        keep_separator=True,
    )
    return [chunk.strip() for chunk in splitter.split_text(text) if chunk.strip()]
