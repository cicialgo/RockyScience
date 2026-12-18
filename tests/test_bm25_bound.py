"""Enumerate tiny synthetic corpora independently of the interval scorer."""
from itertools import combinations_with_replacement, product
from math import log1p
import unittest

from rockyscience.bm25_bound import bm25_stop


# Each character represents one token. x is outside the query vocabulary.
DOCS = tuple("".join(doc) for size in (1, 2)
             for doc in combinations_with_replacement("abx", size))


def public_view(docs, papers, unread, questions, margin):
    return dict(op="bm25_stop", visible=list(papers), unread=list(unread),
                lengths=list(map(len, docs)), margin=margin,
                queries=[[[doc.count(t) for doc in docs] for t in query]
                         for query in questions])


def direct_joint(docs, papers, questions, margin):
    """Recompute IDF and average length from scratch on the completed pool."""
    n = len(docs)
    avg = sum(map(len, docs)) / n
    k1, b = 1.2, 0.75
    winners = []
    for query in questions:
        scores = [0.0] * n
        for token in query:
            df = sum(token in doc for doc in docs)
            idf = log1p((n - df + 0.5) / (df + 0.5))
            for i, doc in enumerate(docs):
                tf = doc.count(token)
                norm = k1 * (1 - b + b * len(doc) / avg)
                scores[i] += idf * tf * (k1 + 1) / (tf + norm)
        first, second = sorted(range(n), key=scores.__getitem__, reverse=True)[:2]
        gap = scores[first] - scores[second]
        if gap <= 0 or gap < margin:
            return False
        winners.append(first)
    i, j = winners
    return i != j and papers[i] == papers[j]


class TestBM25Bound(unittest.TestCase):
    def test_all_tiny_completions_and_refinements(self):
        # Ordered visible pair. Unread slots follow in paper order.
        layouts = (((0, 0), (0, 1)), ((0, 1), (1, 0)), ((0, 1), (1, 1)))
        certified = witnessed = completions = 0
        for docs, (papers, unread), queries, margin in product(
                product(DOCS, repeat=2), layouts, (("a", "b"), ("ab", "b")), (0, 0.2)):
            view = public_view(docs, papers, unread, queries, margin)
            full_papers = papers + tuple(p for p, count in enumerate(unread) for _ in range(count))
            witness = None
            for tail in product(DOCS, repeat=sum(unread)):
                completions += 1
                if direct_joint(docs + tail, full_papers, queries, margin):
                    witness = tail
            witnessed += witness is not None
            previous = None
            for bins in (1, 4, 16, 64):
                result = bm25_stop(dict(view, bins=bins))
                unresolved = result["unresolved_bins"]
                self.assertEqual(result["remaining"], sum(unread))
                self.assertEqual(result["bins"], bins)
                self.assertEqual(result["certified_abstain"], unresolved == 0)
                self.assertTrue(0 <= unresolved <= bins)
                if previous is not None:
                    self.assertLessEqual(unresolved, 4 * previous, (view, bins))
                previous = unresolved
                if result["certified_abstain"]:
                    certified += 1
                    self.assertIsNone(witness, (view, bins, witness))
        self.assertEqual(completions, 32076)
        self.assertGreater(certified, 0)
        self.assertGreater(witnessed, 0)

    def test_growing_pool_can_recover_two_visible_winners(self):
        # The unrelated third document raises both IDFs above the margin.
        docs, questions = ("a", "b"), ("a", "b")
        self.assertFalse(direct_joint(docs, (0, 0), questions, 0.8))
        self.assertTrue(direct_joint(docs + ("x",), (0, 0, 1), questions, 0.8))
        view = public_view(docs, (0, 0), (0, 1), questions, 0.8)
        self.assertFalse(bm25_stop(view)["certified_abstain"])

    def test_refinement_eliminates_spurious_combinations(self):
        view = public_view(("a", "aa"), (0, 1), (1, 1), ("a", "b"), 0.2)
        self.assertFalse(bm25_stop(dict(view, bins=1))["certified_abstain"])
        self.assertTrue(bm25_stop(dict(view, bins=64))["certified_abstain"])
        self.assertEqual(bm25_stop(view), bm25_stop(dict(view, bins=64)))

    def test_distinct_passages_must_belong_to_one_paper(self):
        for docs, papers in ((("ab", "x"), (0, 0)), (("a", "b"), (0, 1))):
            view = public_view(docs, papers, (0, 0), ("a", "b"), 0.1)
            self.assertTrue(bm25_stop(view)["certified_abstain"], view)
        view = public_view(("x",), (0,), (0, 2), ("a", "b"), 0.1)
        self.assertTrue(direct_joint(("x", "a", "b"), (0, 1, 1), ("a", "b"), 0.1))
        self.assertFalse(bm25_stop(view)["certified_abstain"])

    def test_public_view_rejects_extras_and_malformed_counts(self):
        view = public_view(("a", "b"), (0, 0), (0, 1), ("a", "b"), 0.1)
        for field, value in (("unread_text", ["x"]), ("bins", True), ("bins", 3),
                             ("margin", float("nan")), ("margin", -1), ("visible", [0, 2]),
                             ("lengths", [0, 1]), ("unread", [0, 31]), ("unread", [False, 1]),
                             ("queries", [[[1, 0]], [[0, 2]]]), ("queries", [[[1, 0]]])):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                bm25_stop({**view, field: value})
