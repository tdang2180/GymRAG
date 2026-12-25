import threading
import time

import numpy as np
import pytest

from config import QUERY_PROMPT
from rag.retrieval import embeddings
from rag.retrieval.embeddings import Embedder
from rag.retrieval.index import IndexStore, build_retriever
from rag.retrieval.retrieve import BM25Retriever, HybridRetriever, VectorRetriever
from rag.schema import Chunk

# Words that mean the same thing share a dimension, like a real embedding model
# would, so a question can match a chunk without sharing any of its words.
CONCEPTS = {
    "pause": "freeze", "suspend": "freeze", "freeze": "freeze",
    "cancel": "cancel", "cancellation": "cancel", "quit": "cancel",
    "guest": "guest", "visitor": "guest",
    "photo": "photo", "id": "photo",
}
DIMENSIONS = ["freeze", "cancel", "guest", "photo"]


class FakeEmbedder:
    def _vector(self, text):
        words = [CONCEPTS.get(word) for word in text.lower().replace(".", " ").split()]
        counts = np.array([words.count(d) for d in DIMENSIONS], dtype=float)
        norm = np.linalg.norm(counts)
        return counts / norm if norm else counts

    def embed_documents(self, texts):
        return np.array([self._vector(t) for t in texts])

    def embed_query(self, text):
        return self._vector(text)


def chunk(chunk_id, heading, text):
    return Chunk(chunk_id, "faq", f"https://example.com/{chunk_id}", heading, text)


CHUNKS = [
    chunk("freeze1", "Suspend", "Monthly members may freeze for ten dollars."),
    chunk("cancel1", "Cancel", "Mail written cancellation notice to the PO Box."),
    chunk("guest01", "Guest Pass", "Guest must show photo id at the desk."),
]


def test_vector_retriever_finds_a_chunk_that_shares_no_words():
    found = VectorRetriever(CHUNKS, FakeEmbedder(), top_k=2).retrieve("pause my plan")
    assert found[0].chunk_id == "freeze1"
    assert len(found) == 2
    assert found[0].score > found[1].score


def test_bm25_cannot_find_it_but_hybrid_can():
    assert BM25Retriever(CHUNKS, top_k=3).retrieve("pause") == []
    found = HybridRetriever(CHUNKS, FakeEmbedder(), top_k=3).retrieve("pause")
    assert found[0].chunk_id == "freeze1"


def test_hybrid_ranks_a_chunk_both_methods_like_first():
    found = HybridRetriever(CHUNKS, FakeEmbedder(), top_k=3).retrieve("cancellation notice")
    assert found[0].chunk_id == "cancel1"


def test_hybrid_returns_at_most_top_k():
    assert len(HybridRetriever(CHUNKS, FakeEmbedder(), top_k=2).retrieve("guest")) == 2


@pytest.mark.parametrize("retriever_class", [VectorRetriever, HybridRetriever])
def test_no_answer_cutoff_returns_nothing_when_similarity_is_low(retriever_class):
    retriever = retriever_class(CHUNKS, FakeEmbedder(), top_k=3, min_similarity=0.5)
    assert retriever.retrieve("juice bar smoothies") == []
    assert retriever.retrieve("pause my plan") != []


def test_build_retriever_indexes_the_chunks():
    retriever = build_retriever(FakeEmbedder(), chunks_builder=lambda: CHUNKS)
    assert retriever.retrieve("pause")[0].chunk_id == "freeze1"


def test_build_retriever_rejects_an_empty_ingestion():
    with pytest.raises(RuntimeError):
        build_retriever(FakeEmbedder(), chunks_builder=lambda: [])


class Builds:
    """A build function that records its calls and can be told to fail."""

    def __init__(self):
        self.calls = 0
        self.fail = False

    def __call__(self):
        self.calls += 1
        if self.fail:
            raise RuntimeError("site is down")
        return object()


def wait_for(condition, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False


def test_index_is_built_once_and_reused():
    builds = Builds()
    store = IndexStore(builds, ttl_seconds=3600)
    first = store.get()
    assert store.get() is first
    assert builds.calls == 1


def test_state_goes_from_idle_to_building_to_ready():
    seen = []
    store = None

    def build():
        seen.append(store.state)  # read while the first build is running
        return object()

    store = IndexStore(build, ttl_seconds=3600)
    assert store.state == "idle"
    store.get()
    assert seen == ["building"]
    assert store.state == "ready"


def test_state_is_failed_after_a_failed_first_build_and_ready_after_the_retry():
    builds = Builds()
    builds.fail = True
    store = IndexStore(builds, ttl_seconds=3600)
    with pytest.raises(RuntimeError):
        store.get()
    assert store.state == "failed"
    builds.fail = False
    store.get()
    assert store.state == "ready"


def test_concurrent_first_requests_share_one_build():
    builds = Builds()
    store = IndexStore(builds, ttl_seconds=3600)
    results = []
    threads = [threading.Thread(target=lambda: results.append(store.get())) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert builds.calls == 1
    assert len({id(r) for r in results}) == 1


def test_expired_index_keeps_serving_while_a_new_one_builds_in_the_background():
    builds = Builds()
    store = IndexStore(builds, ttl_seconds=0)
    first = store.get()
    assert store.get() is first  # served immediately, refresh started behind it
    assert wait_for(lambda: store.get() is not first)


def test_failed_refresh_keeps_the_old_index():
    builds = Builds()
    store = IndexStore(builds, ttl_seconds=0, retry_seconds=3600)
    first = store.get()
    builds.fail = True
    store.get()
    assert wait_for(lambda: builds.calls >= 2)
    time.sleep(0.05)
    assert store.get() is first


def test_failed_first_build_raises_and_the_next_request_retries():
    builds = Builds()
    builds.fail = True
    store = IndexStore(builds, ttl_seconds=3600)
    with pytest.raises(RuntimeError):
        store.get()
    builds.fail = False
    assert store.get() is not None
    assert builds.calls == 2


class FakeSentenceTransformer:
    def __init__(self, name):
        self.name = name
        self.calls = []

    def encode(self, texts, **kwargs):
        self.calls.append(kwargs)
        return np.ones((len(texts), 2)) if isinstance(texts, list) else np.ones(2)


def test_embedder_prefixes_queries_but_not_documents(monkeypatch):
    monkeypatch.setattr(embeddings, "SentenceTransformer", FakeSentenceTransformer)
    embedder = Embedder("fake-model")
    assert embedder._model is None  # not loaded until used
    embedder.embed_documents(["a", "b"])
    embedder.embed_query("q")
    document_call, query_call = embedder.model.calls
    assert "prompt" not in document_call
    assert query_call["prompt"] == QUERY_PROMPT
    assert document_call["normalize_embeddings"] and query_call["normalize_embeddings"]
