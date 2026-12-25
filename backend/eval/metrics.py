from math import sqrt


def first_hit_rank(retrieved: list[str], gold: set[str]):
    """1-based rank of the first acceptable chunk, or None if none was retrieved."""
    for rank, chunk_id in enumerate(retrieved, start=1):
        if chunk_id in gold:
            return rank
    return None


def recall_at_k(retrieved: list[str], gold: set[str], k: int):
    """Share of the question's gold chunks that appear in the top k."""
    return len(set(retrieved[:k]) & gold) / len(gold)


def wilson_interval(successes: int, n: int, z: float = 1.96):
    """95% confidence interval for a proportion; stays sensible near 0 and 1."""
    if n == 0:
        return 0.0, 0.0
    p = successes / n
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return center - half, center + half


def summarize(ranks: list[int | None], ks: list[int]):
    """Hit@k counts and MRR from each answerable question's first hit rank."""
    n = len(ranks)
    hits = {k: sum(1 for rank in ranks if rank is not None and rank <= k) for k in ks}
    mrr = sum(1 / rank for rank in ranks if rank is not None) / n if n else 0.0
    return {"n": n, "hits": hits, "mrr": mrr}
