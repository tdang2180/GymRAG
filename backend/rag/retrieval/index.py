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
    started = time.perf_counter()
    chunks = chunks_builder()
    if not chunks:
        raise RuntimeError("Ingestion produced no chunks")
    fetched = time.perf_counter()

    # The embedding model loads on first use, so a cold start includes loading it.
    retriever = VectorRetriever(chunks, embedder, RETRIEVAL_TOP_K)
    finished = time.perf_counter()
    logger.info(
        "Index built: %d chunks; fetch and chunk %.1fs, embed %.1fs, total %.1fs",
        len(chunks),
        fetched - started,
        finished - fetched,
        finished - started,
    )
    return retriever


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
        self._building = False  # the first build is running
        self._failed = False  # the first build failed and has not been retried yet

    @property
    def state(self):
        """"ready", "building" (first build running), "failed", or "idle" (not started).

        Reads flags without the lock, so it answers right away even while the first
        build holds the lock. A refresh of an existing index still reports "ready".
        """
        if self._retriever is not None:
            return "ready"
        if self._building:
            return "building"
        return "failed" if self._failed else "idle"

    def get(self):
        with self._lock:
            if self._retriever is None:
                self._building = True
                try:
                    self._retriever = self._build()
                except Exception:
                    self._failed = True
                    raise
                finally:
                    self._building = False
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
