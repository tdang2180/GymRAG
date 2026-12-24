import asyncio
from typing import Protocol

from config import NO_ANSWER_MESSAGE
from rag.generation.prompts import build_prompt
from rag.retrieval.retrieve import Retriever
from rag.schema import RetrievedChunk

EXCERPT_CHARS = 300


class TextModel(Protocol):
    def stream(self, prompt: str): ...


def _source(chunk: RetrievedChunk):
    text = chunk.chunk_text.strip()
    # Build a short source citation excerpt from the chunk text.
    excerpt = text if len(text) <= EXCERPT_CHARS else text[:EXCERPT_CHARS].rstrip() + "..."
    return {
        "chunk_id": chunk.chunk_id,
        "source_url": chunk.source_url,
        "heading": chunk.heading,
        "excerpt": excerpt,
    }


async def answer(question: str, retriever: Retriever, model: TextModel):
    """Retrieve, then stream the answer as (event, data) pairs: sources, token..., done.

    When retrieval finds nothing relevant, the LLM is skipped entirely.
    """
    chunks = await asyncio.to_thread(retriever.retrieve, question)

    if not chunks:
        yield "token", NO_ANSWER_MESSAGE
        yield "done", {}
        return

    yield "sources", [_source(c) for c in chunks]
    async for piece in model.stream(build_prompt(question, chunks)):
        yield "token", piece
    yield "done", {}
