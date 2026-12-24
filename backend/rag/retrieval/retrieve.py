import re
from typing import Protocol

import numpy as np
from rank_bm25 import BM25Okapi

from config import MIN_SIMILARITY, RRF_K
from rag.retrieval.embeddings import Embedder
from rag.schema import Chunk, RetrievedChunk

STOPWORDS = frozenset(
    "a an and are as at be but by can do does for from how i if in is it its me my of on "
    "or our so that the their there this to was we what when where which who why will "
    "with you your".split()
)


class Retriever(Protocol):
    """Anything that turns a question into the chunks worth answering from.

    An implementation returns an empty list when nothing is relevant enough
    (the no-answer threshold), and the pipeline then skips the LLM.
    """

    def retrieve(self, question: str): ...


def tokenize(text: str):
    return [word for word in re.findall(r"\w+", text.lower()) if word not in STOPWORDS]


def search_text(chunk: Chunk):
    """What both indexes see: the heading carries context the body text may lack."""
    return f"{chunk.heading}\n{chunk.chunk_text}"


def _retrieved(chunk: Chunk, score: float):
    return RetrievedChunk(
        chunk_id=chunk.chunk_id,
        source_url=chunk.source_url,
        heading=chunk.heading,
        chunk_text=chunk.chunk_text,
        score=float(score),
    )


class _BM25Index:
    def __init__(self, chunks: list[Chunk]):
        self._index = BM25Okapi([tokenize(search_text(c)) for c in chunks])

    def scores(self, question: str):
        return np.asarray(self._index.get_scores(tokenize(question)))


class _VectorIndex:
    """Every chunk's embedding in one numpy array, built once and kept in memory."""

    def __init__(self, chunks: list[Chunk], embedder: Embedder):
        self._embedder = embedder
        self._vectors = embedder.embed_documents([search_text(c) for c in chunks])

    def cosine_similarities(self, question: str):
        # All vectors have length 1, so the dot product with each chunk is its cosine similarity.
        return self._vectors @ self._embedder.embed_query(question)


class BM25Retriever:
    """Keyword ranking."""

    def __init__(self, chunks: list[Chunk], top_k: int):
        self._chunks = chunks
        self._top_k = top_k
        self._bm25 = _BM25Index(chunks)

    def retrieve(self, question: str):
        scores = self._bm25.scores(question)
        order = np.argsort(-scores, kind="stable")[: self._top_k]
        return [_retrieved(self._chunks[i], scores[i]) for i in order if scores[i] > 0]


class VectorRetriever:
    """Meaning-based ranking by cosine similarity, with the no-answer cutoff."""

    def __init__(
        self,
        chunks: list[Chunk],
        embedder: Embedder,
        top_k: int,
        min_similarity: float = MIN_SIMILARITY,
    ):
        self._chunks = chunks
        self._top_k = top_k
        self._min_similarity = min_similarity
        self._vectors = _VectorIndex(chunks, embedder)

    def retrieve(self, question: str):
        similarities = self._vectors.cosine_similarities(question)
        order = np.argsort(-similarities, kind="stable")[: self._top_k]
        if similarities[order[0]] < self._min_similarity:
            return []
        return [_retrieved(self._chunks[i], similarities[i]) for i in order]


class HybridRetriever:
    """BM25 and vector rankings merged with reciprocal rank fusion (RRF).

    RRF scores only reflect rank, so they cannot say whether anything is
    relevant. The no-answer cutoff uses the best cosine similarity instead.
    """

    def __init__(
        self,
        chunks: list[Chunk],
        embedder: Embedder,
        top_k: int,
        min_similarity: float = MIN_SIMILARITY,
    ):
        self._chunks = chunks
        self._top_k = top_k
        self._min_similarity = min_similarity
        self._bm25 = _BM25Index(chunks)
        self._vectors = _VectorIndex(chunks, embedder)

    def retrieve(self, question: str):
        similarities = self._vectors.cosine_similarities(question)
        if similarities.max() < self._min_similarity:
            return []

        fused = np.zeros(len(self._chunks))
        for rank, i in enumerate(np.argsort(-similarities, kind="stable"), start=1):
            fused[i] += 1 / (RRF_K + rank)
        keyword_scores = self._bm25.scores(question)
        for rank, i in enumerate(np.argsort(-keyword_scores, kind="stable"), start=1):
            if keyword_scores[i] > 0:  # no keyword overlap means no vote
                fused[i] += 1 / (RRF_K + rank)

        order = np.argsort(-fused, kind="stable")[: self._top_k]
        return [_retrieved(self._chunks[i], fused[i]) for i in order]
