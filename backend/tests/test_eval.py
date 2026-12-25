import pytest

from eval.files import load_snapshot, read_questions, save_snapshot, split_ids, write_rows
from eval.metrics import first_hit_rank, recall_at_k, summarize, wilson_interval
from eval.run_eval import format_report, score
from eval.run_retrieval import result_fields, run
from rag.retrieval.retrieve import BM25Retriever
from rag.schema import Chunk


def chunk(chunk_id, heading, text):
    return Chunk(chunk_id, "terms", "https://www.lafitness.com/Pages/TermsAndConditions.aspx", heading, text)


CHUNKS = [
    chunk("freeze1", "Suspend My Membership", "Monthly members may freeze for a fee of $10 per month."),
    chunk("cancel1", "Cancel My Membership", "Mail written notice of cancellation to the PO Box."),
    chunk("guest01", "Guest Pass", "Guests must be at least 16 years of age and show a picture ID."),
]


def test_bm25_ranks_the_matching_chunk_first():
    found = BM25Retriever(CHUNKS, top_k=3).retrieve("How much does it cost to freeze my membership?")
    assert found[0].chunk_id == "freeze1"


def test_bm25_returns_at_most_top_k_and_nothing_without_overlap():
    retriever = BM25Retriever(CHUNKS, top_k=1)
    assert len(retriever.retrieve("membership")) == 1
    assert retriever.retrieve("zzz qqq") == []


def test_snapshot_round_trips(tmp_path):
    path = tmp_path / "chunks.csv"
    tricky = chunk("multi1", "Heading, with comma", 'Line one "quoted"\nLine two ’curly’')
    save_snapshot([*CHUNKS, tricky], path)
    assert load_snapshot(path) == [*CHUNKS, tricky]


def test_snapshot_file_has_only_the_four_columns(tmp_path):
    path = tmp_path / "chunks.csv"
    save_snapshot(CHUNKS, path)
    header = path.read_text(encoding="utf-8-sig").splitlines()[0]
    assert header == "chunk_id,source_id,heading,chunk_text"


def test_split_ids_accepts_common_separators():
    assert split_ids("a1; b2|c3, d4 e5") == ["a1", "b2", "c3", "d4", "e5"]
    assert split_ids("") == []


def test_read_questions_parses_gold_and_numbers_missing_ids(tmp_path):
    path = tmp_path / "questions.csv"
    write_rows(path, ["question", "gold_chunk_ids"], [
        {"question": "Can I freeze?", "gold_chunk_ids": "freeze1;cancel1"},
        {"question": "Is there a juice bar?", "gold_chunk_ids": ""},
    ])
    questions = read_questions(path, {"freeze1", "cancel1"})
    assert questions == [
        {"question_id": "1", "question": "Can I freeze?", "gold": ["freeze1", "cancel1"]},
        {"question_id": "2", "question": "Is there a juice bar?", "gold": []},
    ]


def test_read_questions_rejects_chunk_ids_not_in_the_snapshot(tmp_path):
    path = tmp_path / "questions.csv"
    write_rows(path, ["question_id", "question", "gold_chunk_ids"], [
        {"question_id": "q1", "question": "Can I freeze?", "gold_chunk_ids": "made_up"},
    ])
    with pytest.raises(ValueError, match="made_up"):
        read_questions(path, {"freeze1"})


def test_run_writes_top_chunks_with_text():
    questions = [{"question_id": "q1", "question": "freeze fee per month", "gold": ["freeze1"]}]
    row = run(BM25Retriever(CHUNKS, top_k=2), questions, top_k=2)[0]
    assert set(row) == set(result_fields(2))
    assert row["chunk_1_id"] == "freeze1"
    assert "$10 per month" in row["chunk_1_text"]


def test_metrics():
    assert first_hit_rank(["a", "b", "c"], {"c", "x"}) == 3
    assert first_hit_rank(["a"], {"x"}) is None
    summary = summarize([1, 2, None, 3], ks=[1, 3])
    assert summary["hits"] == {1: 1, 3: 3}
    assert summary["mrr"] == pytest.approx((1 + 1 / 2 + 1 / 3) / 4)
    low, high = wilson_interval(50, 100)
    assert low == pytest.approx(0.404, abs=0.001)
    assert high == pytest.approx(0.596, abs=0.001)


def test_recall_at_k():
    assert recall_at_k(["a", "x", "b"], {"a", "b", "c"}, 3) == pytest.approx(2 / 3)
    assert recall_at_k(["a", "x", "b"], {"a", "b", "c"}, 1) == pytest.approx(1 / 3)
    assert recall_at_k([], {"a"}, 3) == 0


def test_score_skips_unanswerable_and_lists_misses():
    questions = [
        {"question_id": "q1", "question": "a", "gold": ["freeze1"]},
        {"question_id": "q2", "question": "b", "gold": ["guest01"]},
        {"question_id": "q3", "question": "c", "gold": []},
    ]
    results = [
        {"question_id": "q1", "retrieved_chunk_ids": "cancel1;freeze1"},
        {"question_id": "q2", "retrieved_chunk_ids": "cancel1"},
        {"question_id": "q3", "retrieved_chunk_ids": "cancel1"},
    ]
    summary = score(questions, results, top_k=3)
    assert summary["n"] == 2
    assert summary["hits"] == {1: 0, 2: 1, 3: 1}
    assert summary["unanswerable"] == 1
    assert summary["missed"] == ["q2"]


def test_score_reports_recall_and_incomplete_questions():
    questions = [
        {"question_id": "q1", "question": "a", "gold": ["freeze1", "cancel1"]},
        {"question_id": "q2", "question": "b", "gold": ["guest01", "freeze1"]},
        {"question_id": "q3", "question": "c", "gold": ["guest01"]},
    ]
    results = [
        {"question_id": "q1", "retrieved_chunk_ids": "freeze1;cancel1;guest01"},
        {"question_id": "q2", "retrieved_chunk_ids": "guest01;cancel1"},
        {"question_id": "q3", "retrieved_chunk_ids": "cancel1"},
    ]
    summary = score(questions, results, top_k=3)
    assert summary["recall"][3] == pytest.approx((1 + 0.5 + 0) / 3)
    assert summary["all_found"] == {1: 0, 2: 1, 3: 1}
    assert summary["hits"][3] == 2
    assert summary["incomplete"] == ["q2"]
    assert summary["missed"] == ["q3"]


def test_score_requires_a_result_for_every_question():
    questions = [{"question_id": "q1", "question": "a", "gold": ["freeze1"]}]
    with pytest.raises(ValueError, match="q1"):
        score(questions, [])


def test_report_lists_the_metrics_and_the_failed_questions():
    questions = [
        {"question_id": "q1", "question": "a", "gold": ["freeze1"]},
        {"question_id": "q2", "question": "b", "gold": ["guest01"]},
    ]
    results = [
        {"question_id": "q1", "retrieved_chunk_ids": "freeze1"},
        {"question_id": "q2", "retrieved_chunk_ids": "cancel1"},
    ]
    text = format_report("bm25", score(questions, results, top_k=3))
    assert "Method: bm25" in text
    assert "Hit@1: 0.500  (1/2" in text
    assert "Missed, no gold chunk in the top 3: q2" in text
