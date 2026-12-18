"""Example 03: Greedy I- and D-optimal designs with a synthetic target moment matrix."""
from __future__ import annotations
import math
from rockyscience import InstrumentRegistry


def main() -> None:
    registry = InstrumentRegistry(include_user=False)
    # Candidate pool with anisotropic high-temperature anharmonic coordinates (d = 4)
    pool = []
    for k in range(24):
        u = -0.9 + 1.8 * (k / 23.0)
        # Include orthogonal nuisance modes with large amplitude but tiny target Boltzmann weight
        nuisance = 3.5 * math.sin(2.7 * k) if k % 2 == 0 else 0.15 * math.cos(k)
        pool.append([u, u * u, u * u * u, nuisance])

    # Target high-temperature Boltzmann covariance focuses on anharmonic bond coordinates (dims 0..2), not nuisance dim 3
    target_cov = [
        [1.0, 0.0, 0.4, 0.0],
        [0.0, 1.8, 0.0, 0.0],
        [0.4, 0.0, 2.6, 0.0],
        [0.0, 0.0, 0.0, 0.002],
    ]
    d_opt = registry.probe("mlff", {"op": "i_optimal_select", "pool_features": pool, "target_cov": target_cov, "budget": 6, "criterion": "d_optimal"})
    i_opt = registry.probe("mlff", {"op": "i_optimal_select", "pool_features": pool, "target_cov": target_cov, "budget": 6, "criterion": "i_optimal"})
    reduction_pct = 100.0 * (1.0 - i_opt["target_integrated_variance"] / d_opt["target_integrated_variance"])
    print(f"D-optimal target prediction variance: {d_opt['target_integrated_variance']:.5f} (indices={d_opt['selected_indices']})")
    print(f"I-optimal target prediction variance: {i_opt['target_integrated_variance']:.5f} (indices={i_opt['selected_indices']})")
    print(f"Target prediction-variance reduction: {reduction_pct:.2f}%")


if __name__ == "__main__":
    main()
