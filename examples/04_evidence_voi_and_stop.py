"""Example 04: EarlyStop scholarly reranking bound and correlated-source Bayesian VoI reversal."""
from __future__ import annotations
from rockyscience import InstrumentRegistry


def main() -> None:
    registry = InstrumentRegistry(include_user=False)
    candidates = [
        {"id": f"NBER-{30000 + i}", "proxy_score": round(0.92 - 0.045 * i, 4), "uncertainty_bound": 0.06, "exact_score": round(0.94 - 0.05 * i, 4)}
        for i in range(18)
    ]
    rerank = registry.probe("scholar", {"op": "rerank_early_stop", "candidates": candidates, "top_k": 3, "batch_size": 3})
    print(
        f"EarlyStop reranking: top-3={rerank['top_k_ids']} using {rerank['displays_used']}/{rerank['total_candidates']} displays "
        f"(saved {rerank['displays_saved']} displays, certified={rerank['early_stop_certified']})"
    )

    voi = registry.probe("scholar", {"op": "voi_correlated_sources"})
    print(
        f"Correlated-source VoI: identical posteriors={voi['posteriors_identical']} ({voi['factual_posterior_net0']}), "
        f"yet optimal next source reverses ({voi['net0_optimal_next_source']} vs {voi['net1_optimal_next_source']})"
    )


if __name__ == "__main__":
    main()
