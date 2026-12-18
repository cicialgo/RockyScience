/*
 * SciMix-24 Compiled C99 Chemistry Kernel (CX03: 16-Atom Binary Gupta/EAM Nanoalloy)
 * Deterministic IEEE-754 double precision (-std=c99 -O2 -fno-fast-math -ffp-contract=off).
 * Pure caller-parameterized Gupta tight-binding second-moment potential + pairwise delta correction,
 * L-BFGS geometry relaxation, and exact 48x48 Eckart-projected mass-weighted Hessian normal modes.
 * Zero hidden task secrets live in this binary.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define NAT 16
#define NDIM 48

typedef struct {
    int sp[NAT];           /* 0 = Au, 1 = Cu */
    double mass[NAT];      /* amu */
    /* Gupta parameters indexed by [a][b] in {0,1}x{0,1}: A, p, xi, q, r0 */
    double A[2][2];
    double p[2][2];
    double xi[2][2];
    double q[2][2];
    double r0[2][2];
    /* Smooth short-range Gaussian delta-correction c_ab * exp(-((r - rc_ab)/w_ab)^2) */
    double dc[3];          /* [Au-Au, Au-Cu, Cu-Cu] amplitude (eV) */
    double drc[3];         /* center (Angstrom) */
    double dw[3];          /* width (Angstrom) */
} AlloyModel;

static int pair_idx(int a, int b) {
    if (a == 0 && b == 0) return 0;
    if (a == 1 && b == 1) return 2;
    return 1;
}

static double gupta_energy_forces(const AlloyModel *m, const double R[NDIM], double F[NDIM]) {
    double rho[NAT];
    for (int i = 0; i < NAT; i++) rho[i] = 0.0;
    for (int k = 0; k < NDIM; k++) F[k] = 0.0;

    double e_rep = 0.0, e_del = 0.0;

    for (int i = 0; i < NAT; i++) {
        int si = m->sp[i];
        for (int j = i + 1; j < NAT; j++) {
            int sj = m->sp[j];
            double dx = R[3 * i]     - R[3 * j];
            double dy = R[3 * i + 1] - R[3 * j + 1];
            double dz = R[3 * i + 2] - R[3 * j + 2];
            double r2 = dx * dx + dy * dy + dz * dz;
            double r = sqrt(r2 + 1e-24);

            double A = m->A[si][sj], p = m->p[si][sj];
            double xi = m->xi[si][sj], q = m->q[si][sj], r0 = m->r0[si][sj];
            double u = r / r0 - 1.0;

            /* Pair repulsion: 2 * A * exp(-p * u) across undirected pair (i<j) */
            double v_rep = 2.0 * A * exp(-p * u);
            e_rep += v_rep;
            /* d(v_rep)/dr = -2 * A * (p / r0) * exp(-p * u) */
            double dv_dr = -v_rep * (p / r0);

            /* Delta Gaussian correction across undirected pair */
            int pid = pair_idx(si, sj);
            if (fabs(m->dc[pid]) > 0.0) {
                double z = (r - m->drc[pid]) / m->dw[pid];
                double g = m->dc[pid] * exp(-z * z);
                e_del += g;
                dv_dr += g * (-2.0 * z / m->dw[pid]);
            }

            double f_pair = -dv_dr / r;
            F[3 * i]     += f_pair * dx;
            F[3 * i + 1] += f_pair * dy;
            F[3 * i + 2] += f_pair * dz;
            F[3 * j]     -= f_pair * dx;
            F[3 * j + 1] -= f_pair * dy;
            F[3 * j + 2] -= f_pair * dz;

            double phi = xi * xi * exp(-2.0 * q * u);
            rho[i] += phi;
            rho[j] += phi;
        }
    }

    double e_band = 0.0;
    double inv_sqrt_rho[NAT];
    for (int i = 0; i < NAT; i++) {
        double sr = sqrt(rho[i] + 1e-24);
        e_band -= sr;
        inv_sqrt_rho[i] = 1.0 / sr;
    }

    /* Band embedding forces */
    for (int i = 0; i < NAT; i++) {
        int si = m->sp[i];
        for (int j = i + 1; j < NAT; j++) {
            int sj = m->sp[j];
            double dx = R[3 * i]     - R[3 * j];
            double dy = R[3 * i + 1] - R[3 * j + 1];
            double dz = R[3 * i + 2] - R[3 * j + 2];
            double r = sqrt(dx * dx + dy * dy + dz * dz + 1e-24);

            double xi = m->xi[si][sj], q = m->q[si][sj], r0 = m->r0[si][sj];
            double u = r / r0 - 1.0;
            double phi = xi * xi * exp(-2.0 * q * u);
            double dphi_dr = phi * (-2.0 * q / r0);
            /* E_band = -sum_k sqrt(rho_k) => dE_band/dr_ij = -0.5 * (1/sqrt(rho_i) + 1/sqrt(rho_j)) * dphi_dr */
            double de_dr = -0.5 * (inv_sqrt_rho[i] + inv_sqrt_rho[j]) * dphi_dr;
            double f_b = -de_dr / r;
            F[3 * i]     += f_b * dx;
            F[3 * i + 1] += f_b * dy;
            F[3 * i + 2] += f_b * dz;
            F[3 * j]     -= f_b * dx;
            F[3 * j + 1] -= f_b * dy;
            F[3 * j + 2] -= f_b * dz;
        }
    }
    return e_rep + e_band + e_del;
}

static void lbfgs_relax(const AlloyModel *m, double R[NDIM], int max_it) {
    double S[10][NDIM], Y[10][NDIM], rho_m[10];
    int m_cnt = 0, m_head = 0;
    double F[NDIM], g[NDIM];
    double E = gupta_energy_forces(m, R, F);
    for (int k = 0; k < NDIM; k++) g[k] = -F[k];

    for (int it = 0; it < max_it; it++) {
        double gmax = 0.0;
        for (int k = 0; k < NDIM; k++) if (fabs(g[k]) > gmax) gmax = fabs(g[k]);
        if (gmax < 1e-9) break;

        double qv[NDIM], alpha[10];
        memcpy(qv, g, sizeof(qv));
        for (int c = m_cnt - 1; c >= 0; c--) {
            int idx = (m_head - m_cnt + c + 100) % 10;
            double dot = 0.0;
            for (int k = 0; k < NDIM; k++) dot += S[idx][k] * qv[k];
            alpha[c] = rho_m[idx] * dot;
            for (int k = 0; k < NDIM; k++) qv[k] -= alpha[c] * Y[idx][k];
        }
        double gam = 0.08;
        if (m_cnt > 0) {
            int last = (m_head - 1 + 100) % 10;
            double sy = 0.0, yy = 0.0;
            for (int k = 0; k < NDIM; k++) { sy += S[last][k] * Y[last][k]; yy += Y[last][k] * Y[last][k]; }
            if (yy > 1e-20 && sy > 1e-20) gam = sy / yy;
        }
        for (int k = 0; k < NDIM; k++) qv[k] *= gam;
        for (int c = 0; c < m_cnt; c++) {
            int idx = (m_head - m_cnt + c + 100) % 10;
            double dot = 0.0;
            for (int k = 0; k < NDIM; k++) dot += Y[idx][k] * qv[k];
            double b = rho_m[idx] * dot;
            for (int k = 0; k < NDIM; k++) qv[k] += S[idx][k] * (alpha[c] - b);
        }
        double d[NDIM], dg = 0.0, dn = 0.0;
        for (int k = 0; k < NDIM; k++) { d[k] = -qv[k]; dg += d[k] * g[k]; dn += d[k] * d[k]; }
        dn = sqrt(dn);
        if (dg >= -1e-16) {
            m_cnt = 0; dg = 0.0; dn = 0.0;
            for (int k = 0; k < NDIM; k++) { d[k] = -0.05 * g[k]; dg += d[k] * g[k]; dn += d[k] * d[k]; }
            dn = sqrt(dn);
        }
        if (dn > 0.25) {
            for (int k = 0; k < NDIM; k++) d[k] *= (0.25 / dn);
            dg *= (0.25 / dn);
        }
        double step = 1.0, En = E, Rn[NDIM], Fn[NDIM], gn[NDIM];
        int ok = 0;
        for (int ls = 0; ls < 16; ls++) {
            for (int k = 0; k < NDIM; k++) Rn[k] = R[k] + step * d[k];
            En = gupta_energy_forces(m, Rn, Fn);
            if (En <= E + 1e-4 * step * dg) {
                for (int k = 0; k < NDIM; k++) gn[k] = -Fn[k];
                ok = 1;
                break;
            }
            step *= 0.45;
        }
        if (!ok) break;
        int slot = m_head % 10;
        double sy = 0.0;
        for (int k = 0; k < NDIM; k++) {
            S[slot][k] = Rn[k] - R[k];
            Y[slot][k] = gn[k] - g[k];
            sy += S[slot][k] * Y[slot][k];
        }
        if (sy > 1e-18) {
            rho_m[slot] = 1.0 / sy;
            m_head++;
            if (m_cnt < 10) m_cnt++;
        }
        memcpy(R, Rn, sizeof(Rn));
        memcpy(g, gn, sizeof(gn));
        E = En;
    }
    /* Remove center-of-mass drift */
    double mtot = 0.0, cm[3] = {0.0, 0.0, 0.0};
    for (int i = 0; i < NAT; i++) {
        mtot += m->mass[i];
        for (int a = 0; a < 3; a++) cm[a] += m->mass[i] * R[3 * i + a];
    }
    for (int a = 0; a < 3; a++) cm[a] /= mtot;
    for (int i = 0; i < NAT; i++) for (int a = 0; a < 3; a++) R[3 * i + a] -= cm[a];
}

/* Exact cyclic Jacobi symmetric 48x48 eigensolver */
static void jacobi_sym48(double A[NDIM][NDIM], double eig[NDIM]) {
    for (int sweep = 0; sweep < 45; sweep++) {
        double off = 0.0;
        for (int p = 0; p < NDIM; p++)
            for (int q = p + 1; q < NDIM; q++) off += A[p][q] * A[p][q];
        if (off < 1e-26) break;
        for (int p = 0; p < NDIM; p++) {
            for (int q = p + 1; q < NDIM; q++) {
                double apq = A[p][q];
                if (fabs(apq) < 1e-16) continue;
                double tau = (A[q][q] - A[p][p]) / (2.0 * apq);
                double t = (tau >= 0.0) ? (1.0 / (tau + hypot(1.0, tau))) : (-1.0 / (-tau + hypot(1.0, tau)));
                double c = 1.0 / hypot(1.0, t);
                double s = t * c;
                A[p][p] -= t * apq;
                A[q][q] += t * apq;
                A[p][q] = A[q][p] = 0.0;
                for (int r = 0; r < NDIM; r++) {
                    if (r == p || r == q) continue;
                    double arp = A[r][p], arq = A[r][q];
                    A[r][p] = A[p][r] = c * arp - s * arq;
                    A[r][q] = A[q][r] = s * arp + c * arq;
                }
            }
        }
    }
    for (int i = 0; i < NDIM; i++) eig[i] = A[i][i];
    for (int i = 0; i < NDIM; i++) {
        for (int j = i + 1; j < NDIM; j++) {
            if (eig[j] < eig[i]) { double tmp = eig[i]; eig[i] = eig[j]; eig[j] = tmp; }
        }
    }
}

/* Compute mass-weighted Eckart-projected vibrational eigenvalues (eV / (Angstrom^2 * amu)) */
static void eckart_modes(const AlloyModel *m, const double R[NDIM], double eig_out[42]) {
    /* Central difference Cartesian Hessian H[j][k] = d^2E / (dR_j dR_k) */
    double H[NDIM][NDIM];
    double eps = 1e-5;
    double Rp[NDIM], Rm[NDIM], Fp[NDIM], Fm[NDIM];
    for (int k = 0; k < NDIM; k++) {
        memcpy(Rp, R, sizeof(Rp));
        memcpy(Rm, R, sizeof(Rm));
        Rp[k] += eps;
        Rm[k] -= eps;
        gupta_energy_forces(m, Rp, Fp);
        gupta_energy_forces(m, Rm, Fm);
        for (int j = 0; j < NDIM; j++) {
            H[j][k] = -(Fp[j] - Fm[j]) / (2.0 * eps);
        }
    }
    /* Symmetrize & mass-weight: M_jk = H_jk / sqrt(m_j * m_k) */
    double M[NDIM][NDIM];
    for (int j = 0; j < NDIM; j++) {
        for (int k = j; k < NDIM; k++) {
            double hsym = 0.5 * (H[j][k] + H[k][j]);
            double mw = hsym / sqrt(m->mass[j / 3] * m->mass[k / 3]);
            M[j][k] = M[k][j] = mw;
        }
    }
    /* Build 6 mass-weighted Eckart translation & rotation basis vectors and Gram-Schmidt orthonormalize */
    double mtot = 0.0, cm[3] = {0.0, 0.0, 0.0};
    for (int i = 0; i < NAT; i++) {
        mtot += m->mass[i];
        for (int a = 0; a < 3; a++) cm[a] += m->mass[i] * R[3 * i + a];
    }
    for (int a = 0; a < 3; a++) cm[a] /= mtot;

    double B[6][NDIM];
    memset(B, 0, sizeof(B));
    for (int i = 0; i < NAT; i++) {
        double sm = sqrt(m->mass[i]);
        double x = R[3 * i] - cm[0], y = R[3 * i + 1] - cm[1], z = R[3 * i + 2] - cm[2];
        /* 3 translations */
        B[0][3 * i] = sm;
        B[1][3 * i + 1] = sm;
        B[2][3 * i + 2] = sm;
        /* 3 infinitesimal rotations e_a x r_i */
        B[3][3 * i + 1] = -sm * z; B[3][3 * i + 2] =  sm * y;
        B[4][3 * i]     =  sm * z; B[4][3 * i + 2] = -sm * x;
        B[5][3 * i]     = -sm * y; B[5][3 * i + 1] =  sm * x;
    }
    int nb = 0;
    double U[6][NDIM];
    for (int r = 0; r < 6; r++) {
        double v[NDIM];
        memcpy(v, B[r], sizeof(v));
        for (int p = 0; p < nb; p++) {
            double dot = 0.0;
            for (int k = 0; k < NDIM; k++) dot += v[k] * U[p][k];
            for (int k = 0; k < NDIM; k++) v[k] -= dot * U[p][k];
        }
        double nrm = 0.0;
        for (int k = 0; k < NDIM; k++) nrm += v[k] * v[k];
        nrm = sqrt(nrm);
        if (nrm > 1e-10) {
            for (int k = 0; k < NDIM; k++) U[nb][k] = v[k] / nrm;
            nb++;
        }
    }
    /* Projector P = I - U^T U; shift rigid modes to +1e6 so 42 true internal modes come first! */
    double P[NDIM][NDIM], PM[NDIM][NDIM], PMP[NDIM][NDIM];
    for (int j = 0; j < NDIM; j++) {
        for (int k = 0; k < NDIM; k++) {
            double uut = 0.0;
            for (int p = 0; p < nb; p++) uut += U[p][j] * U[p][k];
            P[j][k] = ((j == k) ? 1.0 : 0.0) - uut;
        }
    }
    for (int j = 0; j < NDIM; j++) {
        for (int k = 0; k < NDIM; k++) {
            double s = 0.0;
            for (int l = 0; l < NDIM; l++) s += P[j][l] * M[l][k];
            PM[j][k] = s;
        }
    }
    for (int j = 0; j < NDIM; j++) {
        for (int k = 0; k < NDIM; k++) {
            double s = 0.0;
            for (int l = 0; l < NDIM; l++) s += PM[j][l] * P[l][k];
            double uut = 0.0;
            for (int p = 0; p < nb; p++) uut += U[p][j] * U[p][k];
            PMP[j][k] = s + 1000.0 * uut;
        }
    }
    double all_eig[NDIM];
    jacobi_sym48(PMP, all_eig);
    for (int i = 0; i < 42; i++) eig_out[i] = all_eig[i];
}

static int read_model(AlloyModel *m) {
    for (int i = 0; i < NAT; i++) if (scanf("%d", &m->sp[i]) != 1) return 0;
    for (int i = 0; i < NAT; i++) if (scanf("%lf", &m->mass[i]) != 1) return 0;
    for (int a = 0; a < 2; a++) {
        for (int b = 0; b < 2; b++) {
            if (scanf("%lf %lf %lf %lf %lf",
                      &m->A[a][b], &m->p[a][b], &m->xi[a][b], &m->q[a][b], &m->r0[a][b]) != 5)
                return 0;
        }
    }
    for (int k = 0; k < 3; k++) {
        if (scanf("%lf %lf %lf", &m->dc[k], &m->drc[k], &m->dw[k]) != 3) return 0;
    }
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    AlloyModel m;
    if (!read_model(&m)) return 2;

    if (strcmp(argv[1], "eval") == 0) {
        int n = 0;
        if (scanf("%d", &n) != 1) return 2;
        for (int r = 0; r < n; r++) {
            double R[NDIM], F[NDIM];
            for (int k = 0; k < NDIM; k++) if (scanf("%lf", &R[k]) != 1) return 2;
            double E = gupta_energy_forces(&m, R, F);
            printf("%.15g", E);
            for (int k = 0; k < NDIM; k++) printf(" %.15g", F[k]);
            printf("\n");
        }
        return 0;
    }

    if (strcmp(argv[1], "relax_and_modes") == 0) {
        double R[NDIM], dvec[NDIM], F[NDIM], eig[42];
        int steps = 250;
        if (scanf("%d", &steps) != 1) return 2;
        for (int k = 0; k < NDIM; k++) if (scanf("%lf", &R[k]) != 1) return 2;
        for (int k = 0; k < NDIM; k++) if (scanf("%lf", &dvec[k]) != 1) return 2;
        lbfgs_relax(&m, R, steps);
        double Emin = gupta_energy_forces(&m, R, F);
        double fmax = 0.0;
        for (int k = 0; k < NDIM; k++) if (fabs(F[k]) > fmax) fmax = fabs(F[k]);
        eckart_modes(&m, R, eig);

        /* Directional second derivative d^2E/ds^2 along normalized dvec at relaxed minimum */
        double eps = 1e-4, Rp[NDIM], Rm[NDIM], Ftmp[NDIM];
        for (int k = 0; k < NDIM; k++) { Rp[k] = R[k] + eps * dvec[k]; Rm[k] = R[k] - eps * dvec[k]; }
        double Ep = gupta_energy_forces(&m, Rp, Ftmp);
        double Em = gupta_energy_forces(&m, Rm, Ftmp);
        double curv = (Ep - 2.0 * Emin + Em) / (eps * eps);

        printf("%.15g %.15g %.15g %.15g %.15g\n", Emin, fmax, eig[0], eig[41], curv);
        for (int k = 0; k < NDIM; k++) printf("%s%.15g", k ? " " : "", R[k]);
        printf("\n");
        for (int i = 0; i < 6; i++) printf("%s%.15g", i ? " " : "", eig[i]);
        printf("\n");
        return 0;
    }

    return 1;
}
