import csv
import re
from pathlib import Path

from rag.ingest.sources import SOURCES
from rag.schema import Chunk

# The snapshot keeps only what retrieval and question writing need.
SNAPSHOT_FIELDS = ["chunk_id", "source_id", "heading", "chunk_text"]
EVAL_DIR = Path(__file__).parent
SNAPSHOT_PATH = EVAL_DIR / "snapshot" / "chunks.csv"
QUESTIONS_PATH = EVAL_DIR / "questions" / "questions.csv"
RESULTS_DIR = EVAL_DIR / "results"


def split_ids(value: str | None):
    """Accept "a1;b2", "a1|b2", "a1, b2", or "a1 b2", since LLM output varies."""
    return [chunk_id for chunk_id in re.split(r"[;|,\s]+", value or "") if chunk_id]


def join_ids(ids):
    return ";".join(ids)


def read_rows(path: Path):
    # utf-8-sig reads files with or without the BOM that Excel adds.
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_rows(path: Path, fieldnames: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    # The BOM makes Excel open the file as UTF-8, so quotes like ’ display correctly.
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def save_snapshot(chunks: list[Chunk], path: Path = SNAPSHOT_PATH):
    write_rows(path, SNAPSHOT_FIELDS, [{name: getattr(c, name) for name in SNAPSHOT_FIELDS} for c in chunks])


def load_snapshot(path: Path = SNAPSHOT_PATH):
    urls = {source.source_id: source.url for source in SOURCES}
    return [
        Chunk(
            chunk_id=row["chunk_id"],
            source_id=row["source_id"],
            source_url=urls.get(row["source_id"], ""),
            heading=row["heading"],
            chunk_text=row["chunk_text"],
        )
        for row in read_rows(path)
    ]


def read_questions(path: Path, known_ids: set[str]):
    """Questions with their acceptable chunk ids; an empty gold set means unanswerable."""
    questions = []
    for number, row in enumerate(read_rows(path), start=1):
        question_id = (row.get("question_id") or "").strip() or str(number)
        gold = split_ids(row.get("gold_chunk_ids"))
        unknown = [chunk_id for chunk_id in gold if chunk_id not in known_ids]
        if unknown:
            raise ValueError(f"Question {question_id} cites chunk ids not in the snapshot: {unknown}")
        questions.append({"question_id": question_id, "question": row["question"].strip(), "gold": gold})
    return questions
