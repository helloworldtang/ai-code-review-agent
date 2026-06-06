import re
from typing import List


def split_diff_by_file(diff_text: str) -> List[str]:
    """Split unified diff into per-file chunks."""
    if not diff_text or not diff_text.strip():
        return []

    parts = re.split(r"(?=^diff --git )", diff_text, flags=re.MULTILINE)
    return [p for p in parts if p.strip()]


def merge_chunks(file_diffs: List[str], chunk_size: int = 4000, chunk_overlap: int = 200) -> List[str]:
    """Merge small file diffs into chunks that fit within chunk_size, respecting file boundaries."""
    if not file_diffs:
        return []

    chunks: List[str] = []
    current = ""

    for fd in file_diffs:
        if len(current) + len(fd) > chunk_size and current:
            chunks.append(current)
            current = current[-chunk_overlap:] if chunk_overlap > 0 else ""
        current += fd

    if current.strip():
        chunks.append(current)

    return chunks if chunks else (["".join(file_diffs)] if file_diffs else [])


def split_diff(diff_text: str, chunk_size: int = 4000, chunk_overlap: int = 200) -> List[str]:
    """Split a full diff into reviewable chunks, respecting file boundaries."""
    file_diffs = split_diff_by_file(diff_text)
    return merge_chunks(file_diffs, chunk_size, chunk_overlap)
