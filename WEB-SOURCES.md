# Sources for the evidence reader

The study pairs twelve NBER working papers by topic. Study authors wrote three English paraphrases per paper and one question per paraphrase. This design fixes the reference by construction. Agreement measures recovery of that reference, which can differ from a reader's assessment of whether a passage supports a claim.

[w4509](https://www.nber.org/papers/w4509) · [w5224](https://www.nber.org/papers/w5224) · [w5888](https://www.nber.org/papers/w5888) · [w6051](https://www.nber.org/papers/w6051) · [w7656](https://www.nber.org/papers/w7656) · [w9873](https://www.nber.org/papers/w9873) · [w12169](https://www.nber.org/papers/w12169) · [w20164](https://www.nber.org/papers/w20164) · [w20798](https://www.nber.org/papers/w20798) · [w21156](https://www.nber.org/papers/w21156) · [w23486](https://www.nber.org/papers/w23486) · [w29053](https://www.nber.org/papers/w29053)

These identifiers are in numerical order. They identify the working papers independently of any assignment to display or question. A repeat evaluation on new papers should document competing defensible references, obtain independent judgments and separate calibration and evaluation by source.

## Scoring and provenance

The research archive retains passage lengths, term counts and 216 fixed query–passage scores over six topics, with six questions and six texts per topic. Scores came from the [OpenScholar reranker snapshot](https://huggingface.co/OpenSciLM/OpenScholar_Reranker/tree/f371d9d9a5c47d5b89dfa130d8d6fa303f27126e). The [OpenScholar publication](https://doi.org/10.1038/s41586-025-10072-4) describes the underlying system. Our study defines the paired questions, margin calibration, acquisition order and stopping rules. The separate BM25 calculation uses k1 = 1.2, b = 0.75 and either fixed corpus statistics or statistics re-estimated on the visible pool. [See the evaluation protocol](experiments/web/README.md) and [the changing-score test](RESCORING.md).

The downloadable study tables contain grouped frequencies. Rebuilding them from the original scores and alignments requires the research archive. The tables omit that alignment, the score matrices, study passage texts and model weights. Source publications and models remain subject to their respective terms. This source list does not grant permission to redistribute them.

To use new material, [prepare a local reader case](READER.md) with your own permitted texts and fixed scores or supply public term counts to the BM25 probe. The terminal does not download papers or run neural inference. Its receipt checks reading history and policy consistency. Read the underlying sources before citing them.
