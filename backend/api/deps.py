from functools import lru_cache

from config import INDEX_TTL_SECONDS
from rag.retrieval.embeddings import Embedder
from rag.generation.model import Model
from rag.retrieval.index import IndexStore, build_retriever

# lru_cache keeps one instance of each for the whole process, so the embedding
# model loads once and the index is shared by every request.


@lru_cache
def get_embedder():
    return Embedder()


@lru_cache
def get_index_store():
    return IndexStore(lambda: build_retriever(get_embedder()), INDEX_TTL_SECONDS)


def get_retriever():
    return get_index_store().get()


@lru_cache
def get_model():
    return Model()
