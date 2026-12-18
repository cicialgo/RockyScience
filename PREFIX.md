# Can the next five scans still correct an error?

Start `python3 -SB -m rockyscience tui`. This diagnostic was added **after the model trials**. Each line uses a hypothetical plan. It spends no readings and shows no sample or recommended settings.

In PQ05, choose six distinct settings from 25. Each setting gives a code for each of 32 possible spin rings. To identify any ring after one arbitrary code substitution, every pair of six-code strings must differ in at least three positions. Equivalently, every four columns must still distinguish all 32 rings.

## Try two third scans

Enter these commands separately. The first line counts all six-scan sets. The next two try a single setting. The last two try the same settings as a third scan after a common start.

```text
design PQ05 {"prefix":[]}
design PQ05 {"prefix":[{"q":2,"band":4}]}
design PQ05 {"prefix":[{"q":3,"band":4}]}
design PQ05 {"prefix":[{"q":1,"band":1},{"q":2,"band":1},{"q":2,"band":4}]}
design PQ05 {"prefix":[{"q":1,"band":1},{"q":2,"band":1},{"q":3,"band":4}]}
```

Each single setting yields eight distinct codes and belongs to five valid sets. After three scans, both plans give 31 distinct strings and minimum distance zero. Yet the first plan admits two valid completions among 1,540 possible choices and the second admits none. The present separation alone cannot tell you whether a later scan can repair the ambiguity.

`safe_by_prefix` starts at 15 before any selection and counts the surviving sets after each choice. `safe_completions` is the last count. `possible_completions` includes all remaining choices, with order ignored. Edit any index from 0 through 4. A prefix can contain up to six distinct settings.

The original `queries` preview reports only the current separation. The new counts concern a fixed set of six settings. The separate five-scan feedback study permits the second batch to depend on observations.
