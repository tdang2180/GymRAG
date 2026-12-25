"""Score a results file against the questions file.

Run from backend/: python -m eval.run_eval --method bm25
Prints the scores and saves them to eval/results/<method>_scores.txt.
"""

import argparse

from config import EVAL_TOP_K
from eval.files import QUESTIONS_PATH, RESULTS_DIR, load_snapshot, read_questions, read_rows, split_ids
from eval.metrics import first_hit_rank, recall_at_k, summarize, wilson_interval


def score(questions: list[dict], results: list[dict], top_k: int = EVAL_TOP_K):
    retrieved = {row["question_id"]: split_ids(row["retrieved_chunk_ids"]) for row in results}
    missing = [q["question_id"] for q in questions if q["question_id"] not in retrieved]
    if missing:
        raise ValueError(f"No results for questions: {missing}")

    answerable = [q for q in questions if q["gold"]]
    ranks = [first_hit_rank(retrieved[q["question_id"]][:top_k], set(q["gold"])) for q in answerable]
    ks = list(range(1, top_k + 1))
    summary = summarize(ranks, ks)
    recalls = {
        k: [recall_at_k(retrieved[q["question_id"]], set(q["gold"]), k) for q in answerable]
        for k in ks
    }
    summary["recall"] = {k: sum(r) / len(r) if r else 0.0 for k, r in recalls.items()}
    summary["all_found"] = {k: sum(1 for value in r if value == 1) for k, r in recalls.items()}
    summary["unanswerable"] = len(questions) - len(answerable)
    summary["missed"] = [q["question_id"] for q, rank in zip(answerable, ranks) if rank is None]
    summary["incomplete"] = [
        q["question_id"] for q, value in zip(answerable, recalls[top_k]) if 0 < value < 1
    ]
    return summary


def format_report(method: str, summary: dict):
    n = summary["n"]
    lines = [
        f"Method: {method}",
        f"Answerable questions scored: {n}",
        f"Unanswerable questions (not scored yet): {summary['unanswerable']}",
        "",
        "Hit@k: share of questions with at least one gold chunk in the top k",
    ]
    for k, hits in summary["hits"].items():
        low, high = wilson_interval(hits, n)
        rate = hits / n if n else 0.0
        lines.append(f"  Hit@{k}: {rate:.3f}  ({hits}/{n}, 95% CI {low:.3f} to {high:.3f})")
    lines += [
        f"  MRR@{max(summary['hits'])}: {summary['mrr']:.3f}  (average of 1/rank of the first gold chunk; 0 if missed)",
        "",
        "Recall@k: average share of each question's gold chunks found in the top k",
    ]
    for k, recall in summary["recall"].items():
        found = summary["all_found"][k]
        low, high = wilson_interval(found, n)
        lines.append(
            f"  Recall@{k}: {recall:.3f}  | all gold found: {found}/{n} (95% CI {low:.3f} to {high:.3f})"
        )
    lines += [
        "",
        f"Missed, no gold chunk in the top {max(summary['hits'])}: {', '.join(summary['missed']) or 'none'}",
        f"Incomplete, some gold chunks missing: {', '.join(summary['incomplete']) or 'none'}",
        "",
        "Notes",
        "  The 95% CI shows the uncertainty from having only a few questions; overlapping intervals",
        "  between two methods mean the difference may be noise.",
        "  Questions were written by an LLM from the chunks, so they may reuse the chunk's wording",
        "  and score higher than real user questions would.",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", default="bm25")
    args = parser.parse_args()

    known_ids = {c.chunk_id for c in load_snapshot()}
    questions = read_questions(QUESTIONS_PATH, known_ids)
    results = read_rows(RESULTS_DIR / f"{args.method}.csv")
    text = format_report(args.method, score(questions, results))
    path = RESULTS_DIR / f"{args.method}_scores.txt"
    path.write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"\nSaved to {path}")
