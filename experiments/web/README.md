# Table 2 and the cost of reopening evidence

This table number belongs to the 810-display Web evidence study. For Table 2 of the resource paper (**RockyBench-80**), see [benchmarks/README.md](../../benchmarks/README.md).

Copy this directory anywhere and run both commands from the copy with Python 3.9 or newer.

```sh
python3 -ISB reproduce.py
python3 -ISB test_reproduce.py
```

The replay reads one pinned file, `counts.json`, and writes only to the terminal. Both commands use the standard library. They run offline without the study archive, model weights, compiler, API keys or packages.

## Reading the first two rows of Table 2

When a reference is absent, leaving its slot empty counts as correct. Of 185 BM25 and 561 OpenScholar exact two-slot matches across all 810 displays, 151 and 359 respectively contain at least one such empty slot. Restricting to displays with both reference passages visible gives 34 and 202 exact matches on the same 324 displays. In 216 of those displays the two references come from different papers. Only the remaining 108 allow a joint citation. A correct abstention therefore need not imply a missing passage.

## What the percentages mean

The initial four views are already paid for. Exhaustive reading adds two views on each of 810 displays. The OpenScholar policy stops after four, five and six views on 156, 304 and 350 displays respectively. It therefore skips two views on 156 displays and one on 304. This saves **616 of 1,620 follow-ups (38.02%)**, equivalent to 12.67% of all 4,860 views. A fair coin requires 1,153.5 follow-ups in expectation, compared with 1,004 for the larger-gap rule.

Two experiments use different denominators. Table 2 measures recovery after exactly one extra view on 216 incomplete displays. The stopping experiment chooses zero, one or two extra views across all 810. The counts come from six pairs of NBER papers. Each paper has three paraphrases, of which two start visible. Each pair of papers produces nine visibility patterns and fifteen pairs of questions. The displays reuse sources and questions.

## How the anonymous inputs were made

A separate local reduction starts from frozen OpenScholar reranker logits, passage lengths and per-question term counts. It reconstructs the displays. BM25 uses the currently visible passages for collection statistics with k1 = 1.2 and b = 0.75. OpenScholar uses fixed scores throughout. For each held-out topic, each reader's minimum gap is fit on the other five topics, using 675 displays with two slots each. A unique winner earns one point for a correct visible match and loses two for a proposal when the reference is absent. Among equally good cutoffs the larger wins. Tied leaders leave the slot empty. If both slots choose the same passage, the larger gap keeps it. Equal gaps clear both slots.

The original matrix order encodes the evaluation alignment. The public reduction pools all topics and removes text, matrix entries, identifiers, display order, item labels and cutoffs. There is no lookup key between a stopping state and the reference judgments. The replay recalculates policy decisions and accuracy totals from the counts. It cannot refit cutoffs, rerank passages, inspect individual matches, certify semantic support or check the formal proof.

## Reading the array columns

- Each reader's `initial` rows contain `[visible, same, zero, one, both, proposed]`. The first two columns give the number of visible reference passages and whether the references belong to one paper. The next three count displays with zero, one and two exact slots. An empty slot is exact for a missing reference. The last column counts proposed joint citations. Both slots exact with two visible references from one paper implies a correct joint citation. All remaining display classes require abstention from a joint citation.
- Each reader's `extension` rows contain `[a, b, order, left_hits, right_hits]`. These are pooled counts of new exact pairs after each possible opening on the one-visible, same-paper subset. Bins with zero recoveries on both branches contribute zero and are omitted. The denominator comes from `initial`. Leader source labels are local to a display, with 0 for left, 1 for right and −1 for no unique leader. The first available leader defines the left paper. The sign of the first top-two gap minus the second is `order`. A fair coin averages the two branch counts. The larger-gap policy uses the leading paper before applying any cutoff. Equal gaps favor a shared leader source when one exists and split the weight otherwise.
- OpenScholar's `states` rows contain `[a, b, order, L4, R4, L5L, R5L, L5R, R5R, L6, R6, count]`. Each pair counts **distinct** qualifying winners by paper. The four states are the original view, the view after opening left, the view after opening right, and the exhaustive view. There are 43 state types covering 810 displays. These rows contain no reference judgments.

The policy abstains if neither paper has two potential distinct passages, counting its qualifying winners plus unread passages. After opening one passage, only the opposite paper has an unread passage. If the test still fails to certify abstention, the reader opens the last one and uses the exhaustive decision. The replay compares each stopping decision to the exhaustive result and separately integrates both possible opening orders. All 198 citations and 612 abstentions are preserved. This agreement requires fixed scores and cutoffs. The BM25 experiment recalculates scores as the pool changes, so the replay above covers OpenScholar only. For the separate changing-score rule, run `python3 -ISB recount_drift.py` here with Python 3.10+. [How the interval calculation works](../../RESCORING.md) · [Study sources](../../WEB-SOURCES.md)

The tests check Table 2, the two denominators, ties, both opening orders, malformed inputs, a counterfactual change to the larger-gap rule, and the two-slot counting rule against direct enumeration of distinct assignments.
