# When local spectra hide the direction of transport

Two opposite fluxes in a four-resonator ring produce identical local
spectra at every port and every real frequency with zero applied bias.
Despite this agreement, a unit drive can induce **65 times** as much
response power at a neighboring site for one flux as for the other.
A controlled bias distinguishes the two using a single local reading.

This synthetic example uses no measured data. The ratio applies to the
specified ring and operating point only. The example establishes an
observability limitation and one way to remove it in an ideal ring. It
does not estimate performance on larger arrays or with unknown loss,
couplings or detector calibration.

## Reproduce

Use standard-library Python 3.10 or newer with assertions enabled. In this
directory run

```sh
python3 -ISB ring.py
python3 -ISB ring.py | cmp - record.json
```

The first command prints the complete record. The optional second command
compares those bytes to [record.json](record.json). The program reads
no files and requires no network. It computes the special cases with
rational arithmetic and checks them independently by direct complex matrix
inversion. The recorded checks span 1,275 triples of frequency, loss and
flux, plus 51 recoveries with two bias settings, at absolute tolerance
10⁻¹¹. The identities below justify the statements over continuous
frequency and flux.

## Model and sign ambiguity

Number four identical resonators 0 through 3 around a ring. Use unit
coupling, zero onsite frequencies, uniform loss γ > 0 and indices modulo
four. The intrinsic flux φ and applied bias β add to θ = φ + β. In radians,

    H[j+1,j] = exp(iθ/4),    H[j,j+1] = exp(−iθ/4).

All other entries vanish. Define z = ω + iγ and G = (zI − H)⁻¹. The
local spectral signal at site j is −Im G[j,j]. A unit drive at site 0
gives amplitude G[j,0] at site j. Response power here means squared
amplitude in these dimensionless units.

Since H(−θ) = H(θ)ᵀ, inversion at the same z gives G(−θ) = G(θ)ᵀ.
Consequently every diagonal response is unchanged. This transpose argument
also applies to nonuniform real onsite terms and real diagonal losses when
all hopping phases reverse together. At β = 0 even a complete sweep of
local spectra cannot resolve the sign of φ.

## What changes at a remote port

The four Fourier modes have eigenvalues 2 cos(θ/4 − kπ/2) for k = 0,1,2,3.
Taking their characteristic polynomial gives

    D(z) = det(zI − H) = z⁴ − 4z² + 2 − 2 cos θ.

From the cofactors for the two neighbors of the source,

    G[1,0] = exp( iθ/4) (z² − 1 + exp(−iθ)) / D(z),
    G[3,0] = exp(−iθ/4) (z² − 1 + exp( iθ)) / D(z).

The power difference is −8ωγ sin θ / |D(z)|². With γ = 1/2 at zero
bias and ω = 1, the two fluxes exchange the bright and dim ports.

| Intrinsic flux | Power at 1 | Power at 3 |
|---|---:|---:|
| +π/2 | 16/2129 | 1040/2129 |
| −π/2 | 1040/2129 | 16/2129 |

## Which measurement separates the alternatives

The diagonal entries coincide by cyclic symmetry. The trace of G is
D′(z)/D(z), so each diagonal entry is (z³ − 2z)/D(z). At zero frequency
the local signal is

    L(β) = γ(γ² + 2) / (γ⁴ + 4γ² + 2 − 2 cos(φ + β)).

At γ = 1/2 the two zero-bias readings are both 18/49. Applying β = π/2
changes them to 2/9 for φ = +π/2 and 18/17 for φ = −π/2. These predictions
differ by 128/153. For the two stated alternatives and an absolute error
bound ε, the corresponding intervals are disjoint exactly when ε < 64/153.

More generally, with known γ and exact signals, the zero-frequency reading
at β = 0 determines cos φ. A second at β = π/2 determines −sin φ through
the same formula. Together they determine the flux modulo 2π. A bias equal
to a multiple of π retains the original sign ambiguity.
