"""Fetch the pages once and freeze the chunks as the evaluation snapshot.

Run from backend/: python -m eval.export_chunks
"""

from eval.files import SNAPSHOT_PATH, save_snapshot
from rag.ingest.build import build_chunks

if __name__ == "__main__":
    chunks = build_chunks()
    save_snapshot(chunks)
    print(f"Wrote {len(chunks)} chunks to {SNAPSHOT_PATH}")
