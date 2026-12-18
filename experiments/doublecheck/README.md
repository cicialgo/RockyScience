# Six scans with one ternary substitution

Run `python3 -IB independent.py` from this directory. The check uses the Python
standard library and only the public `codewords` array in
`../transfer/certificate.json`. It rebuilds the proof trees in memory, checks
them independently, and compares the two JSON files byte for byte. The optional
`--write` flag rewrites those two local files. Keep assertions enabled.

## Scope and result

Fix a timetable before making observations. Each panel contains distinct
columns, with no reuse along any history. Feedback arrives after the entire
panel. A transcript consists of six ternary digits from one of 28 known words,
with at most one digit replaced by either other value. The objective is always
to identify the hidden row. Only this discrete channel is tested here. The
physical derivation of the words and performance under other noise models are
outside this check.

A schedule is a composition of six. Its five possible internal feedback
boundaries occur after scans 1 through 5. We solved exactly the following five
games, each missing a single boundary. Column indices start at zero.

| Missing boundary | Schedule | Feasible initial panels | Winning panel |
|---|---|---:|---|
| 1 | 2+1+1+1+1 | 1 / 120 | {5, 11} |
| 2 | 1+2+1+1+1 | 0 / 16 | none |
| 3 | 1+1+2+1+1 | 0 / 16 | none |
| 4 | 1+1+1+2+1 | 0 / 16 | none |
| 5 | 1+1+1+1+2 | 0 / 16 | none |

Panel order can be fixed in increasing column order. The entries can be
permuted back once feedback arrives. A single arbitrary substitution before
this permutation remains a single arbitrary substitution afterwards.

**Refinement argument.** Given a winning strategy and any refinement of its
timetable, compute each original panel from the same earlier feedback as in
the original strategy. Issue it in the prescribed subpanels and buffer their
replies until the original boundary. By induction at every original boundary,
the chosen columns and concatenated received digits coincide for every fixed
row, substitution position and replacement. Thus the legality of all six scans
and the decoded answer are preserved. Any timetable missing a boundary in
positions 2 through 5 refines to a losing single-merge game by adding all other
missing boundaries. It therefore cannot win. Only two of the 32 schedules
remain. The first row wins, and its fully sequential refinement wins by
ignoring the first reply when choosing the second column. We do not enumerate
all possible starts for the fully sequential game.

## How the proof is checked

* The solver expands each row into 13 deterministic scenarios. A scenario
  either returns the exact row or adds +1 or -1 modulo 3 to one scan position.
  These cover even an adversary who waits to see the column before choosing a
  replacement, since every realized path has one of these descriptions. A
  live state is a subset of 364 scenarios. Each panel partitions the set into
  three or nine possible outcomes. A winning policy needs one panel for which
  every nonempty child wins. Identical rows here mean the same hidden row
  with different error scenarios. Two such scenarios must diverge by the
  first scan at which their error schedules differ. Therefore final
  identification of the row also determines the error scenario.
* The solver emits a winning decision tree or, for each rejected panel, one
  adversarial reply followed by refutations covering every legal next panel.
  Large refutations are rebuilt in memory. The compact positive tree
  `policy.json` maps every reachable received prefix before a panel to its
  next columns. To decode a completed history, take the unique row with
  Hamming distance at most one on the six selected columns in scan order.
* `verify.py` has no dependency on the search implementation. It checks
  positive trees by direct simulation of literal replacement digits, including
  the unchanged digit as a duplicate control. The resulting distinct
  transcripts number 364 for each of the two positive schedules, 13 per row.
  For negative trees the checker accumulates prefix Hamming distances on the
  original rows. With r scans left, each exact match requires 1+2r distinct
  suffixes and each row with one mismatch requires one. Different rows must
  have disjoint suffixes for success. If this demand exceeds 3^r, the pigeonhole
  principle proves failure even under arbitrary future feedback. Otherwise
  the supplied witness must cover every legal next choice. The checker
  validates all 183 rejected initial panels, with 103,909 rejected panel
  occurrences including descendants and 101,016 terminal capacity
  obstructions. These are proof-tree counts, not distinct states.
