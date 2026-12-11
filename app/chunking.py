"""Split markdown documents into section-aware overlapping word chunks."""


def split_sections(markdown: str) -> list[tuple[str, str]]:
    """Split markdown into (section_heading, body) pairs."""
    sections: list[tuple[str, str]] = []
    heading = "General"
    lines: list[str] = []

    for line in markdown.splitlines():
        if line.startswith("## ") or line.startswith("### "):
            body = "\n".join(lines).strip()
            if body:
                sections.append((heading, body))
            heading = line.lstrip("#").strip()
            lines = []
        elif line.startswith("# "):
            continue
        else:
            lines.append(line)

    body = "\n".join(lines).strip()
    if body:
        sections.append((heading, body))
    return sections


def split_words(text: str, max_words: int = 120, overlap: int = 20) -> list[str]:
    """Cut long text into windows that share a few words at the edges."""
    if overlap >= max_words:
        raise ValueError("overlap must be smaller than max_words")
    words = text.split()
    pieces: list[str] = []
    start = 0
    while start < len(words):
        pieces.append(" ".join(words[start : start + max_words]))
        if start + max_words >= len(words):
            break
        start += max_words - overlap
    return pieces


def chunk_document(markdown: str, max_words: int = 120) -> list[tuple[str, str]]:
    """Split a markdown document into (section, chunk_text) pairs."""
    chunks: list[tuple[str, str]] = []
    for section, body in split_sections(markdown):
        for piece in split_words(body, max_words=max_words):
            chunks.append((section, piece))
    return chunks
