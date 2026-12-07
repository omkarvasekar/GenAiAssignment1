"""PDF text extraction utilities for scientific paper pairs."""

from __future__ import annotations

import re
from pathlib import Path
from pypdf import PdfReader


def read_pdf_pages(pdf_path: Path) -> list[str]:
    """Extract raw text for each page of a PDF."""
    reader = PdfReader(str(pdf_path))
    return [(page.extract_text() or "").strip() for page in reader.pages]


def _clean_whitespace(text: str) -> str:
    """Normalize ligatures, line breaks, and excessive spaces while preserving flow."""
    ligatures = {
        "\ufb00": "ff",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
    }
    for lig, replacement in ligatures.items():
        text = text.replace(lig, replacement)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"-\n(?=[a-z])", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_abstract(pages: list[str]) -> str:
    """Extract title/header context and the Abstract from pages 1-2."""
    front_text = "\n\n".join(pages[:2])
    cleaned = _clean_whitespace(front_text)

    abs_match = re.search(
        r"(?:^|\n)\s*(?:Abstract\b[:.\s]*|★\s*Equal contributions?\s*\n)(.*?)(?=\n\s*(?:1[\.\s]+Introduction|I\.\s+Introduction|Introduction\b|Keywords\b|Categories\b|Preprint\.|arXiv:|∗\s*Equal contribution|Equal contribution))",
        cleaned,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if abs_match:
        abstract_body = abs_match.group(1).strip()
        title_block = cleaned[: abs_match.start()].strip()
        title_lines = [line.strip() for line in title_block.splitlines() if line.strip()][:6]
        header = " | ".join(title_lines)
        return f"Header: {header}\nAbstract: {abstract_body}"

    # Fallback: return the first 2,200 characters of page 1 if Abstract heading is formatted unusually.
    fallback = _clean_whitespace(pages[0])[:2200]
    return fallback


def extract_relevant_sections(pages: list[str], max_chars: int = 8500) -> str:
    """Extract abstract plus early introduction, method/section-2, and discussion excerpts."""
    abstract = extract_abstract(pages)
    full_cleaned = _clean_whitespace("\n\n".join(pages))

    intro_chunk = ""
    intro_match = re.search(
        r"(?:^|\n)\s*(?:1[\.\s]+Introduction|Introduction)\b",
        full_cleaned,
        flags=re.IGNORECASE,
    )
    if intro_match:
        intro_chunk = full_cleaned[intro_match.start() : intro_match.start() + 2600].strip()

    sec2_chunk = ""
    sec2_match = re.search(
        r"(?:^|\n)\s*2[\.\s]+[A-Z][^\n]{3,80}",
        full_cleaned,
    )
    if sec2_match:
        sec2_chunk = full_cleaned[sec2_match.start() : sec2_match.start() + 2200].strip()

    conclusion_chunk = ""
    concl_match = re.search(
        r"(?:^|\n)\s*(?:\d+[\.\s]+(?:Discussion|Conclusion|Conclusions|Limitations|Summary)|Conclusion[s]?|Discussion)\b",
        full_cleaned,
        flags=re.IGNORECASE,
    )
    if concl_match:
        conclusion_chunk = full_cleaned[concl_match.start() : concl_match.start() + 2200].strip()

    parts = [abstract]
    if intro_chunk:
        parts.append(f"[Introduction Excerpt]\n{intro_chunk}")
    if sec2_chunk and sec2_chunk not in intro_chunk:
        parts.append(f"[Section 2 / Methodology Excerpt]\n{sec2_chunk}")
    if conclusion_chunk and conclusion_chunk not in "\n".join(parts):
        parts.append(f"[Discussion / Conclusion Excerpt]\n{conclusion_chunk}")
    return "\n\n".join(parts)[:max_chars].strip()


def load_pair_texts(pair_dir: Path, input_mode: str = "abstracts") -> tuple[str, str]:
    """Load Paper A and Paper B text for a pair directory using the chosen mode."""
    paper_a_pages = read_pdf_pages(pair_dir / "PaperA.pdf")
    paper_b_pages = read_pdf_pages(pair_dir / "PaperB.pdf")

    if input_mode == "abstracts":
        return extract_abstract(paper_a_pages), extract_abstract(paper_b_pages)
    if input_mode == "sections":
        return (
            extract_relevant_sections(paper_a_pages),
            extract_relevant_sections(paper_b_pages),
        )
    raise ValueError(f"Unsupported input_mode: {input_mode}")
