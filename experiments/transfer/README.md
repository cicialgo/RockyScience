# PB02 finite-ring and fixed-panel audit

The 28 bond pairs and 16 equilibrated measurements define 448 ternary symbols. This calculation derives all of them from the public law. It uses no specimen, hidden seed or experimental transcript. It analyzes panels selected before the first measurement. Adaptive policies require a separate argument.

Run from this directory with Python 3.10 or newer. Both programs use only the standard library.

```sh
python3 -ISB transfer.py
python3 -ISB verify.py
```

The first command prints the full [certificate](certificate.json). The second checks its bytes, compares all 448 predictions with a direct 256-spin-pattern sum, and independently enumerates the possible detector errors on every eight- and nine-scan panel.

## Independent thermodynamic calculation

Use spins a,b ∈ {−1,+1}. For scan d, let

- hⱼ = 0.55 sin(1.7(d+1)(j+1)) + 0.30 cos(0.41(d+3)(2j+1)).
- kⱼ = cos(0.93(d+2)(j+3)).
- Jⱼ = −0.53 on the chosen pair and 0.71 elsewhere.

Couple a scalar t to the pickup. The two-by-two transfer matrix for site j has entry Tⱼ(a,b) = exp(a[hⱼ + Jⱼ b + t kⱼ]). Expanding the trace of the product of all eight matrices sums each periodic spin configuration exactly once, so the trace is the generating function Z(t). The pickup mean is Z′(0)/Z(0) and its variance is Z″(0)/Z(0) minus the squared mean. Each matrix entry at zero carries its first two derivatives, obtained by multiplying by a kⱼ and (a kⱼ)². Matrix products propagate these derivatives by the product rule.

All trigonometric arguments start as exact integer hundredths of a radian. The calculation divides them by 256, evaluates the degree-60 Taylor polynomials for sine and cosine and doubles the angle eight times. It halves the exponents, evaluates the degree-60 exponential polynomial and squares the result. Every reduced argument lies in [−1,1]. The absolute Taylor remainder is bounded by 3/61! < 10⁻⁶⁰, by the derivative bound on this interval. Every series result is widened by 10⁻⁶⁰ on each side before reconstruction. Integer interval endpoints in units of 10⁻⁶⁰ are rounded outward throughout, including product, quotient and centering operations. Each partition function has a strictly positive lower bound. Every contrast interval has width below 6 × 10⁻⁵⁴.

Contrast subtracts the unweighted average of the 28 means at a fixed scan. The digit is zero at or below −0.32, two above +0.32 and one otherwise. Each interval lies wholly within one digit bin. The nearest boundary occurs at **scan 0, pair (3,5)**, with contrast approximately −0.3202215533436846371. The distance to −0.32 exceeds 0.000221553343684637. Keeping all contrasts fixed, any symmetric threshold magnitude from 0.31945 through 0.32022 preserves the entire codebook. The certificate gives a tighter sufficient open interval.

The independent direct-sum implementation uses machine floating point. On the audit host its mean and variance matched the public `magnet/kernel.py` for every bond pair and scan. The kernel file had SHA-256 `e4e2d54d417d6dec8ce6a759fc0c653752f4180e5797cb22407ae041a2593aba`. Observed absolute discrepancies from the transfer intervals were bounded by 3.16 × 10⁻¹⁴ for the means, 6.79 × 10⁻¹⁴ for variances and 1.71 × 10⁻¹⁴ for contrast. Those bounds describe this run. The interval computation does not use the host's trigonometric library.

## Perturbation bound

An individual mean enters its own centered contrast with coefficient 27/28. The other 27 means enter with coefficient −1/28 each. Uniform absolute error ε in all means therefore changes any contrast by at most (27/14)ε. The complete nominal codebook survives **ε ≤ 0.00011487951154018**. More generally an additional absolute threshold error η is allowed whenever (27/14)ε + η < 0.000221553343684637.

For an optional physical interpretation, bound changes in each bond, field and pickup coefficient by b, h and k, respectively. First vary bonds and fields linearly while holding the original pickup fixed. The derivative of the pickup mean equals its covariance with the change in the Boltzmann exponent. The original pickup is bounded in magnitude by 8 and the exponent change by 8(b+h), so Cauchy–Schwarz bounds the magnitude of the derivative by 64(b+h). Integration along the path gives the same bound on the mean change. Varying the pickup afterward adds at most 8k. Taking b = h = k = 8 × 10⁻⁷ and η = 10⁻⁵ satisfies the preceding inequality. This is a sufficient worst-case guarantee for the stated model. It does not estimate experimental noise.

## Exhausting fixed panels

For a panel chosen in advance, each hypothesis yields a word in a ternary alphabet. One wrong digit can produce any word within Hamming distance one. Two such balls overlap exactly when their centers have distance at most two. Thus correcting one arbitrary wrong digit requires and suffices to have minimum distance at least three.

For each of 378 distinct hypothesis pairs, mark all positions where their digits differ. The distance on any candidate panel equals the number of marked positions it contains. If one difference mask contains another, dropping the larger mask preserves the minimum for every panel. The script checks all 65,536 subsets. As a second method, `verify.py` forms the no-error and all single-error outputs for each hypothesis directly. It rejects a panel as soon as any two hypotheses can produce the same output.

| Fixed readings | Best minimum distance | Panels correcting one error |
|---:|---:|---:|
| 0–3 | 0 | 0 |
| 4–6 | 1 | 0 |
| 7–8 | 2 | 0 |
| 9 | 3 | 4 |
| 10 | 3 | 180 |
| 11 | 3 | 743 |
| 12 | 4 | 907 |
| 13 | 4 | 443 |
| 14 | 4 | 114 |
| 15 | 4 | 16 |
| 16 | 4 | 1 |

Without a fault the minimum is four fixed readings. With one possible fault the minimum is **nine**. None of the 12,870 eight-reading panels works. Adding readings to a fixed panel cannot decrease its minimum distance, so this independently excludes every smaller panel as well. Exactly four of the 11,440 nine-reading panels work. One uses scans {0,1,3,5,6,7,10,11,14}. The certificate lists all four and every distance histogram.

The codeword digest hashes ASCII lines of the form `i,j,word`, one LF after every line, with pairs in lexicographic order and digits in scan order 0 through 15. It encodes the public response law across all hypotheses.
