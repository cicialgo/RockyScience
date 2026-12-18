# What can another measurement guarantee?

A measurement can separate two explanations, change a decision or leave the worst possible error unchanged. Here are three examples that distinguish those outcomes. All data in these examples are synthetic.

| Decision | Main result | Independent checks |
|---|---|---|
| Which pulse to try next in a frequency lock | An adaptive deterministic strategy has lower worst expected loss than even a randomized fixed panel. | [Two preparation laws and an exact risk calculation](clock/README.md) |
| Which seven time lags to measure | Only six panels meet the 0.060 width guarantee on the specified moment range. Under that criterion feedback can improve the best fixed panel by at most 8.01 × 10⁻⁸. | [Necessary lags](spectrum/README.md), [uniform bounds and common transcript](aperture/README.md), [independent verification](crosscheck/README.md) |
| How precisely a circuit can be measured | Repeating the low-current measurement alone cannot lower the guaranteed error. Another current makes two readings sufficient for exact recovery. | [Formal proof, assumptions and finite search](lean/README.md) |

[Rotating spheres](photometry/README.md) show how two surfaces produce indistinguishable readings. [Tracer transport](tracer/README.md) shows how the best choice can change at the same observed value as uncertainty shrinks. The two illustrations use their own public examples.

Run `python3 -ISB reproduce.py` from this folder using Python 3.10 or later. Add `--lean /absolute/path/to/lean` to check the formal statements with an existing Lean 4.32.0 binary. Numerical claims about a particular instrument or agent are separate from the proof about finite candidate sets.

## Try your own uncertainty set

In the source directory run `python3 -m rockyscience tui` and enter these commands.

```text
bound low 2
bound both 1
bound both 2
bound both 2 1=7
bound both 2 1=7 3=9
bound {"targets":[0,2,5,9],"codes":[[[0],[0],[0]],[[0],[1],[0]],[[1],[0],[0]],[[1],[0],[1]]],"budget":2}
```

The first three commands give optimal worst-case integer errors of 5, 3 and 0 ohms. The next two condition on readings, using zero-based query indices and ADC codes. The last one accepts your own table. Each row is a world. Each column lists every code a query may return in that world. A single world persists and the noise can choose any listed code on each read. Encode common calibration shifts as separate worlds. More general dependencies between successive errors require a model of complete histories.

The terminal displays the current target range, two witnesses for its endpoints, the best immediate estimate, its radius and the smallest guaranteed integer radius using up to the remaining budget. A query is suggested only if planning improves this guarantee. The planner skips queries with an outcome that could leave all candidates unchanged. Several optimal choices may exist. The method searches over all compatible branches with memoization. It supports 96 worlds, eight queries and a total budget up to six. If the search would exceed 250,000 branch visits, the planner returns an explicit size error.

To inspect public instrument models, enter `design`, then try `design PR04 help`. The `forward` field supplies the positional arguments of a documented simulation. The `queries` field examines user-chosen settings.

```text
design PF04 {"forward":[0,0,1]}
design PI04 {"queries":[{"orbit":0,"band":490}]}
design PE04 {"queries":[{"scan":1},{"scan":3}]}
design PR04 {"forward":[0.23,[0.5]]}
```
