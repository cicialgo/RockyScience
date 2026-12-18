# Which feedback can be postponed?

In an eight-spin synthetic Ising ring, 28 possible defective bond pairs produce 16 ternary readouts. At most one channel may report either wrong digit. Experiments must identify the pair uniquely in every allowed case using distinct channels. A batch is fixed before any readings from it become available. The timetable lists batch sizes chosen before the experiment. Later batches can depend on all earlier results. Early stopping is allowed.

The [thermodynamic certificate](../transfer/README.md) computes all 448 nominal digits independently of the private specimen. The conclusions here concern this finite codebook. The simulator available in the trial returns thermal moments only.

## Results

* With no feedback during acquisition, the minimum is nine scans. Exactly four nine-scan subsets succeed. A pair of projected words with distance at most two shares a possible one-error transcript. The fixed-panel calculation checks every subset.
* Five adaptive scans cannot suffice. For each of 28 pairs an experiment with five scans can produce 11 different transcripts. These correspond to truthful reports and two alternatives at each of five positions. A policy that stops early can be padded with unused channels. Distinct corruptions yield different transcripts at their first difference. The required 308 transcripts exceed the 243 available.
* Six adaptive scans suffice. Of all 32 ways to split six scans into batches, the only successful schedules are fully sequential and 2+1+1+1+1. Thus one can postpone feedback between scans one and two. Dropping any later feedback point precludes a uniform guarantee. This result addresses predeclared timetables. It allows individual branches to finish early.
* The first witness for 2+1+1+1+1 uses channels 5 and 11, indexed from zero. Across 924 pair and channel-error scenarios, this witness finishes in four scans for 56, five for 648 and six for 220. These counts include errors in unused channels. No probability model is needed.

## Verification

Run `python3 -ISB reproduce.py` in this directory. It recreates [every decision and both policy digests](schedules.json). It uses only Python's standard library and the adjacent interval certificate. No private inputs or model outputs are required.

The search state retains each still-possible bond pair and its unused error allowance, zero or one. The remaining channels and batch sizes are part of the state. For each proposed batch we enumerate every possible reply from every remaining pair, including changing one digit if the pair still permits it. A batch succeeds exactly when every resulting ambiguity can be resolved under the remaining timetable. Each step exhausts all channel subsets until a feasible witness appears. An information bound prunes states with more distinct required continuations than available transcripts. In the last batch the projected words for any two candidates with remaining allowances a and b must differ at least 1+a+b times. This is necessary and sufficient because two Hamming balls intersect exactly when the center distance is at most the sum of their radii.

We reconstruct a deterministic policy for every feasible timetable. A separate forward simulation traverses each policy under all 28 pairs and 33 detector conditions per pair, checking identification and the absence of repeated scans. Certificates use deterministic search order. They make no claim about minimum expected cost.
