# When another passage can change the score

A [fixed-score reader](READER.md) can sometimes abstain early. A visible passage that failed to lead by the required margin cannot recover as more competitors enter. With local BM25, newly read passages also change inverse document frequencies and average length. A previous loser can become a winner.

## Use the terminal

Start `python3 -SB -m rockyscience tui` from the source root. Paste the following two commands, one per line. Both describe four visible passages with one unread passage per paper. The first two passages belong to paper zero. Each question has one term.

```text
probe scholar {"op":"bm25_stop","visible":[0,0,1,1],"unread":[1,1],"lengths":[10,10,10,10],"queries":[[[1,1,0,0]],[[0,0,2,2]]],"margin":0.1}
probe scholar {"op":"bm25_stop","visible":[0,0,1,1],"unread":[1,1],"lengths":[10,10,10,10],"queries":[[[1,0,0,0]],[[0,0,2,0]]],"margin":0.1}
```

In the first case, every visible passage ties a same-length competitor on each question. Neither paper has two unseen passages. The result is `certified_abstain=true`. In the second case a visible winner may survive. Read on. A false flag means that the calculation cannot rule out a citation. It makes no promise that a citation exists. If all passages are visible, evaluate the actual final scores to decide what to cite.

Supply two queries as `queries[question][term][visible index]` with 1–32 term rows each, in the same order as the passage lengths and paper indices. Each row contributes once. Repeat rows for repeated query terms only if the scoring function does so. Give integer passage lengths from 1 to 10,000,000 and integer counts from zero through the passage length. Paper indices address the `unread` array, which contains one nonnegative integer count per paper. Limits are 16 papers, 1–16 visible passages, 32 passages total and a shared fixed raw margin between 0 and 1,000,000. Use `bins` of 1, 4, 16 or 64 (default). The probe receives no hidden passages, final collection statistics, relevance scores or reference labels.

## How the exclusion works

Test only the collection after all remaining passages have been added. A citation requires two distinct global winners from the same paper. Each must be the unique highest scorer for its question and meet the fixed score gap against every competitor. Use raw scores without rounding. Intermediate pools may have different decisions.

Count N final passages. For one term with frequency f in a passage of length L, the contribution is

```text
log(2(N+1)/(2df+1)) * 22f/(10f+3+9Lx),     x = N / total final length.
```

This is BM25 with k1 = 1.2 and b = 0.75. It requires fixed tokenization, query terms, passage memberships and cutoffs. Final document frequency df ranges from the visible frequency to that number plus all unread passages. If S is the sum of visible lengths then 0 ≤ x ≤ N/S. Partition this range into equal closed intervals.

For every candidate and rival, bound the candidate's score minus the rival's in each interval. The saturation factor decreases with x. Its upper endpoint for the candidate minus its lower endpoint for the rival bounds their difference. Identical lengths and counts give zero exactly. Use the largest possible IDF for positive upper differences and the smallest for negative ones. Each term shares its IDF across the pair. Summing these products gives an upper bound even if their separate extrema cannot coexist.

Discard a visible candidate for a question only if some rival makes its required margin impossible throughout this interval. For each paper test if two distinct passages could cover the two questions. Two unread passages always suffice to keep that possibility open. One needs a visible candidate for either slot. With none unread, both candidate sets must be nonempty and their union must have at least two members. A valid final pair must survive in at least one interval. The probe certifies abstention only when every paper fails this test in every interval.

[Implementation](rockyscience/bm25_bound.py) uses integer endpoints scaled by 2^44. To bound log(y), first divide by powers of two until 1 ≤ y ≤ 2, then use z = (y−1)/(y+1). Twice the sum of z^k/k for odd k through 31 is a lower bound. The tail is at most 2z^33/(33(1−z²)). The same bounds apply to log(2). The comparison rounds the threshold down and allows a further 10^−9 margin. The interval argument concerns the real formula. The archived floating-point calculation was checked empirically. The Lean proof in this repository covers fixed scores only.

## Replay the 810 displays

Run `python3 -ISB experiments/web/recount_drift.py` for all orders and the anonymous topic totals. The input [drift.json](experiments/web/drift.json) groups displays into frequencies within each of six anonymous topics. Each row records the exhaustive six-passage outcome (reference match, other citation or abstention), twice the probability of opening the left paper first, five stop masks and a multiplicity. Masks follow the method order in the file. Bits 1, 2 and 4 refer to the initial four passages, a fifth from the left and a fifth from the right. The stop after four takes precedence. For the larger-gap order, open the paper of the unique leader with the larger gap. Split ambiguous choices evenly. The coin policy always splits evenly.

| Larger-gap policy | Expected follow-ups skipped out of 1,620 | Lost exhaustive citations | Of those, reference matches |
|---|---:|---:|---:|
| Read everything | 0 | 0 | 0 |
| Apply fixed-score rule to changing scores | 1,082 | 22 | 20 |
| 1 interval | 232 | 0 | 0 |
| 4 intervals | 350 | 0 | 0 |
| 16 intervals | 460.5 | 0 | 0 |
| 64 intervals | 463.5 | 0 | 0 |

Local BM25 produced 54 matching citations, 9 other citations and 747 abstentions after all six reads. The 64-interval rule preserved every decision in both orders. It skipped 359 views with left first, 350 with right first and 354.5 in expectation with a fair coin. Three topics had zero exhaustive citations and accounted for 299.5 of 463.5 expected skips. The other three saved 164 of 810 possible follow-ups. Cost here counts reads only. The bound adds computation. These displays reuse papers, so the percentages describe this archive.

The [offline counting script](experiments/web/recount_drift.py) verifies frequencies and recomputes policy outcomes. The [synthetic completion tests](tests/test_bm25_bound.py) independently score small complete collections. Computing the original flags again requires the separate study archive. See [sources and limits](WEB-SOURCES.md). The new probe was developed after the agent evaluations and had no role in their scores.
