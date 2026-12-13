"""Resource metrics, matched-budget evaluator, R_QC and Psi_R (Eqs. 12, 14-17), statistics."""
from __future__ import annotations
import numpy as np
from scipy import stats


# ---------------- Eq. (12): matched-budget accuracy ----------------
def matched_budget_curve(df, budgets, cost_col='cost', val_col='val_acc', test_col='test_acc', group='config'):
    """For each budget C0: among configurations with cost <= C0, select the one with the highest
    mean validation accuracy (over seeds) and report its mean test accuracy (and CI over seeds)."""
    agg = df.groupby(group).agg(cost=(cost_col, 'mean'), val=(val_col, 'mean'), test=(test_col, 'mean'),
                                test_sd=(test_col, 'std'), n=(test_col, 'size')).reset_index()
    per_seed = {k: g[test_col].values for k, g in df.groupby(group)}
    out = []
    for C0 in budgets:
        sub = agg[agg['cost'] <= C0]
        if sub.empty:
            out.append(dict(budget=C0, config=None, test=np.nan, ci_lo=np.nan, ci_hi=np.nan, cost=np.nan, val=np.nan))
            continue
        best = sub.sort_values(['val', 'cost'], ascending=[False, True]).iloc[0]
        _, _, lo, hi = boot_mean_ci(per_seed[best[group]])     # v3: bounded percentile bootstrap
        out.append(dict(budget=C0, config=best[group], test=best['test'], ci_lo=lo,
                        ci_hi=hi, cost=best['cost'], val=best['val']))
    return out


# ---------------- Eq. (14)-(15): cost-normalised ratio ----------------
def r_qc(AQ, CQ, AC, CC):
    return (AQ / CQ) / (AC / CC)


def r_qc_log_sigma(AQ, sAQ, CQ, sCQ, AC, sAC, CC, sCC):
    return np.sqrt((sAQ / AQ) ** 2 + (sAC / AC) ** 2 + (sCQ / CQ) ** 2 + (sCC / CC) ** 2)


# ---------------- Eq. (16)-(17): scaling elasticity ----------------
def psi_hat(E1, E2, C1, C2):
    return -(np.log(E2) - np.log(E1)) / (np.log(C2) - np.log(C1))


def psi_sigma(E1, sE1, E2, sE2, C1, sC1, C2, sC2):
    dlnC = np.log(C2) - np.log(C1)
    psi = psi_hat(E1, E2, C1, C2)
    s_dE = np.sqrt((sE1 / E1) ** 2 + (sE2 / E2) ** 2)
    s_dC = np.sqrt((sC1 / C1) ** 2 + (sC2 / C2) ** 2)
    return np.sqrt(s_dE ** 2 + psi ** 2 * s_dC ** 2) / abs(dlnC)


def psi_reportable(E1, sE1, E2, sE2, C1, sC1, C2, sC2):
    """Manuscript Sec. 7.4.2 conditions (a)-(c); (d) = sigma is always returned alongside."""
    dlnC = np.log(C2) - np.log(C1)
    s_dC = np.sqrt((sC1 / C1) ** 2 + (sC2 / C2) ** 2)
    a = dlnC > 0
    b = abs(dlnC) > 2 * s_dC
    c = (E1 > sE1) and (E2 > sE2) and E1 > 0 and E2 > 0
    return bool(a and b and c), dict(monotone_cost=bool(a), dlnC_resolved=bool(b), error_above_zero=bool(c))


# ---------------- statistics ----------------
def mean_ci(x, conf=0.95):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    n = len(x)
    if n == 0:
        return np.nan, np.nan, np.nan, np.nan
    m, sd = x.mean(), x.std(ddof=1) if n > 1 else 0.0
    h = stats.t.ppf(0.5 + conf / 2, n - 1) * sd / np.sqrt(n) if n > 1 else np.nan
    return m, sd, m - h, m + h


def boot_mean_ci_pct(x, conf=0.95, n_boot=10000, seed=12345):
    """v3: percentile bootstrap CI of the mean over seeds (kept in v4 as a sensitivity column).
    Returns (mean, sd, lo, hi); the interval lies within [min(x), max(x)]."""
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    n = len(x)
    if n == 0:
        return np.nan, np.nan, np.nan, np.nan
    if n == 1:
        return x[0], 0.0, np.nan, np.nan
    rng = np.random.default_rng(seed)
    bm = x[rng.integers(0, n, (n_boot, n))].mean(axis=1)
    lo, hi = np.percentile(bm, [50 - conf * 50, 50 + conf * 50])
    return x.mean(), x.std(ddof=1), lo, hi


def boot_mean_ci(x, conf=0.95, n_boot=100000, seed=12345):
    """v4: bias-corrected and accelerated (BCa) bootstrap CI of the mean over seeds (Efron 1987), 100,000 resamples
    (accuracies are discrete, so endpoints fall on a lattice; 10,000 resamples left a Monte Carlo error of one lattice step).
    Same resamples as boot_mean_ci_pct; the interval is a pair of percentiles of the bootstrap means, so it
    stays within [min(x), max(x)] and an accuracy interval cannot leave [0, 1]. If all values are equal the
    interval collapses to that value. Returns (mean, sd, lo, hi)."""
    from scipy.stats import norm
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    n = len(x)
    if n == 0:
        return np.nan, np.nan, np.nan, np.nan
    if n == 1:
        return x[0], 0.0, np.nan, np.nan
    m = x.mean()
    if np.all(x == x[0]):
        return m, 0.0, m, m
    rng = np.random.default_rng(seed)
    bm = x[rng.integers(0, n, (n_boot, n))].mean(axis=1)
    prop = (np.sum(bm < m) + 0.5 * np.sum(bm == m)) / n_boot
    z0 = norm.ppf(np.clip(prop, 1e-12, 1 - 1e-12))
    jack = (x.sum() - x) / (n - 1)
    d = jack.mean() - jack
    den = 6.0 * (np.sum(d ** 2)) ** 1.5
    acc = np.sum(d ** 3) / den if den > 0 else 0.0
    za = norm.ppf([0.5 - conf / 2, 0.5 + conf / 2])
    adj = norm.cdf(z0 + (z0 + za) / (1 - acc * (z0 + za)))
    lo, hi = np.percentile(bm, 100 * adj)
    return m, x.std(ddof=1), lo, hi


def paired_test(a, b):
    """Wilcoxon signed-rank (two-sided) + paired t; effect sizes: Cohen's d_z and rank-biserial r."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = a - b
    out = dict(n=len(d), mean_diff=float(d.mean()))
    if np.allclose(d, 0):
        out.update(w_p=1.0, t_p=1.0, dz=0.0, r_rb=0.0)
        return out
    w = stats.wilcoxon(a, b, zero_method='wilcox', alternative='two-sided')
    t = stats.ttest_rel(a, b)
    nz = d[d != 0]
    ranks = stats.rankdata(np.abs(nz))
    r_rb = (ranks[nz > 0].sum() - ranks[nz < 0].sum()) / ranks.sum()
    out.update(w_p=float(w.pvalue), t_p=float(t.pvalue),
               dz=float(d.mean() / d.std(ddof=1)) if d.std(ddof=1) > 0 else np.inf, r_rb=float(r_rb))
    return out


def holm(pvals):
    p = np.asarray(pvals, float); m = len(p)
    order = np.argsort(p); adj = np.empty(m)
    run = 0.0
    for i, k in enumerate(order):
        run = max(run, (m - i) * p[k]); adj[k] = min(1.0, run)
    return adj


def bootstrap_ci(stat_fn, arrays, n_boot=2000, seed=0, conf=0.95):
    """PAIRED bootstrap: one index vector per replicate is applied to every array, so arrays must be
    aligned (same seed in the same position) and of equal length."""
    rng = np.random.default_rng(seed)
    n = len(arrays[0])
    if any(len(a) != n for a in arrays):
        raise ValueError('bootstrap_ci: arrays must be aligned and of equal length (paired resampling)')
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        vals.append(stat_fn(*[np.asarray(a)[idx] for a in arrays]))
    vals = np.asarray(vals, float)
    vals = vals[np.isfinite(vals)]
    lo, hi = np.percentile(vals, [50 - conf * 50, 50 + conf * 50]) if len(vals) else (np.nan, np.nan)
    return lo, hi, vals
