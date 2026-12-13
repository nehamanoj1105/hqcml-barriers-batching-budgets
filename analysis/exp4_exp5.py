"""Experiments 4 (matched-budget benchmarking, Eq. 12) and 5 (R_QC, Psi_R; Eqs. 14-17).

Inputs: results/raw/exp3_quantum.jsonl, exp3_classical.jsonl (executed runs).
Cost measures are kept SEPARATE and labelled:
  shots_train            counted training shots (quantum only; never compared with classical FLOPs)
  qpu_exec_s_simulated   shots x t_shot (device execution only, ASSUMED device timings)
  e2e_s_modelled_<t>     DES end-to-end time of the executed barrier trace, blocking, b=32,
                         mean latency t in {0.01, 0.1, 1.0} s, queue 0, + per-circuit load time,
                         with classical time per barrier = HOST-MEASURED classical update time
  host_s_measured        host wall-clock of training (includes classical circuit SIMULATION;
                         not QPU time); classical baselines: measured fit / tuning time
"""
import os, sys, json
import numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.metrics import (matched_budget_curve, r_qc, r_qc_log_sigma, psi_hat, psi_sigma, psi_reportable,
                           mean_ci, paired_test, holm, bootstrap_ci)
from hqcml.des import DESConfig, simulate, t_shot_from_gates
from hqcml.circuits import gate_counts
ROOT = os.path.join(os.path.dirname(__file__), '..')
RAW = os.path.join(ROOT, 'results', 'raw'); PROC = os.path.join(ROOT, 'results', 'processed')
DEV = json.load(open(os.path.join(ROOT, 'configs', 'device.json')))
DESIGN = ['base', 'L1', 'L3', 'S128', 'S256', 'S1024']      # hardware fixed at p2=0.001, r=0.01, n=4
LATS = [0.01, 0.1, 1.0]
SEEDS = list(range(10))
from hqcml.data import make_split as _ms
NVAL = {d: len(_ms(d, 4, 0)['yva']) for d in ('wbcd', 'wine', 'digits')}
NTEST = {d: len(_ms(d, 4, 0)['yte']) for d in ('wbcd', 'wine', 'digits')}


def tshot(model, n, L):
    if model == 'qkm':
        return t_shot_from_gates(2 * n, 2 * len([0] * n) if n > 2 else 2, DEV)
    return t_shot_from_gates(*gate_counts(n, L, 0)[:2], DEV)


def add_costs(q):
    q = q.copy()
    traces = q[q.final].set_index(['dataset', 'model', 'condition', 'seed']).barrier_trace.apply(json.loads)
    rows = []
    for i, r in q.iterrows():
        tr = traces.loc[(r.dataset, r.model, r.condition, r.seed)][:int(r.checkpoint)]
        ts = tshot(r.model, int(r.n), int(r.L))
        d = dict(qpu_exec_s_simulated=r.shots * ts)
        t_cl = r.host_classical_seconds_measured / max(1, r.iterations_executed) if not pd.isna(r.get('host_classical_seconds_measured', np.nan)) else 0.0
        for lat in LATS:
            cfg = DESConfig(t_shot=ts, S=int(r.S), b=32, t_lat=lat, lat_cv=DEV['latency_cv'], queue_mean=0.0, workers=1,
                            mode='blocking', t_cl=t_cl, cl_cv=0.0, t_load=DEV['t_load_per_circuit'], seed=int(r.seed))
            d[f'e2e_s_modelled_{lat}'] = simulate(tr, cfg).total
        frac = sum(tr) / max(1, r.circuits if r.final else sum(traces.loc[(r.dataset, r.model, r.condition, r.seed)]))
        d['host_s_measured'] = r.host_train_seconds_measured if r.final else np.nan
        # Issue 5: inference accounting kept SEPARATE from training cost (never added to it)
        if r.model == 'qkm':
            d['val_inference_circuits'] = r.get('val_inference_circuits', np.nan)
            d['test_inference_circuits'] = r.get('test_inference_circuits', np.nan)
        else:   # VQC: one circuit per evaluated sample (M = 1), derived from the evaluation code path
            d['val_inference_circuits'] = NVAL[r.dataset]; d['test_inference_circuits'] = NTEST[r.dataset]
        d['train_circuits'] = r.circuits; d['train_shots'] = r.shots
        rows.append(d)
    return pd.concat([q.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def exp4(q, c):
    qd = q[q.condition.isin(DESIGN) & q.seed.isin(SEEDS)].copy()
    # v2 checkpoint semantics (Issue 3): a VQC configuration is (optimiser, condition, k) where k indexes a
    # CHECKPOINT record (parameters after k iterations / the k-th COBYLA evaluation point). Final records are
    # independent re-evaluations of the returned model and are not configurations of E4. QKM has one record.
    qd = qd[(qd.model == 'qkm') | (~qd.final)]
    assert not qd.duplicated(subset=['dataset', 'model', 'condition', 'seed', 'checkpoint']).any()
    qd['config'] = qd.model + '|' + qd.condition + '|it' + qd.checkpoint.astype(str)
    # v4 (audit D12): a configuration is a candidate only if it exists for ALL seeds. COBYLA at L=1 stopped
    # early in every seed, so its it75 checkpoint exists for only 3-6 seeds and its it100 checkpoint for none;
    # averaging over the surviving seeds would bias the candidate. Excluded configurations are recorded.
    nseed = qd.groupby(['dataset', 'config']).seed.transform('nunique')
    excl = qd[nseed < len(SEEDS)].groupby(['dataset', 'config']).seed.nunique().reset_index(name='n_seeds')
    excl.to_csv(os.path.join(PROC, 'exp4_excluded_incomplete_configs_v4.csv'), index=False)
    qd = qd[nseed == len(SEEDS)].copy()
    out = []
    for ds in qd.dataset.unique():
        g = qd[qd.dataset == ds]
        for cost in ['shots_train', 'qpu_exec_s_simulated', 'e2e_s_modelled_0.1']:
            col = 'shots' if cost == 'shots_train' else cost
            lo, hi = g[col].min(), g[col].max()
            budgets = np.unique(np.geomspace(lo, hi, 25))
            for fam, gg in [('all_quantum', g)] + [(m, g[g.model == m]) for m in g.model.unique()]:
                for r in matched_budget_curve(gg.assign(cost=gg[col]), budgets, group='config'):
                    r.update(dataset=ds, cost_measure=cost, family=fam); out.append(r)
        # classical: candidates as configurations, cost = measured fit time (host), PCA-4 and full features
        cc = c[(c.dataset == ds) & (c.n == 4) & c.seed.isin(SEEDS)].copy()
        cc['config'] = cc.features + '|' + cc.model + '|' + cc.cand.astype(str)
        budgets = np.unique(np.geomspace(cc.fit_seconds_measured.min(), cc.fit_seconds_measured.max() * 1.01, 25))
        for r in matched_budget_curve(cc.assign(cost=cc.fit_seconds_measured), budgets, group='config'):
            r.update(dataset=ds, cost_measure='host_fit_s_measured', family='classical'); out.append(r)
    A = pd.DataFrame(out)
    A.to_csv(os.path.join(PROC, 'exp4_matched_budget_curves.csv'), index=False)
    # paired optimiser comparison at matched SHOT budgets: for each budget, each optimiser's validation-selected
    # configuration; compare test accuracy across seeds (paired by seed)
    tests = []
    for ds in qd.dataset.unique():
        g = qd[(qd.dataset == ds) & (qd.model != 'qkm')]
        agg = g.groupby(['model', 'config']).agg(cost=('shots', 'mean'), val=('val_acc', 'mean')).reset_index()
        for C0 in [2e5, 1e6, 5e6, 1.5e7]:
            sel = {}
            for m, gm in agg.groupby('model'):
                s = gm[gm.cost <= C0]
                if len(s):
                    sel[m] = s.sort_values(['val', 'cost'], ascending=[False, True]).iloc[0].config
            ms = sorted(sel)
            for i in range(len(ms)):
                for j in range(i + 1, len(ms)):
                    a = g[g.config == sel[ms[i]]].sort_values('seed'); b = g[g.config == sel[ms[j]]].sort_values('seed')
                    t = paired_test(a.test_acc.values, b.test_acc.values)
                    t.update(dataset=ds, budget_shots=C0, A=sel[ms[i]], B=sel[ms[j]], A_mean=a.test_acc.mean(), B_mean=b.test_acc.mean())
                    tests.append(t)
    T = pd.DataFrame(tests)
    if len(T):
        T['w_p_holm'] = holm(T.w_p.values)
    T.to_csv(os.path.join(PROC, 'exp4_optimiser_tests_matched_shots.csv'), index=False)
    return A, T


def exp5(q, c):
    base = q[(q.condition == 'base') & q.final]
    cs = c[c.selected & (c.features == 'pca') & (c.n == 4)]
    qcost = {'qpu_exec_s_simulated': 'QPU exec (simulated)', 'e2e_s_modelled_0.01': 'E2E modelled, 10 ms',
             'e2e_s_modelled_0.1': 'E2E modelled, 100 ms', 'e2e_s_modelled_1.0': 'E2E modelled, 1 s',
             'host_s_measured': 'host simulation (measured)'}
    ccost = {'fit_seconds_measured': 'selected fit (measured)', 'host_tuning_seconds_measured': 'tuning, 4 fits (measured)'}
    R = []
    for ds in base.dataset.unique():
        for qm in base.model.unique():
            a = base[(base.dataset == ds) & (base.model == qm)].set_index('seed')
            for cm in cs.model.unique():
                b = cs[(cs.dataset == ds) & (cs.model == cm)].set_index('seed')
                s = sorted(set(a.index) & set(b.index))
                for qc in qcost:
                    for ccn in ccost:
                        AQ, CQ, AC, CC = a.loc[s].test_acc.values, a.loc[s][qc].values, b.loc[s].test_acc.values, b.loc[s][ccn].values
                        per_seed = r_qc(AQ, CQ, AC, CC)
                        point = r_qc(AQ.mean(), CQ.mean(), AC.mean(), CC.mean())
                        sig = r_qc_log_sigma(AQ.mean(), AQ.std(ddof=1) / np.sqrt(len(s)), CQ.mean(), CQ.std(ddof=1) / np.sqrt(len(s)),
                                             AC.mean(), AC.std(ddof=1) / np.sqrt(len(s)), CC.mean(), CC.std(ddof=1) / np.sqrt(len(s)))
                        # v3: delta method WITH covariances of the paired seed means (gradient of ln R = [1,-1,-1,1])
                        Z = np.vstack([AQ / AQ.mean(), CQ / CQ.mean(), AC / AC.mean(), CC / CC.mean()])
                        Sig = np.cov(Z) / len(s); gvec = np.array([1, -1, -1, 1])
                        sig_cov = float(np.sqrt(max(gvec @ Sig @ gvec, 0.0)))
                        lo, hi, _ = bootstrap_ci(lambda x1, x2, x3, x4: np.log(r_qc(x1.mean(), x2.mean(), x3.mean(), x4.mean())),
                                                 [AQ, CQ, AC, CC], n_boot=2000, seed=1)
                        R.append(dict(dataset=ds, quantum=qm, classical=cm, q_cost=qc, c_cost=ccn, n=len(s), R_QC=point,
                                      log10_R=np.log10(point), sigma_lnR_eq15=sig, sigma_lnR_cov=sig_cov, boot_lnR_lo=lo, boot_lnR_hi=hi,
                                      A_Q=AQ.mean(), C_Q=CQ.mean(), A_C=AC.mean(), C_C=CC.mean(),
                                      accuracy_ratio=AQ.mean() / AC.mean(), cost_ratio=CQ.mean() / CC.mean(),
                                      R_seed_sd_log10=np.std(np.log10(per_seed), ddof=1)))
    R = pd.DataFrame(R)
    R.to_csv(os.path.join(PROC, 'exp5_rqc.csv'), index=False)
    # Incremental value: across all (quantum, classical, cost-definition) cells, how much of the variance of
    # log R_QC is explained by the cost ratio vs. the accuracy ratio
    lr, lc, la = np.log(R.R_QC), np.log(R.cost_ratio), np.log(R.accuracy_ratio)
    inc = dict(var_logR=float(lr.var()), var_log_cost_ratio=float(lc.var()), var_log_acc_ratio=float(la.var()),
               corr_logR_logcost=float(np.corrcoef(lr, lc)[0, 1]), corr_logR_logacc=float(np.corrcoef(lr, la)[0, 1]),
               log10R_range=float(np.log10(R.R_QC).max() - np.log10(R.R_QC).min()))
    # ranking agreement: within each dataset & cost definition, rank quantum models by R_QC vs by accuracy
    ranks = []
    for (ds, qc, ccn, cm), g in R.groupby(['dataset', 'q_cost', 'c_cost', 'classical']):
        if len(g) >= 3:
            tau = stats.kendalltau(g.R_QC, g.A_Q).statistic
            tau_c = stats.kendalltau(g.R_QC, -g.C_Q).statistic
            ranks.append(dict(dataset=ds, q_cost=qc, c_cost=ccn, classical=cm, tau_R_vs_accuracy=tau, tau_R_vs_neg_cost=tau_c,
                              best_by_R=g.loc[g.R_QC.idxmax(), 'quantum'], best_by_accuracy=g.loc[g.A_Q.idxmax(), 'quantum']))
    K = pd.DataFrame(ranks)
    K.to_csv(os.path.join(PROC, 'exp5_rqc_ranking.csv'), index=False)
    inc.update(mean_tau_R_vs_accuracy=float(K.tau_R_vs_accuracy.mean()), mean_tau_R_vs_neg_cost=float(K.tau_R_vs_neg_cost.mean()),
               frac_best_differs=float((K.best_by_R != K.best_by_accuracy).mean()))
    json.dump(inc, open(os.path.join(PROC, 'exp5_rqc_incremental_value.json'), 'w'), indent=1)

    # ---- Psi_R along three scaling paths; E = 1 - test accuracy; C = training shots (counted)
    paths = {'shots_S': [('base' if S == 512 else f'S{S}', None) for S in (128, 256, 512, 1024)],
             'depth_L': [('L1', None), ('base', None), ('L3', None)]}
    P = []
    qq = q[q.seed.isin(SEEDS)]
    for ds in qq.dataset.unique():
        for m in qq.model.unique():
            seqs = {}
            for pname, pts in paths.items():
                seq = []
                for cond, _ in pts:
                    g = qq[(qq.dataset == ds) & (qq.model == m) & (qq.condition == cond) & qq.final]
                    if len(g):
                        seq.append((cond, g.sort_values('seed')))
                seqs[pname] = seq
            if m != 'qkm':
                # v2 (Issue 3): checkpoint records only; one record per seed per checkpoint
                g = qq[(qq.dataset == ds) & (qq.model == m) & (qq.condition == 'base') & (~qq.final)]
                assert not g.duplicated(subset=['seed', 'checkpoint']).any()
                seqs['iterations'] = [(f'it{k}', gg.sort_values('seed')) for k, gg in sorted(g.groupby('checkpoint'))]
            for pname, seq in seqs.items():
                for (l1, g1), (l2, g2) in zip(seq[:-1], seq[1:]):
                    assert (g1.seed.values == g2.seed.values).all(), 'paired alignment by seed'
                    E1, E2 = 1 - g1.test_acc.values, 1 - g2.test_acc.values
                    C1, C2 = g1.shots.values.astype(float), g2.shots.values.astype(float)
                    n = len(E1); se = lambda x: x.std(ddof=1) / np.sqrt(n)
                    mE1, mE2, mC1, mC2 = E1.mean(), E2.mean(), C1.mean(), C2.mean()
                    if mE1 <= 0 or mE2 <= 0 or mC1 == mC2:
                        psi, sig, ok, cond = np.nan, np.nan, False, dict(monotone_cost=bool(mC2 > mC1), dlnC_resolved=False, error_above_zero=False)
                    else:
                        psi = psi_hat(mE1, mE2, mC1, mC2)
                        sig = psi_sigma(mE1, se(E1), mE2, se(E2), mC1, se(C1), mC2, se(C2))
                        ok, cond = psi_reportable(mE1, se(E1), mE2, se(E2), mC1, se(C1), mC2, se(C2))
                    # v3: covariance-aware delta method (paired seeds): Var(dlnE) = v1 + v2 - 2 cov
                    if np.isfinite(psi):
                        cE = np.cov(E1, E2)[0, 1] / n; cC = np.cov(C1, C2)[0, 1] / n
                        vE = (se(E1) / mE1) ** 2 + (se(E2) / mE2) ** 2 - 2 * cE / (mE1 * mE2)
                        vC = (se(C1) / mC1) ** 2 + (se(C2) / mC2) ** 2 - 2 * cC / (mC1 * mC2)
                        sig_cov = float(np.sqrt(max(vE + psi ** 2 * vC, 0.0)) / abs(np.log(mC2) - np.log(mC1)))
                    else:
                        sig_cov = np.nan
                    lo, hi, bv = bootstrap_ci(lambda a, b, cc, d: psi_hat(a.mean(), b.mean(), cc.mean(), d.mean())
                                              if a.mean() > 0 and b.mean() > 0 and cc.mean() != d.mean() else np.nan,
                                              [E1, E2, C1, C2], n_boot=2000, seed=2)
                    P.append(dict(dataset=ds, model=m, path=pname, from_pt=l1, to_pt=l2, E1=mE1, E2=mE2, C1=mC1, C2=mC2,
                                  psi=psi, sigma_eq17=sig, sigma_cov=sig_cov, boot_lo=lo, boot_hi=hi,
                                  resolved_v3=bool(np.isfinite(psi) and ok and ((lo > 0) or (hi < 0)) and abs(psi) > 2 * sig_cov),
                                  boot_frac_positive=float(np.mean(bv > 0)) if len(bv) else np.nan,
                                  reportable=ok, **cond))
    P = pd.DataFrame(P)
    P.to_csv(os.path.join(PROC, 'exp5_psi.csv'), index=False)
    return R, inc, P


if __name__ == '__main__':
    q = pd.read_json(os.path.join(RAW, 'exp3_quantum_v3.jsonl'), lines=True)
    c = pd.read_json(os.path.join(RAW, 'exp3_classical.jsonl'), lines=True)
    q = q[q.n == 4] if False else q
    qc = add_costs(q)
    qc.drop(columns=['barrier_trace']).to_csv(os.path.join(PROC, 'exp4_quantum_with_costs_v3.csv'), index=False)
    A, T = exp4(qc, c)
    print(T.round(4).to_string() if len(T) else 'no tests')
    R, inc, P = exp5(qc, c)
    print(json.dumps(inc, indent=1))
    print(P[['dataset', 'model', 'path', 'from_pt', 'to_pt', 'psi', 'sigma_eq17', 'boot_lo', 'boot_hi', 'reportable']].round(3).to_string())
