import numpy as np
from sentence_transformers import SentenceTransformer

from config import EMBEDDING_MODEL, QUERY_PROMPT


class Embedder:
    """Turns text into unit-length vectors, so cosine similarity is a dot product."""

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        self._model_name = model_name
        self._model: SentenceTransformer | None = None

    @property
    def model(self):
        # Loaded on first use: the weights are large and slow to load.
        if self._model is None:
            self._model = SentenceTransformer(self._model_name, model_kwargs={"dtype": "float32"})
        return self._model

    def embed_documents(self, texts: list[str]):
        # Documents get no instruction prefix. The progress bar goes to the server log.
        return np.asarray(
            self.model.encode(
                texts, batch_size=8, normalize_embeddings=True, show_progress_bar=True
            )
        )

    def embed_query(self, text: str):
        # Queries need the model's retrieval instruction in front of them.
        return np.asarray(self.model.encode(text, prompt=QUERY_PROMPT, normalize_embeddings=True))
