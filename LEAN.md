# Check a proof and preserve the verified draft

From the source root, run `python3 -m rockyscience tui`. The proof lab accepts six fixed statements, MX01 through MX06, plus a small arithmetic exercise. Each new lab starts a fresh session.

## Inspect MX03

```text
lab proof MX03
status
probe {"search":"Nat"}
probe {"lemma":"skip"}
check {"lemma":"skip","claim":"skip"}
```

Read the [template](rockyscience/packs/math_lean/MX03.lean) or the statement printed by `status`. The auxiliary lemma proves one direction. A decreasing natural-number rank rules out traps outside the goal. The main claim also asks for a controller and a bounded rank when no such trap exists.

`probe` with `lemma` checks just the auxiliary proof. With a live compiler, `skip` deliberately leaves a goal open. The diagnostic says `proof_error`. The full `check` processes both bodies, so the same input cannot close the lab. An `unavailable` result means the verifier could not complete the check.

To inspect the archived task instead, use `open MX03` and `view diff`. The browser can run `probe {"goals":{"lemma":"skip","claim":"skip"}}` against the statement. Only the lab supports saved drafts. Both the six-task lab and the corrected tactic locations postdate the benchmark.

## Try a complete proof on the teaching statement

The following exercise uses `lab proof` without a task ID. It requires the live runtime below.

```text
lab proof
probe {"lemma":"simp"}
check {"lemma":"simp","claim":"rw [aux a, aux b]"}
check {"lemma":"simp","claim":"rw [aux a, aux b]\nexact Nat.add_comm a b"}
status
```

The first probe reports `lemma_verified` with `claim_checked` set to `false`. The first full check leaves `a + b = b + a` open. The second supplies commutativity and audits both axiom reports. Only a successful `check` saves the exact file bytes and prints `verified_sha256`. A probe never saves a draft.

Copy a `submit_verified` line printed by `status` to select and recompile that saved file. Alternatively, continue with the complete answer below. Choose one submission method per session.

```text
submit {"lemma":"simp","claim":"rw [aux a, aux b]\nexact Nat.add_comm a b"}
receipt
replay
```

On success, the receipt binds the statement, answer, rendered source, check and axiom reports. Replay compiles the committed answer again. Digest selection works only for a proof saved in the current lab. Switching labs or exiting discards all drafts. The separate `demo lean` command stores an answer without certifying it.

Supply tactic bodies without the outer `by`. Encode newlines as `\n` in the JSON string. Each body has a limit of 24,000 UTF-8 bytes. The entire answer has a limit of 64,000 bytes. One space or tab separates the command from the file. Additional whitespace belongs to the file, except the line terminator.

## Live runtime

Statement display and search over [372 indexed Init signatures](SOURCES.md#lean-signature-index) work with Python alone. The [verifier](rockyscience/packs/math_lean/lean_core.py) expects the pinned ARM macOS Lean 4.32.0 distribution in `~/.elan/toolchains/leanprover--lean4---v4.32.0/`. It checks the executable, [Init files](rockyscience/packs/math_lean/init.sha256), system sandbox components and [sandbox profile](rockyscience/packs/math_lean/lean.sb). A matching version string alone is insufficient. Linux, including the Codespaces demo, supports offline inspection only.

From the repository root, these checks require a working verifier and fail if it is unavailable. The last one checks the separate fixed-score citation proof.

```sh
python3 -ISB tests/test_lean_boundary.py --require-live
python3 -ISB tests/test_proof_lab.py --require-live
python3 -ISB proofs/check.py
```
