"""中文全文检索分词辅助。

把原文用 jieba 切成词、空格拼接，供 PostgreSQL 的 to_tsvector('simple', ...) 使用
（simple 会把每个空格分隔的词当成一个词元，并记录位置）。
未安装 jieba 时退化为原文返回（仍可索引，但中文切分效果差）。
"""

from __future__ import annotations


def segment_for_search(content: str | None) -> str:
    text = content or ""
    try:
        import jieba
    except ImportError:
        return text
    return " ".join(tok.strip() for tok in jieba.cut(text) if tok.strip())
