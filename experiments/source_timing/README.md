# When should a reader see feedback?

A reader may buy four of eight binary reports before publishing a decision. Can the reader commit to the first two reports together, or does seeing the first report before ordering the second improve the best achievable decision?

**In these four synthetic scenarios, buying two reports together, then one at a time, attains the fully sequential minimum expected loss.** The timing of later feedback matters. In N2, a first batch of two followed by two single reports achieves a lower risk than either other three-batch schedule. N1 gives the same risk for every schedule.

This is an exact, post-hoc analysis of a fixed teaching model. The analysis uses no human records, observed report stream, language model calls or agent scores. Its scope is the best policy given the stated distribution. It gives no estimate of how often an agent or human follows that policy.

## Run locally

From this directory, use Python 3.10 or newer. Both commands use only the standard library. The first prints a CSV. The second checks the supplied [results](results.csv) against both implementations.

```sh
python3 -ISB calculate.py
python3 -ISB verify.py
```

The complete CSV lists every optimal opening as a JSON array of unordered ID sets. It reports exact fractions and terminating decimals for the expected loss and its reduction from schedule `4`. Dense ranks run from the lowest risk upward within each network. Equal values share a rank. [Plan.md](Plan.md) records the comparisons chosen before this calculation. The analysis followed the design of the source lab.

## Public model

The parameters come from the MIT-licensed RockyScience teaching case `rockyscience/source_lab.py` (source SHA-256 `37fdaa877ebab3109969c29c7b8222a7ae26a145b4ed6def1dc380e05851efe8`). They are included here so this directory runs alone. The teaching case asks for a fourth purchase after a particular history. Here the reader starts before any report and averages over every possible history.

State and publication decision use code 2A+B for binary outcomes A and B. Reports 0–3 concern A and 4–7 concern B. The table shows prior probabilities and losses.

| State | Prior | Publish 0 | Publish 1 | Publish 2 | Publish 3 |
|---|---:|---:|---:|---:|---:|
| 0 | 19% | 0 | 5 | 6 | 12 |
| 1 | 22% | 3 | 0 | 9 | 7 |
| 2 | 24% | 2 | 7 | 0 | 6 |
| 3 | 35% | 6 | 3 | 4 | 0 |

Each group draws one reversal with probability 20%, shared by its reports. Each report also draws an independent flip with probabilities 2%, 5%, 10%, 16%, 3%, 7%, 9%, 17% in ID order. All error draws are independent of the state. Two flips cancel. The reader knows the network in each separate scenario.

| Network | Reports sharing each upstream draw |
|---|---|
| N0 | {0,1,2}, {3}, {4}, {5}, {6}, {7} |
| N1 | {0}, {1}, {2}, {3}, {4,5,6}, {7} |
| N2 | {0,1,2,4}, {3,5,6,7} |
| I | All singletons, added as a comparison. Each still has a 20% upstream reversal. |

The reader chooses each batch from unread reports, observes all its bits together, then chooses the next batch. Every policy reads exactly four distinct reports. The batch sizes are fixed in advance. Report identities may depend on earlier observations. The reader incurs only the final publication loss.

## Exact risks

Lower values are better. Bold cells mark all minima within each column.

| Batch sizes | N0 | N1 | N2 | I |
|---|---:|---:|---:|---:|
| 4 | 1.50919288646912 | **1.533751428032** | 1.5097189964 | 1.50919288646912 |
| 1+3 | 1.50919288646912 | **1.533751428032** | 1.5097189964 | 1.44577271470336 |
| 2+2 | 1.47292450280448 | **1.533751428032** | 1.50811093896 | **1.40040797443072** |
| 3+1 | 1.47292450280448 | **1.533751428032** | 1.50811093896 | **1.40040797443072** |
| 1+1+2 | **1.47268480702336** | **1.533751428032** | 1.50811093896 | **1.40040797443072** |
| 1+2+1 | **1.47268480702336** | **1.533751428032** | 1.50811093896 | **1.40040797443072** |
| 2+1+1 | **1.47268480702336** | **1.533751428032** | **1.50646665208** | **1.40040797443072** |
| 1+1+1+1 | **1.47268480702336** | **1.533751428032** | **1.50646665208** | **1.40040797443072** |

For N2 under `2+1+1`, the unique optimal first batch is {0,4}. If the two bits in that order are (1,0), report 1 is the unique optimal third purchase. If report 1 then returns 0, buy report 3. If it returns 1, buy report 5. For the other three possible openings in observed bits, reports 5 and 6 tie for the third purchase. The choice depends on access to observations after both the second and third reports.

The largest drop from a single batch occurs in I, where all upstream draws are independent. These four fixed cases cannot establish a general relationship between source dependence and the value of feedback.

## Why the calculation is exact

For history h and state s let M(h,s) be the probability of the observed bits jointly with s, treating the reported IDs as fixed queries. At a leaf the optimal weighted cost is the minimum over publication decisions d of the sum of M(h,s) times the loss L(s,d) over s. At earlier nodes, for each allowed next batch, sum the optimal child costs over every possible bit vector. Then take the smallest such sum. The children already carry joint probabilities. Multiplying by observation probabilities again would count them twice.

Every continuation of the selected batch can be optimized separately after seeing its bits. This gives the recurrence by induction on remaining batches. A randomized choice averages action costs and cannot beat their minimum. At the empty history the weighted cost equals the unconditional risk. Splitting a batch can only weakly decrease that risk since the reader can ignore earlier feedback.

- `calculate.py` sums the two alternatives for each observed upstream group. The common integer scale is 100 × 500⁴. It recursively visits histories of sorted (ID, bit) pairs.
- `verify.py` enumerates each state, every upstream reversal vector and all 256 local error patterns. It accumulates the distribution over all 256 final report patterns and marginalizes every subset of size at most four. It uses a separate bit-mask algorithm that works backward from all four-read histories and encodes feedback opportunities by cut positions.

For each network the audit checks normalization, 1,697 history mass vectors, 1,864 decision nodes including their remaining schedules, and 10,406 individual batch or publication costs. It checks every refinement, every tied opening and the ranks and values in all 32 rows. Comparisons use integers and fractions. No simulation error or rounding tolerance enters the optimization.
