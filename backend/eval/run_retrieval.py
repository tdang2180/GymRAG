"""Retrieve the top chunks for every question, from the snapshot, into a readable CSV.

Run from backend/: python -m eval.run_retrieval --method bm25
"""

import argparse

from config import EVAL_TOP_K
from eval.files import QUESTIONS_PATH, RESULTS_DIR, join_ids, load_snapshot, read_questions, write_rows
from rag.retrieval.embeddings import Embedder
from rag.retrieval.retrieve import BM25Retriever, HybridRetriever, VectorRetriever

METHODS = ["bm25", "vector", "hybrid"]
NO_CUTOFF = -1.0  # cosine similarity is never below this, so ranking is scored on its own


def make_retriever(method: str, chunks: list, top_k: int, embedder: Embedder | None):
    if method == "bm25":
        return BM25Retriever(chunks, top_k)
    if method == "vector":
        return VectorRetriever(chunks, embedder, top_k, min_similarity=NO_CUTOFF)
    return HybridRetriever(chunks, embedder, top_k, min_similarity=NO_CUTOFF)


def result_fields(top_k: int):
    fields = ["question_id", "question", "retrieved_chunk_ids"]
    for rank in range(1, top_k + 1):
        fields += [f"chunk_{rank}_id", f"chunk_{rank}_heading", f"chunk_{rank}_text"]
    return fields


def run(retriever, questions: list[dict], top_k: int = EVAL_TOP_K):
    rows = []
    for question in questions:
        found = retriever.retrieve(question["question"])
        row = {
            "question_id": question["question_id"],
            "question": question["question"],
            "retrieved_chunk_ids": join_ids(c.chunk_id for c in found),
        }
        for rank in range(1, top_k + 1):
            chunk = found[rank - 1] if rank <= len(found) else None
            row[f"chunk_{rank}_id"] = chunk.chunk_id if chunk else ""
            row[f"chunk_{rank}_heading"] = chunk.heading if chunk else ""
            row[f"chunk_{rank}_text"] = chunk.chunk_text if chunk else ""
        rows.append(row)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=METHODS, default="bm25")
    args = parser.parse_args()

    chunks = load_snapshot()
    questions = read_questions(QUESTIONS_PATH, {c.chunk_id for c in chunks})
    path = RESULTS_DIR / f"{args.method}.csv"
    retriever = make_retriever(args.method, chunks, EVAL_TOP_K, Embedder())
    write_rows(path, result_fields(EVAL_TOP_K), run(retriever, questions))
    print(f"Wrote {len(questions)} results to {path}")
