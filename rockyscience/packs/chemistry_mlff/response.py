"""User-supplied electrostatic and barrier data only. No fitting or task lookup."""
from __future__ import annotations

import math
from rockyscience._native import number

_sum = math.fsum


def _vector(row, n, floor=-1e6):
    if type(row) is not list or len(row) != n:
        raise ValueError(f"Expected an array of {n} numbers.")
    return [number(x, minimum=floor, maximum=1e6) for x in row]


def _dot(x, y):
    return _sum(a*b for a, b in zip(x, y, strict=True))


def _cholesky(a, scale):
    """Factor the Hessian on charge-neutral displacements, not the full Hessian."""
    n = len(a)
    lower = [[0.]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            rem = a[i][j] - _dot(lower[i][:j], lower[j][:j])
            if i == j:
                if rem <= 1e-8 * scale:
                    raise ValueError("Charge response is singular, unstable or ill-conditioned.")
                lower[i][i] = math.sqrt(rem)
            else:
                lower[i][j] = rem / lower[j][j]
    return lower


def _forward(lower, rhs):
    y = []
    for i, v in enumerate(rhs):
        y.append((v - _dot(lower[i][:i], y)) / lower[i][i])
    return y


def _charges(lower, rhs):
    y = _forward(lower, rhs)
    n = len(y)
    q = [0.] * n
    for j in reversed(range(n)):
        q[j] = (y[j] - _sum(lower[i][j]*q[i] for i in range(j+1, n))) / lower[j][j]
    return q + [-_sum(q)]


def qeq(request):
    """Solve one neutral cluster and obtain d(dipole)/d(field) analytically."""
    if request.keys() != {"op", "coords", "chi", "hardness", "softening", "field"}:
        raise ValueError("Use op, coords, chi, hardness, softening and field.")
    points = request["coords"]
    if type(points) is not list or not 2 <= len(points) <= 64:
        raise ValueError("Specify 2 to 64 sites.")
    n = len(points)
    r = [_vector(row, 3) for row in points]
    field = _vector(request["field"], 3)
    chi = _vector(request["chi"], n)
    j = _vector(request["hardness"], n, floor=1e-6)
    a = number(request["softening"], minimum=1e-6, maximum=1e6)
    h = [[0.] * n for _ in r]
    for i in range(n):
        h[i][i] = j[i]
        for k in range(i):
            h[i][k] = h[k][i] = 1 / math.hypot(math.dist(r[i], r[k]), a)
    # Eliminate the last charge using q_last = -sum(q_other).
    m = n - 1
    rel = [[v-u for v, u in zip(row, r[-1])] for row in r[:-1]]
    projected = [[_sum((h[i][k], -h[i][-1], -h[k][-1], j[-1]))
                  for k in range(m)] for i in range(m)]
    lower = _cholesky(projected, max(map(max, h)))
    zero = [chi[-1]-v for v in chi[:-1]]
    rhs = [v + _dot(x, field) for v, x in zip(zero, rel)]
    q = _charges(lower, rhs)
    perm = _charges(lower, zero)
    axes = list(zip(*rel))
    response = [_forward(lower, col) for col in axes]
    # A Gram matrix enforces reciprocity, including a zero mode for planar input.
    alpha = [[_dot(u, v) for v in response] for u in response]
    force = [[qi*x for x in field] for qi in q]
    for i in range(n):
        for k in range(i):
            strength = q[i]*q[k]*h[i][k]**3
            for d in range(3):
                component = strength * (r[i][d]-r[k][d])
                force[i][d] += component
                force[k][d] -= component
    resid = max(abs(_dot(row, q[:-1])-v) for row, v in zip(projected, rhs))
    if resid > 1e-8 * max(1., max(map(abs, rhs))):
        raise ValueError("Charge stationarity residual too large.")
    return dict(op=request["op"], charges=q, energy=-0.5*_dot(q[:-1], rhs),
                permanent_dipole=[_dot(perm[:-1], col) for col in axes],
                dipole=[_dot(q[:-1], col) for col in axes],
                polarizability=alpha, forces=force, projected_residual=resid,
                net_charge=_sum(q), net_force=[_sum(axis) for axis in zip(*force)])


def _matrix2(rows):
    if type(rows) is not list or len(rows) != 2:
        raise ValueError("Expected two rows.")
    (a, b), (c, d) = (_vector(row, 2) for row in rows)
    if b != c:
        raise ValueError("Expected a symmetric 2 by 2 matrix.")
    det = a*d - b*b
    if abs(det) <= 1e-8 * max(abs(a), abs(b), abs(d))**2 or abs(det) < 1e-100:
        raise ValueError("Degenerate or ill-conditioned curvature or mobility.")
    return a, b, d, det


def langer(request):
    """Overdamped harmonic rate at user-supplied stationary points in two dimensions."""
    if request.keys() != {"op", "well", "saddle", "mobility", "barrier", "kbt"}:
        raise ValueError("Use op, well, saddle, mobility, barrier and kbt.")
    barrier = number(request["barrier"], minimum=1e-12, maximum=1e6)
    kbt = number(request["kbt"], minimum=1e-12, maximum=1e6)
    w, _, _, dw = _matrix2(request["well"])
    a, b, d, ds = _matrix2(request["saddle"])
    u, v, z, dm = _matrix2(request["mobility"])
    if w <= 0 or dw <= 0 or ds >= 0 or u <= 0 or dm <= 0:
        raise ValueError("Require a stable well, index-one saddle and positive definite mobility.")
    # Negative determinant gives opposite signs. Avoid cancellation for the small root.
    def positive_root(trace, determinant):
        discr = math.hypot(trace, 2 * math.sqrt(-determinant))
        return (trace + discr) / 2 if trace >= 0 else -2 * determinant / (discr - trace)
    mu = positive_root(-_sum((u*a, 2*v*b, z*d)), dm*ds)
    pos = positive_root(a+d, ds)
    prefactor = mu/(2*math.pi) * math.sqrt(dw / -ds)
    log_k = math.log(prefactor) - barrier/kbt
    rate = math.exp(log_k)
    return dict(op=request["op"], saddle_eigenvalues=[ds/pos, pos], growth_rate=mu,
                prefactor=prefactor, log_rate=log_k, rate=rate, underflow=rate == 0.)


def fit_force(request, evaluate):
    """Fit three pair corrections to observed force vectors with reorthogonalized QR."""
    if request.keys() != {"op", "model", "samples"}:
        raise ValueError("Use op, model and samples.")
    model, samples = request["model"], request["samples"]
    if type(samples) is not list or not 1 <= len(samples) <= 16:
        raise ValueError("Supply one to sixteen independent structure records.")
    if type(model) is not dict or type(model.get("delta")) is not list or len(model["delta"]) != 3:
        raise ValueError("Supply the baseline model and three delta shapes with rc and w.")
    shapes = []
    for d in model["delta"]:
        if type(d) is not dict or d.keys() != {"rc","w"}:
            raise ValueError("Specify rc and w only. Amplitudes will be inferred.")
        shapes.append(dict(rc=number(d["rc"], minimum=0, maximum=1e6),
                           w=number(d["w"], minimum=1e-6, maximum=1e6), c=0.))
    pure = dict(model, delta=shapes)
    cols = [[], [], []]
    target = []
    for record in samples:
        if type(record) is not dict or record.keys() != {"coords48","forces48_eV_A"}:
            raise ValueError("A sample needs coords48 and forces48_eV_A.")
        pos = _vector(record["coords48"], 48)
        obs = _vector(record["forces48_eV_A"], 48)
        base = evaluate(dict(op="gupta_eval", model=pure, coords48=pos))["forces48_eV_A"]
        target.extend(number(f-u, minimum=-1e9, maximum=1e9) for f,u in zip(obs, base, strict=True))
        # Derivatives of the three Gaussian pair energies at unit amplitude.
        jac = [[0.]*48 for _ in cols]
        for i in range(16):
            for j in range(i):
                a = model["species"][i] + model["species"][j]
                dx = [pos[3*i+d]-pos[3*j+d] for d in range(3)]
                r = math.hypot(*dx)
                if r < 1e-6:
                    raise ValueError("Pair separation too small.")
                width = shapes[a]["w"]
                z = (r-shapes[a]["rc"]) / width
                fac = 2*z*math.exp(-z*z) / (r*width)
                for k, dist in enumerate(dx):
                    jac[a][3*i+k] += fac*dist
                    jac[a][3*j+k] -= fac*dist
        for c, data in zip(cols, jac):
            c.extend(data)
    basis = []
    upper = [[0.]*3 for _ in cols]
    scale = max(math.hypot(*c) for c in cols)
    for j, original in enumerate(cols):
        col = original[:]
        for _ in range(2):
            for i, q in enumerate(basis):
                r = _dot(col, q)
                upper[i][j] += r
                col = [x-r*y for x,y in zip(col, q)]
        diag = upper[j][j] = math.hypot(*col)
        if diag <= 1e-10 * max(1., scale):
            raise ValueError("Insufficient information. Measure another structure or change the design.")
        basis.append([x/diag for x in col])
    coeff = [0.]*3
    for i in reversed(range(3)):
        coeff[i] = (_dot(target,basis[i]) - _dot(upper[i],coeff)) / upper[i][i]
    residual = [_dot(row, coeff)-v for row,v in zip(zip(*cols),target)]
    return dict(op=request["op"], amplitudes_eV=coeff, force_components=len(target),
                fit_rmse_eV_A=math.sqrt(_dot(residual,residual)/len(target)),
                min_relative_pivot=min(upper[i][i] for i in range(3))/scale)
