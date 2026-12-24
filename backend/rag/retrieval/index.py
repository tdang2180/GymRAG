import logging
import threading
import time

from config import INDEX_RETRY_SECONDS, RETRIEVAL_TOP_K
from rag.retrieval.embeddings import Embedder
from rag.ingest.build import build_chunks
from rag.retrieval.retrieve import VectorRetriever

logger = logging.getLogger(__name__)


def build_retriever(embedder: Embedder, chunks_builder=build_chunks):
    """Fetch the pages, chunk them, embed the chunks, and index them in memory.

    The app uses vector search because it scored best in the eval; BM25 and hybrid
    are kept for the comparison there.
    """
    chunks = chunks_builder()
    if not chunks:
        raise RuntimeError("Ingestion produced no chunks")
    return VectorRetriever(chunks, embedder, RETRIEVAL_TOP_K)


class IndexStore:
    """Holds the current retriever in memory and refreshes it after a while.

    The first call builds the index and everyone waits for it. After the TTL,
    the old index keeps serving while one background thread builds a new one;
    if that build fails, the old index stays and is retried later.
    """

    def __init__(self, build, ttl_seconds: float, retry_seconds: float = INDEX_RETRY_SECONDS):
        self._build = build
        self._ttl = ttl_seconds
        self._retry = retry_seconds
        self._lock = threading.Lock()
        self._retriever = None
        self._refresh_at = 0.0
        self._refreshing = False

    def get(self):
        with self._lock:
            if self._retriever is None:
                self._retriever = self._build()
                self._refresh_at = time.monotonic() + self._ttl
            elif time.monotonic() >= self._refresh_at and not self._refreshing:
                self._refreshing = True
                threading.Thread(target=self._refresh, daemon=True).start()
            return self._retriever

    def _refresh(self):
        try:
            retriever = self._build()
        except Exception:
            logger.exception("Index refresh failed; keeping the old index")
            next_refresh = time.monotonic() + self._retry
            retriever = None
        else:
            next_refresh = time.monotonic() + self._ttl
        with self._lock:
            if retriever is not None:
                self._retriever = retriever
            self._refresh_at = next_refresh
            self._refreshing = False
