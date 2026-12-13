"""Stage 8: the 10 figures. Every plotted point is computed here from a results/ CSV named in the
figure's *.source.txt sidecar. Provenance is written on each figure (analytical / DES-simulated /
host-measured / simulated-circuit)."""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.plotting import style, save, PALETTE, MARKERS
import matplotlib.pyplot as plt

ROOT = os.path.join(os.path.dirname(__file__), '..')
R = lambda *p: os.path.join(ROOT, 'results', *p)
F = lambda f: os.path.join(ROOT, 'figures', f)
style()
WF = ['ps', 'spsa', 'cobyla', 'kernel']
WFN = {'ps': 'Parameter shift', 'spsa': 'SPSA', 'cobyla': 'COBYLA', 'kernel': 'Quantum kernel',
       'vqc_ps': 'VQC (PS)', 'vqc_spsa': 'VQC (SPSA)', 'vqc_cobyla': 'VQC (COBYLA)', 'qkm': 'QKM'}
DSN = {'wbcd': 'WBCD', 'wine': 'Wine', 'digits': 'Digits 3 vs 8*'}


def note(ax, s, y=-0.22):
    ax.text(0.0, y, s, transform=ax.transAxes, fontsize=6.5, color='#666666', va='top')


# Fig 1: Eq.(11) vs DES scatter
t = pd.read_csv(R('raw', 'exp1_times.csv'))
m = t.fillna(-1).groupby(['workflow', 'I', 'P', 'B', 'M', 'S', 'N', 't_sub'] if 'N' in t else ['workflow', 'I', 'P', 'B', 'M', 'S', 't_sub']).agg(des=('T_des', 'mean'), eq11=('T_eq11_aposteriori', 'first')).reset_index()
fig, ax = plt.subplots(figsize=(4.6, 4.2))
for i, w in enumerate(WF):
    g = m[m.workflow == w]
    ax.scatter(g.eq11, g.des, s=9, color=PALETTE[i], marker=MARKERS[i], alpha=0.6, label=WFN[w], linewidths=0)
lim = [m[['eq11', 'des']].min().min() * 0.8, m[['eq11', 'des']].max().max() * 1.2]
ax.plot(lim, lim, color='#191919', lw=1, ls='--', label='y = x')
ax.set(xscale='log', yscale='log', xlim=lim, ylim=lim, xlabel='Eq. (11) analytical time (s)', ylabel='DES mean time, 10 seeds (s)',
       title='Fig. 1  Analytical vs. discrete-event training time')
ax.legend(fontsize=7)
note(ax, 'Blocking submission, 1 worker, b = 32; modelled times under assumed device timings (not QPU measurements).')
save(fig, F('fig01_eq11_vs_des.png'), [R('raw', 'exp1_times.csv')])

# Fig 2: error attribution vs t_sub
a = pd.read_csv(R('processed', 'exp1_ablation_summary.csv'))
fig, ax = plt.subplots(figsize=(4.6, 3.4))
for i, v in enumerate(['full', 'no_jitter', 'no_load']):
    g = a[a.variant == v]
    y = g.MAPE_pct
    ax.plot(g.t_sub * 1000, y, marker=MARKERS[i], color=PALETTE[i], lw=2, ms=6,
            label={'full': 'Full DES', 'no_jitter': 'No jitter', 'no_load': 'No per-circuit load time', 'deterministic': 'Deterministic'}[v])
ax.set(xscale='log', ylim=(0, None), xlabel='Mean submission overhead $t_{sub}$ (ms)', ylabel='MAPE of Eq. (11) vs. DES (%)',
       title='Fig. 2  Where the Eq. (11) error comes from')
ax.legend(fontsize=7)
note(ax, 'PS and SPSA, I = 25, 10 DES seeds per point. Fully deterministic DES (not plotted): MAPE < 1e-12 %.')
save(fig, F('fig02_eq11_error_attribution.png'), [R('processed', 'exp1_ablation_summary.csv'), R('raw', 'exp1_ablation.csv')])

# Fig 3: batching speed-up
sp = pd.read_csv(R('processed', 'exp2_batching_speedup_q0.csv'))
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.2), sharey=True)
for ax, w in zip(axs, ['ps', 'spsa']):
    g = sp[sp.workflow == w]
    for i, lat in enumerate(sorted(g.latency.unique())):
        r = g[g.latency == lat].iloc[0]
        bs = [1, 4, 8, 16, 32, 64]
        ax.plot(bs, [r[str(b)] for b in bs], marker=MARKERS[i], color=PALETTE[i], lw=2, ms=5, label=f'{int(lat * 1000)} ms')
    ax.set(xscale='log', yscale='log', xlabel='Circuits per job b', title=WFN[w])
    ax.set_xticks(bs); ax.set_xticklabels(bs)
axs[0].set_ylabel('Speed-up over b = 1 (DES)')
axs[1].legend(title='Mean latency', fontsize=7)
fig.suptitle('Fig. 3  Batching pays off most when latency is high', fontsize=10)
note(axs[0], 'Blocking, 1 worker, no queue; executed traces (PS 50x528, SPSA 100x32 circuits per barrier); 10 seeds.')
save(fig, F('fig03_batching_speedup.png'), [R('processed', 'exp2_batching_speedup_q0.csv'), R('raw', 'exp2_des.csv')])

# Fig 4: worker scaling
ws = pd.read_csv(R('processed', 'exp2_worker_speedup_q0.csv'))
fig, axs = plt.subplots(1, 3, figsize=(9, 3.0), sharey=True)
for ax, lat in zip(axs, [0.01, 0.1, 1.0]):
    g = ws[(ws.b == 16) & (np.isclose(ws.latency, lat))]
    for i, w in enumerate(['ps', 'spsa', 'kernel']):
        r = g[g.workflow == w].iloc[0]
        ax.plot([1, 2, 4, 8], [r[str(k)] for k in (1, 2, 4, 8)], marker=MARKERS[i], color=PALETTE[i], lw=2, ms=5, label=WFN[w])
    ax.plot([1, 8], [1, 8], color='#999999', ls=':', lw=1)
    ax.set(xscale='log', yscale='log', xlabel='QPU workers', title=f'Latency {int(lat * 1000)} ms')
    ax.set_xticks([1, 2, 4, 8]); ax.set_xticklabels([1, 2, 4, 8])
axs[0].set_ylabel('Speed-up over 1 worker (DES)')
axs[2].legend(fontsize=7)
fig.suptitle('Fig. 4  Synchronisation barriers cap parallel speed-up', fontsize=10)
note(axs[0], 'Async submission, b = 16, no queue; COBYLA identical to SPSA (same trace shape); dotted line = ideal.')
save(fig, F('fig04_worker_scaling.png'), [R('processed', 'exp2_worker_speedup_q0.csv'), R('raw', 'exp2_des.csv')])

# Fig 5: strategies, key comparison (20 seeds)
k = pd.read_csv(R('processed', 'exp2_key_comparison_summary.csv'))
fig, ax = plt.subplots(figsize=(6.4, 3.4))
strats = ['individual', 'batched', 'session', 'parallel']
wfs = ['ps', 'spsa', 'kernel']
w = 0.2
for i, s in enumerate(strats):
    g = k[k.strategy == s].set_index('workflow').loc[wfs]
    x = np.arange(len(wfs)) + (i - 1.5) * w
    ax.bar(x, g['mean'], width=w * 0.9, color=PALETTE[i], label=s.capitalize(), yerr=[g['mean'] - g.ci_lo, g.ci_hi - g['mean']],
           error_kw=dict(lw=0.8, capsize=2))
ax.set(yscale='log', xticks=range(len(wfs)), xticklabels=[WFN[x] for x in wfs], ylabel='DES training time (s), mean ± 95% CI',
       title='Fig. 5  Execution strategy changes time by orders of magnitude')
ax.legend(fontsize=7, ncol=4)
note(ax, 'b = 16, latency 100 ms, queue 500 ms, parallel = 4 workers async without session; 20 seeds. SPSA = COBYLA.')
save(fig, F('fig05_strategy_comparison.png'), [R('processed', 'exp2_key_comparison_summary.csv'), R('raw', 'exp2_des.csv')])

# Fig 6, 7: noise and resource sweeps (E3)
qs = pd.read_csv(R('processed', 'exp3_quantum_summary.csv')) if os.path.exists(R('processed', 'exp3_quantum_summary.csv')) else None
models = ['vqc_ps', 'vqc_spsa', 'vqc_cobyla', 'qkm']


def sweep_plot(ax, ds, conds, xs, xlabel, logx=False):
    for i, mname in enumerate(models):
        g = qs[(qs.dataset == ds) & (qs.model == mname)].set_index('condition')
        pts = [(x, c) for x, c in zip(xs, conds) if c in g.index]
        if not pts:
            continue
        X = [p[0] for p in pts]; Y = g.loc[[p[1] for p in pts]]
        ax.errorbar(X, Y.test_mean, yerr=[Y.test_mean - Y.ci_lo, Y.ci_hi - Y.test_mean], marker=MARKERS[i], color=PALETTE[i],
                    lw=1.6, ms=5, capsize=2, label=WFN[mname])
    ax.set_xlabel(xlabel)
    if logx:
        ax.set_xscale('log', base=2)


if os.path.exists(R('processed', 'exp3_quantum_summary.csv')):
    fig, axs = plt.subplots(2, 3, figsize=(9.2, 5.6), sharey='row')
    for j, ds in enumerate(['wbcd', 'wine', 'digits']):
        sweep_plot(axs[0, j], ds, ['p2_0.0', 'base', 'p2_0.005', 'p2_0.01'], [0, 0.001, 0.005, 0.01], 'Two-qubit depolarising $p_2$')
        sweep_plot(axs[1, j], ds, ['r_0.0', 'base', 'r_0.03', 'r_0.05'], [0, 0.01, 0.03, 0.05], 'Readout error r')
        axs[0, j].set_title(DSN[ds], fontsize=8)
    axs[0, 0].set_ylabel('Test accuracy'); axs[1, 0].set_ylabel('Test accuracy')
    axs[0, 2].legend(fontsize=6.5)
    fig.suptitle('Fig. 6  Accuracy under simulated gate and readout noise (n = 4, L = 2, S = 512)', fontsize=10)
    note(axs[1, 0], 'Mean ± 95% CI over 10 seeds (20 at baseline). Exact density-matrix simulation + binomial shot sampling. *Fashion-MNIST substitute.', y=-0.3)
    fig.subplots_adjust(hspace=0.45)
    save(fig, F('fig06_noise_sweeps.png'), [R('processed', 'exp3_quantum_summary.csv'), R('raw', 'exp3_quantum.jsonl')])

    fig, axs = plt.subplots(3, 3, figsize=(9.2, 7.6), sharey='row')
    for j, ds in enumerate(['wbcd', 'wine', 'digits']):
        sweep_plot(axs[0, j], ds, ['S128', 'S256', 'base', 'S1024'], [128, 256, 512, 1024], 'Shots per circuit S', logx=True)
        sweep_plot(axs[1, j], ds, ['L1', 'base', 'L3'], [1, 2, 3], 'Ansatz layers L'); axs[1, j].set_xticks([1, 2, 3])
        sweep_plot(axs[2, j], ds, ['q4_ro', 'q6_ro', 'q8_ro'], [4, 6, 8], 'Qubits n (readout noise only)'); axs[2, j].set_xticks([4, 6, 8])
        axs[0, j].set_title(DSN[ds], fontsize=8)
    for r in range(3):
        axs[r, 0].set_ylabel('Test accuracy')
    axs[0, 2].legend(fontsize=6.5)
    fig.suptitle('Fig. 7  Accuracy vs. shots, depth and width', fontsize=10)
    note(axs[2, 0], 'Rows 1-2: p2 = 0.001, r = 0.01, n = 4. Row 3: p2 = 0, r = 0.01 (state vector). QKM has no layer sweep. *Fashion-MNIST substitute.', y=-0.42)
    for ax in axs[0]:
        ax.set_xticks([128, 256, 512, 1024]); ax.set_xticklabels([128, 256, 512, 1024])
    fig.subplots_adjust(hspace=0.55, wspace=0.12)
    save(fig, F('fig07_resource_sweeps.png'), [R('processed', 'exp3_quantum_summary.csv'), R('raw', 'exp3_quantum.jsonl')])

    # Fig 8: quantum vs classical at baseline
    cs = pd.read_csv(R('processed', 'exp3_classical_summary.csv'))
    fig, axs = plt.subplots(1, 3, figsize=(9.4, 3.4), sharey=False)
    for ax, ds in zip(axs, ['wbcd', 'wine', 'digits']):
        labs, ys, los, his, cols = [], [], [], [], []
        for i, mname in enumerate(models):
            r = qs[(qs.dataset == ds) & (qs.model == mname) & (qs.condition == 'base')].iloc[0]
            labs.append(WFN[mname]); ys.append(r.test_mean); los.append(r.ci_lo); his.append(r.ci_hi); cols.append(PALETTE[0])
        for feat in ['pca', 'full']:
            for cm in ['logreg', 'svm_rbf', 'rf', 'gb']:
                r = cs[(cs.dataset == ds) & (cs.features == feat) & (cs.n == 4) & (cs.model == cm)].iloc[0]
                labs.append(f"{ {'logreg': 'LR', 'svm_rbf': 'RBF-SVM', 'rf': 'RF', 'gb': 'GB'}[cm]} ({'PCA-4' if feat == 'pca' else 'all feat.'})")
                ys.append(r.test_mean); los.append(r.ci_lo); his.append(r.ci_hi); cols.append(PALETTE[1] if feat == 'pca' else PALETTE[2])
        y = np.arange(len(labs))[::-1]
        ys, los, his = map(np.array, (ys, los, his))
        ax.errorbar(ys, y, xerr=[ys - los, his - ys], fmt='none', ecolor='#999999', lw=1, capsize=2)
        ax.scatter(ys, y, c=cols, s=30, zorder=3)
        ax.set_yticks(y); ax.set_yticklabels(labs if ds == 'wbcd' else [''] * len(labs), fontsize=7)
        ax.set_title(DSN[ds], fontsize=8); ax.set_xlabel('Test accuracy (mean ± 95% CI, 20 seeds)')
    fig.suptitle('Fig. 8  Simulated hybrid models vs. tuned classical baselines (baseline condition)', fontsize=10)
    note(axs[0], 'Blue: simulated quantum (p2 = 0.001, r = 0.01, S = 512). Orange: classical on the same PCA-4 features. Green: classical on all features.')
    save(fig, F('fig08_quantum_vs_classical.png'), [R('processed', 'exp3_quantum_summary.csv'), R('processed', 'exp3_classical_summary.csv')])

if os.path.exists(R('processed', 'exp4_matched_budget_curves.csv')):
    A = pd.read_csv(R('processed', 'exp4_matched_budget_curves.csv'))
    fig, axs = plt.subplots(1, 3, figsize=(9.4, 3.3), sharey=True)
    for ax, ds in zip(axs, ['wbcd', 'wine', 'digits']):
        for i, fam in enumerate(['vqc_ps', 'vqc_spsa', 'vqc_cobyla', 'qkm']):
            g = A[(A.dataset == ds) & (A.cost_measure == 'shots_train') & (A.family == fam)].dropna(subset=['test'])
            ax.step(g.budget, g.test, where='post', color=PALETTE[i], lw=1.8, label=WFN[fam])
            ax.fill_between(g.budget, g.ci_lo, g.ci_hi, step='post', color=PALETTE[i], alpha=0.12, lw=0)
        ax.set(xscale='log', xlabel='Training-shot budget $C_0$', title=DSN[ds])
    axs[0].set_ylabel('$A^*(C_0)$: test accuracy of validation-selected config')
    axs[2].legend(fontsize=7)
    fig.suptitle('Fig. 9  Matched-budget performance–cost curves (Eq. 12)', fontsize=10)
    note(axs[0], 'Configs: optimiser x {L, S} x checkpoint at p2 = 0.001, r = 0.01; selection on mean validation accuracy, 10 seeds.')
    save(fig, F('fig09_matched_budget.png'), [R('processed', 'exp4_matched_budget_curves.csv'), R('raw', 'exp4_quantum_with_costs.csv')])

if os.path.exists(R('processed', 'exp5_rqc.csv')):
    Rq = pd.read_csv(R('processed', 'exp5_rqc.csv'))
    Pq = pd.read_csv(R('processed', 'exp5_psi.csv'))
    fig, axs = plt.subplots(1, 2, figsize=(9.4, 3.8), gridspec_kw=dict(width_ratios=[1.1, 1]))
    ax = axs[0]
    g = Rq[(Rq.dataset == 'wbcd') & (Rq.classical == 'logreg') & (Rq.c_cost == 'fit_seconds_measured')]
    qcs = ['qpu_exec_s_simulated', 'e2e_s_modelled_0.01', 'e2e_s_modelled_0.1', 'e2e_s_modelled_1.0', 'host_s_measured']
    qcl = ['QPU exec\n(sim.)', 'E2E 10 ms\n(model)', 'E2E 100 ms\n(model)', 'E2E 1 s\n(model)', 'Host sim.\n(meas.)']
    for i, mname in enumerate(models):
        gg = g[g.quantum == mname].set_index('q_cost').loc[qcs]
        x = np.arange(len(qcs)) + (i - 1.5) * 0.15
        lo = np.exp(gg.boot_lnR_lo); hi = np.exp(gg.boot_lnR_hi)
        ax.errorbar(x, gg.R_QC, yerr=[gg.R_QC - lo, hi - gg.R_QC], fmt=MARKERS[i], color=PALETTE[i], ms=5, capsize=2, label=WFN[mname])
    ax.axhline(1, color='#191919', lw=0.8, ls='--')
    ax.set(yscale='log', xticks=range(len(qcs)), ylabel='$R_{QC}$ vs. logistic regression (WBCD)', title='$R_{QC}$ depends on the cost definition')
    ax.set_xticklabels(qcl, fontsize=7)
    ax.legend(fontsize=6.5)
    ax = axs[1]
    g = Pq[(Pq.dataset == 'wbcd') & np.isfinite(Pq.psi)].copy()
    g['lab'] = g.model.map(WFN) + ': ' + g.path + ' ' + g.from_pt + '→' + g.to_pt
    g = g.reset_index(drop=True)
    y = np.arange(len(g))[::-1]
    for i, r in g.iterrows():
        col = PALETTE[0] if r.reportable else '#999999'
        if np.isfinite(r.psi):
            ax.errorbar(r.psi, y[i], xerr=[[r.psi - r.boot_lo], [r.boot_hi - r.psi]] if np.isfinite(r.boot_lo) else None,
                        fmt='o', color=col, ms=4, capsize=2)
    ax.axvline(0, color='#191919', lw=0.8, ls='--')
    ax.set_yticks(y); ax.set_yticklabels(g.lab, fontsize=5.5)
    ax.set(xlabel='$\\hat\\Psi_R$ (bootstrap 95% CI)', title='$\\Psi_R$ by scaling path (WBCD)')
    ax.set_xlim(np.nanmin(g.boot_lo) - 0.3, np.nanmax(g.boot_hi) + 0.3)
    fig.suptitle('Fig. 10  Stability of the supplementary indicators (Eqs. 14–17)', fontsize=10)
    note(axs[0], 'Right: blue = meets reporting conditions (a)-(c) of Sec. 7.4.2, grey = not; pairs with unchanged cost (Psi undefined) omitted. Left CIs: bootstrap, 20 seeds.')
    fig.subplots_adjust(wspace=0.55)
    save(fig, F('fig10_indicators.png'), [R('processed', 'exp5_rqc.csv'), R('processed', 'exp5_psi.csv')])
print('figures done')
