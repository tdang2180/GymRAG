from collections import Counter
from hashlib import sha1

from config import MAX_CHUNK_WORDS
from rag.ingest.parse import Section
from rag.ingest.sources import Source
from rag.schema import Chunk


def _split(paragraphs: list[str], max_words: int):
    """Group paragraphs into pieces under max_words, breaking only between paragraphs."""
    pieces = []
    current = []
    words = 0
    for paragraph in paragraphs:
        count = len(paragraph.split())
        if current and words + count > max_words:
            pieces.append("\n".join(current))
            current = []
            words = 0
        current.append(paragraph)
        words += count
    if current:
        pieces.append("\n".join(current))
    return pieces


def chunk_sections(
    source: Source,
    sections: list[Section],
    max_words: int = MAX_CHUNK_WORDS,
):
    chunks = []
    seen = Counter()  # headings can repeat on one page, so number each occurrence
    for section in sections:
        heading = f"{source.heading_prefix} > {section.heading}" if source.heading_prefix else section.heading
        for text in _split(section.paragraphs, max_words):
            index = seen[heading]
            seen[heading] += 1
            key = f"{source.source_id}|{heading}|{index}"
            chunks.append(
                Chunk(
                    chunk_id=sha1(key.encode()).hexdigest()[:12],
                    source_id=source.source_id,
                    source_url=source.url,
                    heading=heading,
                    chunk_text=text,
                )
            )
    return chunks
