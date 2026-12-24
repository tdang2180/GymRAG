from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    """One searchable piece of a source page."""

    chunk_id: str
    source_id: str
    source_url: str
    heading: str
    chunk_text: str


@dataclass(frozen=True)
class RetrievedChunk:
    """A chunk returned by retrieval, with just what answering and the UI need."""

    chunk_id: str
    source_url: str
    heading: str
    chunk_text: str
    score: float = 0.0
