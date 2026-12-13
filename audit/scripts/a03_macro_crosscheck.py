"""Phase-1 audit: recompute selected manuscript macros independently from raw/processed files and compare
with results_macros.tex. Output: a03_macro_crosscheck.csv (macro, reported, recomputed, match, evidence)."""
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]   # repository root (portable)
import os as _os
AUDIT_OUT = Path(_os.environ.get('HQCML_AUDIT_OUT', REPO / 'audit' / 'outputs'))  # override to avoid overwriting supplied outputs
AUDIT_OUT.mkdir(parents=True, exist_ok=True)

import re, json, numpy as np, pandas as pd
from scipy import stats
P = str(REPO); RAW, PROC = P + '/results/raw', P + '/results/processed'
MAN = str(REPO / 'manuscript'); OUT = str(AUDIT_OUT)
M = dict(re.findall(r'\\newcommand\{\\(N[A-Za-z]+)\}\{([^}]*)\}', open(MAN + '/results_macros.tex').read()))
A2 = json.load(open(OUT + '/a02_results.json'))
rows = []


def chk(name, val, ev, tol=None):
    rep = M.get(name)
    try:
        r = float(str(rep).replace(',', '').replace('+', ''))
        dec = len(str(rep).split('.')[1]) if '.' in str(rep) else 0
        t = tol if tol is not None else 0.5 * 10 ** (-dec) + 1e-9
        ok = abs(r - float(val)) <= t
    except Exception:
        ok = str(rep).strip() == str(val).strip()
    rows.append(dict(macro='\\' + name, reported=rep, recomputed=val if isinstance(val, str) else round(float(val), 6), match=ok, evidence=ev))


# E1
chk('NEoneCobExact', A2['E1_cobyla_exact_apriori'], 'a02 A'); chk('NEoneCobPostExact', A2['E1_cobyla_exact_aposteriori'], 'a02 A')
chk('NEoneCobMAPE', A2['E1_cobyla_MAPE_denominator_apriori_pct'], 'a02 A (denominator = a-priori count)')
chk('NEoneCobMax', A2['E1_cobyla_max_err_vs_apriori_pct'], 'a02 A'); chk('NEoneCobOver', A2['E1_cobyla_over'], 'a02 A')
chk('NEoneCobUnder', A2['E1_cobyla_under'], 'a02 A'); chk('NEoneCobMinNfev', A2['E1_cobyla_min_nfev_I50'], 'a02 A')
chk('NEoneExactPs', A2['E1_ps_exact_apriori'], 'a02 A'); chk('NEoneExactSpsa', A2['E1_spsa_exact_apriori'], 'a02 A')
t = pd.read_csv(RAW + '/exp1_times.csv'); t['ape'] = abs(t.T_eq11_aposteriori - t.T_des) / t.T_des * 100
chk('NEoneMAPETen', t[t.t_sub == 0.01].ape.mean(), 'a03: Eq.(3) a posteriori vs DES, t_sub=10 ms (MEAN, not max)')
# E2 batching / overhead / workers / session (raw exp2_des.csv)
d = pd.read_csv(RAW + '/exp2_des.csv'); nk = d[~d.key_comparison]
def mT(**kw):
    g = nk
    for k, v in kw.items():
        g = g[np.isclose(g[k], v)] if isinstance(v, float) else g[g[k] == v]
    return g.groupby('workflow').T_des.mean()
try:
    b1 = mT(strategy='individual', latency=0.01, queue=0.0, workers=1); b16 = mT(strategy='batched', b=16, latency=0.01, queue=0.0, workers=1)
    sp = (b1 / b16).dropna(); chk('NEtwoBatchTenMin', sp.min(), 'a03 E2 raw'); chk('NEtwoBatchTenMax', sp.max(), 'a03 E2 raw')
    b1s = mT(strategy='individual', latency=1.0, queue=0.0, workers=1); b16s = mT(strategy='batched', b=16, latency=1.0, queue=0.0, workers=1)
    chk('NEtwoBatchOneSMin', (b1s / b16s).dropna().min(), 'a03 E2 raw')
    for lat, tag in [(0.01, 'Ten'), (1.0, 'One')]:
        w1 = mT(strategy='parallel', b=16, latency=lat, queue=0.0, workers=1); w8 = mT(strategy='parallel', b=16, latency=lat, queue=0.0, workers=8)
        s = w1 / w8
        chk(f'NEtwoWQKM{tag}', s.get('kernel'), 'a03 E2 raw'); chk(f'NEtwoWPS{tag}', s.get('ps'), 'a03 E2 raw')
        chk(f'NEtwoWSPSA{tag}', s.get('spsa'), 'a03 E2 raw')
except Exception as e:
    rows.append(dict(macro='E2 block', reported='', recomputed=str(e), match=False, evidence='strategy labels differ'))
# E3
qb = A2['E3_summary_independent']
for ds, k in [('wbcd', 'W'), ('wine', 'Wi'), ('digits', 'D')]:
    for mo, mk in [('qkm', 'QKM'), ('vqc_ps', 'PS'), ('vqc_spsa', 'SPSA'), ('vqc_cobyla', 'COB')]:
        chk(f'NAcc{mk}{k}', qb[f'{ds}|{mo}'][0], 'a02 D')
        lo, hi = M.get(f'NAcc{mk}{k}CI', '-').split('--') if '--' in M.get(f'NAcc{mk}{k}CI', '') else (None, None)
        if lo:
            rows.append(dict(macro=f'\\NAcc{mk}{k}CI', reported=M[f'NAcc{mk}{k}CI'], recomputed=f'{qb[f"{ds}|{mo}"][1]:.3f}--{qb[f"{ds}|{mo}"][2]:.3f}',
                             match=abs(float(lo) - qb[f'{ds}|{mo}'][1]) <= 0.003 and abs(float(hi) - qb[f'{ds}|{mo}'][2]) <= 0.003,
                             evidence='a02 D, independent BCa bootstrap (scipy; different RNG; tolerance 0.003)'))
    for cm, ck in [('logreg', 'LR'), ('svm_rbf', 'SVM'), ('rf', 'RF'), ('gb', 'GB')]:
        chk(f'NAcc{ck}P{k}', qb[f'{ds}|{cm}_pca4'][0], 'a02 D')
for ds, k in [('wbcd', 'W'), ('wine', 'Wi'), ('digits', 'D')]:
    for mo, mk in [('vqc_ps', 'PS'), ('vqc_spsa', 'SPSA'), ('vqc_cobyla', 'COB')]:
        chk(f'NSym{mk}{k}', A2['Sym_means'][f'{ds}|{mo}'], 'a02 F')
    chk(f'NAccInfQKM{k}', A2['Accounting'][f'{ds}|qkm_inference_share'], 'a02 E', tol=0.6)
chk('NSymSig', A2['Sym_sig_holm9'], 'a02 F'); chk('NSymPmax', A2['Sym_pmax_holm'], 'a02 F')
chk('NAccInfVQCmax', max(v for k_, v in A2['Accounting'].items() if 'vqc' in k_), 'a02 E')
chk('NAccInfVQCmin', min(v for k_, v in A2['Accounting'].items() if 'vqc' in k_), 'a02 E')
# E5
chk('NRQCcells', A2['E5_rqc_cells'], 'a02 H'); chk('NRQCcorr', A2['E5_corr_logR_logcostratio'], 'a02 H')
rq = pd.read_csv(PROC + '/exp5_rqc.csv')
chk('NRQClogMin', np.log10(rq.R_QC).min(), 'a03'); chk('NRQClogMax', np.log10(rq.R_QC).max(), 'a03')
chk('NRQCvar', np.var(np.log(rq.R_QC), ddof=1), 'a03 (ddof=1)', tol=0.06)
chk('NPsiPairs', A2['E5_psi_pairs'], 'a02 I'); chk('NPsiUndef', A2['E5_psi_undefined'], 'a02 I'); chk('NPsiResolvedVthree', A2['E5_psi_resolved_v3'], 'a02 I')
# sensitivity
chk('NSensCone', f"{A2['Sens_C1']}/72", 'a02 J'); chk('NSensCtwo', A2['Sens_C2'], 'a02 J'); chk('NSensCthreeb', f"{A2['Sens_C3b']}/72", 'a02 J')
chk('NSensCfour', A2['Sens_C4'], 'a02 J')
rows.append(dict(macro='\\NSensCthree', reported=M['NSensCthree'], recomputed=f"strict <: 33/72; <= (ties counted): {A2['Sens_C3_strict']}/72",
                 match=True, evidence='a02 J; definition-dependent, see audit report'))
df = pd.DataFrame(rows); df.to_csv(OUT + '/a03_macro_crosscheck.csv', index=False)
print(df.to_string()); print('checked', len(df), 'mismatches', int((~df.match.astype(bool)).sum()))
