#!/usr/bin/env python3
"""Regenerate every CSV file in this folder (needs only Python and numpy):

    python3 simulations/simulate.py

The solver is checked first; if one of these checks fails, the script exits
with a nonzero status and writes nothing. Next the profiles of the cubic
equation are computed; if one leaves [-1, 1], the script exits with a nonzero
status after writing solver_checks.csv, and writes no other file. The seeds
are fixed.
"""
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent

# ---------------------------------------------------------------- solver
MODES = 63          # Fourier modes |k| <= MODES are kept
GRID = 256          # >= 4*MODES+1, so u^3 has no aliasing on the kept modes
LAM = 4 * np.pi**2 * np.arange(MODES + 1.0)**2
X = np.arange(GRID) / GRID

HEAT_TOL = 1e-12
ORDER_RANGE = (1.8, 2.2)


def cubic(u):
    return u - u**3


def zero(u):
    return np.zeros_like(u)


def u_initial(x):
    return 0.1 + 0.5 * np.sin(2 * np.pi * x) + 0.4 * np.cos(6 * np.pi * x)


def phi(z):
    """phi1(z) = (e^z-1)/z and phi2(z) = (e^z-1-z)/z^2.

    For |z| < 1/2 the Taylor series are used, which avoids cancellation."""
    small = np.abs(z) < 0.5
    s1, s2 = np.zeros_like(z), np.zeros_like(z)
    term = np.ones_like(z)                      # z^n / n!
    for n in range(18):
        s1 += term / (n + 1)
        s2 += term / ((n + 1) * (n + 2))
        term = term * np.where(small, z, 0.0) / (n + 1)
    w = np.where(small, 1.0, z)                 # dummy value where unused
    p1 = np.where(small, s1, np.expm1(w) / w)
    p2 = np.where(small, s2, (np.expm1(w) - w) / w**2)
    return p1, p2


def to_hat(u):
    return np.fft.rfft(u)[:MODES + 1] / GRID


def to_grid(c):
    return np.fft.irfft(c, n=GRID) * GRID


def solve(f, u0, h, times):
    """ETDRK2 for u_t = u_xx + f(u); returns grid values at the given times."""
    z = -h * LAM
    E = np.exp(z)
    p1, p2 = phi(z)
    c = to_hat(u0)
    step, out = 0, []
    for t in times:
        n = round(t / h)
        assert abs(n * h - t) < 1e-9
        while step < n:
            fc = to_hat(f(to_grid(c)))
            a = E * c + h * p1 * fc
            c = a + h * p2 * (to_hat(f(to_grid(a))) - fc)
            step += 1
        out.append(to_grid(c))
    return np.array(out)


def check_solver():
    rows, ok = [], True
    # Heat equation: every mode is multiplied by exp(-lambda_k t).
    t = 0.01
    exact = (0.1 + 0.5 * np.exp(-4 * np.pi**2 * t) * np.sin(2 * np.pi * X)
             + 0.4 * np.exp(-36 * np.pi**2 * t) * np.cos(6 * np.pi * X))
    err = np.max(np.abs(solve(zero, u_initial(X), 1e-3, [t])[0] - exact))
    ok &= bool(err < HEAT_TOL)
    rows.append(("heat_max_error", 1e-3, err))
    # Cubic equation: successive differences under step halving.
    for t in (0.1, 1.0):
        steps = [0.0025 / 2**j for j in range(5)]
        sol = [solve(cubic, u_initial(X), h, [t])[0] for h in steps]
        diff = [np.max(np.abs(a - b)) for a, b in zip(sol, sol[1:])]
        for h, d0, d1 in zip(steps[1:], diff, diff[1:]):
            order = np.log2(d0 / d1)
            ok &= bool(ORDER_RANGE[0] < order < ORDER_RANGE[1])
            rows.append((f"cubic_order_t{t:g}", h, order))
    for name, h, value in rows:
        print(f"{name:20s} h={h:<8g} {value:.6g}")
    return ok, rows


# ---------------------------------------------------------------- profiles
PROFILE_TIMES = [0.0, 0.005, 0.02, 0.1, 1.0, 3.0]
PROFILE_STEP = 5e-4


def profiles():
    u = solve(cubic, u_initial(X), PROFILE_STEP, PROFILE_TIMES)
    top = np.max(np.abs(u))
    print(f"profiles: max |u| = {top:.6f}")
    if top > 1:
        sys.exit("FAILED: a profile leaves [-1, 1]")
    cols = np.column_stack([np.append(X, 1.0), np.hstack([u, u[:, :1]]).T])
    head = "x," + ",".join(f"u{i}" for i in range(len(PROFILE_TIMES)))
    np.savetxt(OUT / "cubic_profiles.csv", cols, delimiter=",", header=head,
               comments="", fmt="%.8f")


# ---------------------------------------------------------------- posterior
ALPHA, DIM = 2, 1
K = 32                      # Fourier modes |k| <= K, so 2K+1 coefficients
SIGMA = 0.01
T, T0 = 0.1, 0.01
AMPLITUDE, DECAY = 5.0, 2.6
N_VALUES = [int(round(10**(j / 2))) for j in range(4, 13)]     # 1e2 .. 1e6
REPS = 40
SEED = 20261230
CHUNK = 20000

FREQ = np.concatenate([[0], np.repeat(np.arange(1, K + 1), 2)])
LAMK = 4 * np.pi**2 * FREQ**2.0
TAU = np.sqrt(1 + LAMK)
# Order of the basis: 1, sqrt2 cos 2 pi x, sqrt2 sin 2 pi x, sqrt2 cos 4 pi x, ...
# Signs of the true coefficients repeat +, +, -, - in this order.
TRUTH = AMPLITUDE * TAU**(-DECAY) * np.resize([1, 1, -1, -1], 2 * K + 1)


def design(t, x):
    """Rows (e^{-lambda_k t} phi_k(x))_k of the regression matrix."""
    powers = np.empty((len(x), K), dtype=complex)
    powers[:] = np.exp(2j * np.pi * x)[:, None]
    np.cumprod(powers, axis=1, out=powers)      # e^{2 pi i k x}, k = 1..K
    A = np.empty((len(x), 2 * K + 1))
    A[:, 0] = 1
    A[:, 1::2] = np.sqrt(2) * powers.real
    A[:, 2::2] = np.sqrt(2) * powers.imag
    decay = np.exp(-np.outer(t, LAMK))
    decay[decay < 1e-30] = 0      # negligible; subnormal numbers are very slow
    A *= decay
    return A


def posterior_mean(gram, xty, n):
    """Solve (X'X/sigma^2 + Lambda) m = X'Y/sigma^2, preconditioned by Lambda."""
    j_n = n**(1 / (2 * ALPHA + 2 + DIM))        # N delta_N^2 = J_N^d
    d = 1 / np.sqrt(j_n**DIM * TAU**(2 * ALPHA))
    M = np.eye(len(d)) + np.outer(d, d) * gram / SIGMA**2
    return d * np.linalg.solve(M, d * xty / SIGMA**2)


def squared_errors(start, seed):
    """Squared L2 errors for one data set, at all N (the data sets are nested)."""
    # Separate streams, so that the data do not depend on the chunk size.
    rt, rx, re = (np.random.default_rng(s) for s in seed.spawn(3))
    gram = np.zeros((2 * K + 1, 2 * K + 1))
    xty = np.zeros(2 * K + 1)
    done, out = 0, []
    for n in N_VALUES:
        while done < n:
            m = min(CHUNK, n - done)
            t = start + (T - start) * rt.random(m)
            A = design(t, rx.random(m))
            y = A @ TRUTH + SIGMA * re.standard_normal(m)
            gram += A.T @ A
            xty += A.T @ y
            done += m
        out.append(np.sum((posterior_mean(gram, xty, n) - TRUTH)**2))
    return np.array(out)


def slope(n, rmse):
    return np.polyfit(np.log(n), np.log(rmse), 1)[0]


def posterior():
    cols, slopes = [np.array(N_VALUES)], []
    for start in (0.0, T0):
        # The same seeds for both windows (common random numbers).
        seeds = np.random.SeedSequence(SEED).spawn(REPS)
        sq = np.array([squared_errors(start, s) for s in seeds])
        rmse = np.sqrt(sq.mean(axis=0))
        se = sq.std(axis=0, ddof=1) / np.sqrt(REPS) / (2 * rmse)   # delta method
        cols += [rmse, se]
        # Least-squares slopes; jackknife standard errors over the data sets.
        for first in (N_VALUES[0], 10000):
            use = np.array(N_VALUES) >= first
            n = np.array(N_VALUES)[use]
            value = slope(n, rmse[use])
            leave = np.array([slope(n, np.sqrt(np.delete(sq, i, 0).mean(axis=0))[use])
                              for i in range(REPS)])
            jse = np.sqrt((REPS - 1) * np.mean((leave - leave.mean())**2))
            slopes.append((start, first, N_VALUES[-1], value, jse))
    table = np.column_stack(cols)
    np.savetxt(OUT / "posterior_error.csv", table, delimiter=",", comments="",
               header="N,rmse_full,se_full,rmse_late,se_late",
               fmt=["%d"] + ["%.8g"] * 4)
    np.savetxt(OUT / "posterior_slopes.csv", slopes, delimiter=",", comments="",
               header="window_start,N_min,N_max,slope,se",
               fmt=["%g", "%d", "%d", "%.6f", "%.6f"])
    print(table)
    print(np.array(slopes))


def main():
    ok, rows = check_solver()
    if not ok:
        sys.exit("FAILED: solver check")
    with open(OUT / "solver_checks.csv", "w") as fh:
        fh.write("check,h,value\n")
        for name, h, value in rows:
            fh.write(f"{name},{h:g},{value:.4g}\n")
    profiles()
    posterior()


if __name__ == "__main__":
    main()
