# Can the reader stop before opening every passage?

Use the local reader to check a proposed citation against a fixed pool of scored passages. Each question needs a different winning passage, and all winners must come from one paper. The [library example](examples/reader_case.json) uses two fictional studies and hand-assigned scores. It contains no participant records.

## Run two policies on the same six passages

From the source root, use Python 3.10 or later and a POSIX shell. These commands use the standard library, require no model or network, and create files in a fresh temporary directory. Keep the same shell for both runs.

```sh
work=$(mktemp -d)
python3 -SB -m rockyscience.reader --prepare examples/reader_case.json "$work/study"
printf '%s\n' A1 B1 A2 B2 quit | python3 -SB -m rockyscience.reader --data "$work/study" --record "$work/strict.json"
python3 -SB -m rockyscience.reader --data "$work/study" --replay "$work/strict.json"
```

Expect `Replay verified.` and `ABSTAIN` after four reads. The leaders have gaps of 2 and 3. Both fall below the required gap of 4. Each paper has only one unread passage, so neither can still supply two distinct winners. The reader saves two reads even if the unread passages have exceptionally high scores.

```sh
printf '%s\n' A1 B1 A2 B2 A3 B3 quit | python3 -SB -m rockyscience.reader --data "$work/study" --margin 2 --record "$work/relaxed.json"
python3 -SB -m rockyscience.reader --data "$work/study" --margin 2 --replay "$work/relaxed.json"
```

Expect `CITE` with `A1` and `A2`. At a gap of 2 the first four passages already offer two winners. The two remaining passages could still change the result, so the reader checks both. A verified replay establishes agreement with the scoring policy. Read the quoted evidence yourself to determine whether it supports the claim.

For an interactive run, omit the `printf` pipeline. Enter passage IDs one at a time. Use `list` to see the catalog, `status` to inspect the remaining capacity, `replay` to verify your current path and `quit` to exit. Reopening an ID costs no extra read. The main workbench command `paper 4` uses a separate built-in transit example.

## Bring your own evidence

Copy the [combined input](examples/reader_case.json) and replace the questions and papers. Use material you can store and share. Passage text and references are displayed verbatim in the terminal. Each prepared directory contains all supplied content. Restrict access if the source material requires it.

| Field | Requirement |
|---|---|
| `questions` | 1–16 entries with a single-line `query` and a nonnegative `margin`. |
| `papers` | 1–32 entries with a unique `id`, unique `reference` and nonempty `passages` map. |
| Identifiers | Start with an uppercase ASCII letter. Use up to 24 uppercase letters, digits, underscores or hyphens. Passage IDs must be unique across papers. Reserve `CATALOG`. |
| Passage | Supply a single-line `locator`, single-line `text` and one finite number per question in `scores`, in question order. Higher scores rank first. |
| Size | Use at most 256 total passages and 1 MiB of UTF-8 JSON. Limit queries, references and locators to 300 printable characters and passage text to 4,000. Keep scores and margins within an absolute value of `1e100`. |

Freeze the pool, scores and margins before reading. A winner must strictly outrank every visible rival and meet the gap requirement. Adding passages can invalidate an existing winner. With fixed scores it cannot promote a visible loser. For each paper, count distinct visible winners plus unread passages. If every paper falls short of the number of questions, no extension of this pool can produce a joint citation. Recomputing scores as passages arrive can invalidate this [stopping argument](proofs/EarlyStop.lean).

## What replay checks

The preparation step reads the combined input once and writes a catalog with content digests plus one file per passage. Use a fresh directory for each import and a new receipt path for each recording. You can record several sessions against the same prepared directory.

Replay checks the catalog, margins, ordered read path, bytes of each opened passage and resulting decision. Repeat the same `--margin` override when replaying a session that used one. Editing an opened passage causes replay to fail. Unread passage files stay unopened and their current bytes remain unverified. Preserve the original receipt and catalog for comparison. A digest alone cannot establish who prepared them.

Run `python3 -SB -m unittest discover -s tests -p 'test_reader_import.py'` to verify both paths, file access and integrity checks on disposable copies.
