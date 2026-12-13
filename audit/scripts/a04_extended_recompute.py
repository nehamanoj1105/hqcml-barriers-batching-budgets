"""Phase-2 audit extension: independent recomputation of in-text numbers that a02/a03 did not cover.
Reads raw files wherever the number is derivable from them; otherwise the processed file named in the
traceability record, recomputing the statistic (not copying it). Each item is wrapped so that a failure is
recorded, not hidden. Output: a04_macro_crosscheck.csv."""
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]   # repository root (portable)
import os as _os
AUDIT_OUT = Path(_os.environ.get('HQCML_AUDIT_OUT', REPO / 'audit' / 'outputs'))  # override to avoid overwriting supplied outputs
AUDIT_OUT.mkdir(parents=True, exist_ok=True)

import re, json, itertools, numpy as np, pandas as pd
from scipy import stats
P = str(REPO); RAW, PROC = P + '/results/raw', P + '/results/processed'
MAN = str(REPO / 'manuscript'); OUT = str(AUDIT_OUT)
M = dict(re.findall(r'\\newcommand\{\\(N[A-Za-z]+)\}\{([^}]*)\}', open(MAN + '/results_macros.tex').read()))
rows = []


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p); out = np.empty(m); run = 0
    for i, k in enumerate(o):
        run = max(run, (m - i) * p[k]); out[k] = min(1, run)
    return out


def chk(name, fn, ev, tol=None):
    rep = M.get('N' + name)
    try:
        val = fn()
        if isinstance(val, str):
            ok = val.strip() == str(rep).strip()
        else:
            r = float(str(rep).replace(',', '').replace('+', ''))
            dec = len(str(rep).split('.')[1]) if '.' in str(rep) else 0
            ok = abs(r - float(val)) <= (tol if tol is not None else 0.5 * 10 ** (-dec) + 1e-9)
            val = round(float(val), 6)
    except Exception as e:
        val, ok = f'ERROR: {e}', False
    rows.append(dict(macro='\\N' + name, reported=rep, recomputed=val, match=ok, evidence=ev))


c1 = pd.read_csv(RAW + '/exp1_counts.csv'); t1 = pd.read_csv(RAW + '/exp1_times.csv'); ab = pd.read_csv(RAW + '/exp1_ablation.csv')
t1['e'] = (t1.T_eq11_aposteriori - t1.T_des) / t1.T_des * 100
chk('EonePtsPs', lambda: (c1.workflow == 'ps').sum(), 'raw exp1_counts')
chk('EonePtsSpsa', lambda: (c1.workflow == 'spsa').sum(), 'raw exp1_counts')
chk('EoneCobPts', lambda: (c1.workflow == 'cobyla').sum(), 'raw exp1_counts')
chk('EoneDESruns', lambda: f'{len(t1):,}', 'raw exp1_times')
for tag, ts in [('Fifty', 0.05), ('Hundred', 0.1), ('FiveHundred', 0.5)]:
    chk(f'EoneMAPE{tag}', lambda ts=ts: t1[np.isclose(t1.t_sub, ts)].e.abs().mean(), 'raw exp1_times (a-posteriori)')
chk('EoneUnderAll', lambda: 'all' if (t1.groupby(['workflow', 't_sub']).e.mean() < 0).all() else 'not all', 'raw exp1_times')
ab['e'] = (ab.T_eq11 - ab.T_des) / ab.T_des * 100
nl = ab[ab.variant == 'no_load'].groupby('t_sub').e  # definition: per latency level, all workflows pooled
chk('EoneNoLoadMin', lambda: nl.apply(lambda s: s.abs().mean()).min(), 'raw exp1_ablation')
chk('EoneNoLoadMax', lambda: nl.apply(lambda s: s.abs().mean()).max(), 'raw exp1_ablation')
chk('EoneNoLoadBias', lambda: nl.mean().abs().max(), 'raw exp1_ablation')
# E2
d = pd.read_csv(RAW + '/exp2_des.csv'); nk = d[~d.key_comparison]
def mt(**kw):
    g = nk
    for k, v in kw.items():
        g = g[np.isclose(g[k], v)] if isinstance(v, float) else g[g[k] == v]
    return g.groupby('workflow').T_des.mean()
ind1 = mt(strategy='individual', latency=1.0, queue=0.0, workers=1)
chk('EtwoBatchPSsixtyfour', lambda: (ind1 / mt(strategy='batched', b=64, latency=1.0, queue=0.0, workers=1))['ps'], 'raw exp2_des')
chk('EtwoBatchQKMsixtyfour', lambda: (ind1 / mt(strategy='batched', b=64, latency=1.0, queue=0.0, workers=1))['kernel'], 'raw exp2_des')
chk('EtwoBatchSPSAcap', lambda: (ind1 / mt(strategy='batched', b=32, latency=1.0, queue=0.0, workers=1))['spsa'], 'raw exp2_des')
def ws():
    out = []
    for lat in sorted(nk.latency.unique()):
        w1 = mt(strategy='parallel', b=16, latency=float(lat), queue=0.0, workers=1); w8 = mt(strategy='parallel', b=16, latency=float(lat), queue=0.0, workers=8)
        if 'spsa' in w1 and 'spsa' in w8: out.append(w1['spsa'] / w8['spsa'])
    return max(out)
chk('EtwoWSPSAmax', ws, 'raw exp2_des')
def sess(f):
    b = mt(strategy='batched', b=16, latency=0.1, queue=1.0, workers=1); s = mt(strategy='session', b=16, latency=0.1, queue=1.0, workers=1)
    return f(b / s)
chk('EtwoSessMin', lambda: sess(min), 'raw exp2_des'); chk('EtwoSessMax', lambda: sess(max), 'raw exp2_des')
def ovh(strategy, lat, f, b=None):
    g = nk[(nk.strategy == strategy) & np.isclose(nk.latency, lat) & (nk.queue == 0) & (nk.workers == 1)]
    if b: g = g[g.b == b]
    sh = (g.latency_total + g.queue_total) / g.T_des * 100
    return f(sh.groupby(g.workflow).mean())
chk('EtwoOvhBTenMin', lambda: ovh('batched', 0.01, min, 16), 'raw exp2_des (latency+queue share)', tol=1.0)
chk('EtwoOvhBOneMax', lambda: ovh('batched', 1.0, max, 16), 'raw exp2_des', tol=1.0)
k2 = pd.concat([d[d.key_comparison], pd.read_csv(RAW + '/exp2_des_parallel_session_v2.csv')])
km = k2.groupby(['workflow', 'strategy']).T_des.mean()
chk('KeySPSASes', lambda: km[('spsa', 'session')], 'raw key comparison'); chk('KeySPSAPar', lambda: km[('spsa', 'parallel')], 'raw')
chk('KeyQKMPar', lambda: km[('kernel', 'parallel')], 'raw'); chk('KeyQKMParSes', lambda: km[('kernel', 'parallel_session')], 'raw')
# E3
q = pd.read_json(RAW + '/exp3_quantum_v3.jsonl', lines=True); qf = q[q.final]
cl = pd.read_json(RAW + '/exp3_classical.jsonl', lines=True)
sel = cl[(cl.features == 'pca') & (cl.n == 4)]; sel = sel.loc[sel.groupby(['dataset', 'model', 'seed']).val_acc.idxmax()]
fsel = cl[(cl.features == 'full') & (cl.n == 4)]; fsel = fsel.loc[fsel.groupby(['dataset', 'model', 'seed']).val_acc.idxmax()]
chk('AccLRFW', lambda: fsel[(fsel.dataset == 'wbcd') & (fsel.model == 'logreg')].test_acc.mean(), 'raw classical')
chk('AccSVMFWi', lambda: fsel[(fsel.dataset == 'wine') & (fsel.model == 'svm_rbf')].test_acc.mean(), 'raw classical')
chk('AccSVMFD', lambda: fsel[(fsel.dataset == 'digits') & (fsel.model == 'svm_rbf')].test_acc.mean(), 'raw classical')
prim = []
for ds in ['wbcd', 'wine', 'digits']:
    for mo in ['qkm', 'vqc_cobyla', 'vqc_ps', 'vqc_spsa']:
        a = qf[(qf.dataset == ds) & (qf.model == mo) & (qf.condition == 'base')].set_index('seed').test_acc.sort_index()
        b = sel[(sel.dataset == ds) & (sel.model == 'svm_rbf')].set_index('seed').test_acc.loc[a.index]
        dd = (a - b).values; nz = dd[dd != 0]; rk = stats.rankdata(abs(nz))
        prim.append(dict(ds=ds, mo=mo, p=stats.wilcoxon(a.values, b.values).pvalue, diff=dd.mean(), dz=dd.mean() / dd.std(ddof=1),
                         rrb=(rk[nz > 0].sum() - rk[nz < 0].sum()) / rk.sum()))
pr = pd.DataFrame(prim); pr['holm12'] = holm(pr.p)
for ds, k in [('wbcd', 'W'), ('wine', 'Wi'), ('digits', 'D')]:
    r = pr[(pr.ds == ds) & (pr.mo == 'qkm')].iloc[0]
    chk(f'QKMdiff{k}', lambda r=r: r['diff'], 'raw, independent'); chk(f'QKMp{k}', lambda r=r: r.holm12, 'raw, Holm over 12 (primary)')
    chk(f'QKMpRaw{k}', lambda r=r: r.p, 'raw, uncorrected')
chk('QKMdzD', lambda: pr[(pr.ds == 'digits') & (pr.mo == 'qkm')].dz.iloc[0], 'raw')
chk('VQCvsSVMpmax', lambda: pr[pr.mo != 'qkm'].holm12.max(), 'raw, primary family')
chk('VQCvsSVMrmin', lambda: pr[pr.mo != 'qkm'].rrb.abs().min(), 'raw')
chk('PrimSig', lambda: int((pr.holm12 < 0.05).sum()), 'raw, primary family')
vq = qf[qf.model != 'qkm']
chk('LoneMin', lambda: vq[vq.condition == 'L1'].groupby(['dataset', 'model']).test_acc.mean().min(), 'raw')
chk('QeightMin', lambda: vq[(vq.condition == 'q8_ro') & vq.model.isin(['vqc_spsa', 'vqc_cobyla'])].groupby(['dataset', 'model']).test_acc.mean().min(), 'raw')
chk('QeightPSMin', lambda: vq[(vq.condition == 'q8_ro') & (vq.model == 'vqc_ps')].groupby('dataset').test_acc.mean().min(), 'raw')
def noise(excl):
    g = qf[qf.seed.isin(range(10))]
    if excl: g = g[g.model != 'vqc_cobyla']
    base = g[g.condition == 'base'].groupby(['dataset', 'model']).test_acc.mean()
    nz = g[g.condition.str.startswith(('p2_', 'r_'))].groupby(['dataset', 'model', 'condition']).test_acc.mean()
    return max(abs(v - base[(ds, mo)]) for (ds, mo, c), v in nz.items())
chk('NoiseMaxDiff', lambda: noise(False), 'raw, seeds 0-9'); chk('NoiseMaxDiffNoCob', lambda: noise(True), 'raw, seeds 0-9')
# symmetric tuning gain and evaluation noise
st = pd.read_json(RAW + '/exp3_symtune_v3.jsonl', lines=True); ss = st.loc[st.groupby(['dataset', 'model', 'seed']).val_acc.idxmax()]
gains = []
for (ds, mo), g in ss.groupby(['dataset', 'model']):
    a = g.set_index('seed').test_acc.sort_index(); b = qf[(qf.dataset == ds) & (qf.model == mo) & (qf.condition == 'base')].set_index('seed').test_acc.loc[a.index]
    gains.append((a - b).mean())
chk('SymGainMax', lambda: max(gains), 'raw'); chk('SymGainMin', lambda: round(min(gains), 3) + 0.0, 'raw')
pc = st[st.candidate == 1].merge(qf[qf.condition == 'base'], on=['dataset', 'model', 'seed'], suffixes=('', '_v2'))
chk('EvalNoise', lambda: (pc.test_acc - pc.test_acc_v2).abs().mean(), 'raw (pilot candidate vs v2 run)')
k3 = pd.read_json(RAW + '/exp3_qkm_timing_v3.jsonl', lines=True)
chk('AccPerPredQKMW', lambda: k3[(k3.dataset == 'wbcd') & (k3.condition == 'base')].N_train.mean(), 'raw qkm timing')
# E4
w4 = pd.read_csv(PROC + '/exp4_quantum_with_costs_v3.csv')
chk('MBpsMin', lambda: f"{int(w4[(w4.model == 'vqc_ps') & ~w4.final].groupby(['condition', 'checkpoint']).shots.mean().min()):,}", 'processed cost table')
# E5 R_QC and Psi
rq = pd.read_csv(PROC + '/exp5_rqc.csv')
chk('RQCbelow', lambda: 'all' if (rq.R_QC < 1).all() else 'not all', 'processed exp5_rqc')
chk('RQCrange', lambda: np.log10(rq.R_QC).max() - np.log10(rq.R_QC).min(), 'processed exp5_rqc')
chk('RQCvarCost', lambda: np.var(np.log(rq.cost_ratio), ddof=1), 'processed exp5_rqc', tol=0.06)
rk_rows = []
for key, g in rq.groupby(['dataset', 'q_cost', 'c_cost', 'classical']):
    rk_rows.append((stats.kendalltau(g.R_QC, g.A_Q).statistic if 'A_Q' in g else np.nan,
                    stats.kendalltau(g.R_QC, -g.C_Q).statistic if 'C_Q' in g else np.nan,
                    g.loc[g.R_QC.idxmax(), 'quantum'] != g.loc[g.A_Q.idxmax(), 'quantum'] if 'A_Q' in g else np.nan))
rk = pd.DataFrame(rk_rows, columns=['ta', 'tc', 'diff'])
chk('RQCrankings', lambda: len(rk), 'processed exp5_rqc'); chk('RQCtauAcc', lambda: rk.ta.mean(), 'processed exp5_rqc')
chk('RQCtauCost', lambda: rk.tc.mean(), 'processed exp5_rqc'); chk('RQCbestDiff', lambda: 100 * rk['diff'].mean(), 'processed exp5_rqc')
ps = pd.read_csv(PROC + '/exp5_psi.csv')
ci0 = (ps.boot_lo > 0) | (ps.boot_hi < 0)
chk('PsiRep', lambda: int(ps.reportable.sum()), 'processed exp5_psi'); chk('PsiRepCI', lambda: int((ps.reportable & ci0).sum()), 'processed')
chk('PsiRepSig', lambda: int((ps.reportable & (ps.sigma_eq17 > ps.psi.abs())).sum()), 'processed')
chk('PsiResolved', lambda: int((ps.reportable & (ps.psi.abs() > 2 * ps.sigma_eq17)).sum()), 'processed')
chk('PsiResCov', lambda: int((ps.reportable & (ps.psi.abs() > 2 * ps.sigma_cov)).sum()), 'processed')
chk('PsiPaths', lambda: ps[ps.psi.notna()].groupby(['dataset', 'model', 'path']).ngroups, 'processed (paths with >=1 defined estimate; SPSA depth paths are all undefined)')
chk('PsiSignFlip', lambda: int(ps[ps.reportable].groupby(['dataset', 'model', 'path']).psi.apply(lambda s: (s > 0).any() and (s < 0).any()).sum()), 'processed')
chk('PsiCovRatio', lambda: (ps.sigma_cov / ps.sigma_eq17).median(), 'processed')
for n_, pth in [('Depth', 'depth_L'), ('Iter', 'iterations'), ('Shots', 'shots_S')]:
    chk(f'PsiRes{n_}', lambda pth=pth: int(ps[ps.path == pth].resolved_v3.sum()), 'processed')
    chk(f'PsiDef{n_}', lambda pth=pth: int(ps[(ps.path == pth) & ps.psi.notna()].shape[0]), 'processed')
chk('PsiResNeg', lambda: int((ps.resolved_v3 & (ps.psi < 0)).sum()), 'processed')
# sensitivity
s = pd.read_csv(RAW + '/exp2_sensitivity_v3.csv'); a = s[s.part == 'a']; b = s[s.part == 'b']
def sens_tests():
    pv = []; faster = 0; ns = 0
    for key, g in a.groupby(['workflow', 't_load', 'latency', 'queue']):
        T = {k: gg.set_index('seed').T_des.sort_index() for k, gg in g.groupby('strategy')}
        for x, y in [('batched', 'individual'), ('session', 'batched'), ('parallel_session', 'session'), ('parallel_session', 'parallel')]:
            if x == 'session' and key[3] == 0:
                continue   # family definition: the session contrast is only tested where queueing exists
            if x in T and y in T:
                diff = T[x].values - T[y].values
                pv.append((stats.wilcoxon(T[x].values, T[y].values).pvalue if np.any(diff != 0) else 1.0, diff.mean() < 0))
    return pv
pv = sens_tests(); hp = holm([p for p, _ in pv])
chk('SensTests', lambda: len(pv), 'raw sensitivity (4 key contrasts per cell; session contrast only with queueing)')
chk('SensFaster', lambda: int(sum((h < 0.05) and f for h, (_, f) in zip(hp, pv))), 'raw sensitivity')
def spsaw():
    g = b[b.workflow == 'spsa'].groupby(['t_load', 'latency', 'workers']).T_des.mean().unstack()
    return (g[1] / g[8]).max()
chk('SensSPSAWmax', spsaw, 'raw sensitivity part b')
df = pd.DataFrame(rows); df.to_csv(OUT + '/a04_macro_crosscheck.csv', index=False)
print(df.to_string()); print('checked', len(df), 'mismatches', int((~df.match.astype(bool)).sum()))
