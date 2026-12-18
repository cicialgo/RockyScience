# Timing of feedback at a fixed evidence budget

This is a post-hoc design analysis of the public synthetic source lab. It is written before running the timing calculations. It is neither an independent replication on new data nor an agent evaluation.

## Fixed inputs

Use the four states, eight report IDs, report error percentages, loss matrix and three source partitions in the bundled source lab. Add exactly one comparison with a distinct upstream group for each report. Each group still reverses with probability 1/5. Evaluate each partition as a separately known scenario. Average over the stated prior and the generative error model. Do not read the teaching example's fixed report outcomes or use an observed history.

## Comparisons and outputs

Read exactly four distinct reports. For each of the eight ordered compositions 4, 1+3, 2+2, 3+1, 1+1+2, 1+2+1, 2+1+1 and 1+1+1+1, choose every batch before seeing any bits from that batch. Reveal all its bits together. Minimize the expected loss of one publication decision after the final batch. There is no extra time or computational penalty. Report every network and timing, all optimal unordered first batches, exact unconditional risk, and ascending dense rank within network. Report the value of feedback as the reduction from the one-batch optimum. Include all ties, including zero reductions. Do not pool networks.

## Verification before interpretation

Compute joint masses by grouping observations by upstream source and solve the finite decision problem by exact backward induction. Separately enumerate the latent upstream reversals and the full distribution on 256 report patterns, marginalize all partial histories up to four observations and run an independent subset-based backward induction. Check all history masses, decisions, action costs, ties, exact risks and rankings. Require full probability normalization and monotonicity under refinement of a batch plan. Compare all 32 published rows to a deterministic export. Do not change the inputs or select schedules based on observed values.
