import time

from config import FETCH_DELAY_SECONDS
from rag.ingest.chunk import chunk_sections
from rag.ingest.fetch import fetch_html
from rag.ingest.parse import parse_sections
from rag.ingest.sources import SOURCES


def build_chunks(sources=SOURCES, fetch=fetch_html, delay: float = FETCH_DELAY_SECONDS):
    chunks = []
    for number, source in enumerate(sources):
        if number:
            time.sleep(delay)
        html = fetch(source.url)
        sections = parse_sections(html, source.title)
        chunks.extend(chunk_sections(source, sections))
    return chunks


if __name__ == "__main__":
    for chunk in build_chunks():
        words = len(chunk.chunk_text.split())
        print(f"{chunk.source_id:15} {chunk.chunk_id} {words:4}w  {chunk.heading}")
