"""v3 figures (supersedes make_figures_v2.py; equation numbers match the revised manuscript; accuracy CIs are BCa bootstrap (v4)). Every plotted point is computed here from a results/ CSV named in the
figure's *.source.txt sidecar. Provenance is written on each figure (analytical / DES-simulated /
host-measured / simulated-circuit)."""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.plotting import style, save, PALETTE, MARKERS
import matplotlib.pyplot as plt

ROOT = os.path.join(os.path.dirname(__file__), '..')
R = lambda *p: os.path.join(ROOT, 'results', *p)
F = lambda f: os.path.join(ROOT, 'results', 'figures', f)  # release layout
style()
WF = ['ps', 'spsa', 'cobyla', 'kernel']
WFN = {'ps': 'Parameter shift', 'spsa': 'SPSA', 'cobyla': 'COBYLA', 'kernel': 'Quantum kernel',
       'vqc_ps': 'VQC (PS)', 'vqc_spsa': 'VQC (SPSA)', 'vqc_cobyla': 'VQC (COBYLA)', 'qkm': 'QKM'}
DSN = {'wbcd': 'WBCD', 'wine': 'Wine', 'digits': 'Digits 3 vs 8'}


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
ax.set(xscale='log', yscale='log', xlim=lim, ylim=lim, xlabel='Eq. (3), analytical training time (s)', ylabel='Modelled DES training time, mean of 10 seeds (s)')
ax.legend(fontsize=7)
note(ax, 'Blocking submission, 1 worker, b = 32; modelled times under assumed device timings (not QPU measurements).')
save(fig, F('fig04_eq11_vs_des.png'), [R('raw', 'exp1_times.csv')])

# Fig 2: error attribution vs t_sub
a = pd.read_csv(R('processed', 'exp1_ablation_summary.csv'))
fig, ax = plt.subplots(figsize=(4.6, 3.4))
for i, v in enumerate(['full', 'no_jitter', 'no_load']):
    g = a[a.variant == v]
    y = g.MAPE_pct
    ax.plot(g.t_sub * 1000, y, marker=MARKERS[i], color=PALETTE[i], lw=2, ms=6,
            label={'full': 'Full DES', 'no_jitter': 'No jitter', 'no_load': 'No per-circuit load time', 'deterministic': 'Deterministic'}[v])
ax.set(xscale='log', ylim=(0, None), xlabel='Mean submission overhead $t_{sub}$ (ms)', ylabel='MAPE of Eq. (3) against the DES (%)')
ax.legend(fontsize=7)
note(ax, 'PS and SPSA, I = 25, 10 DES seeds per point. Fully deterministic DES (not plotted): MAPE < 1e-12 %.')
save(fig, F('fig05_eq11_error_attribution.png'), [R('processed', 'exp1_ablation_summary.csv'), R('raw', 'exp1_ablation.csv')])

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
note(axs[0], 'Blocking, 1 worker, no queue; executed traces (PS 50x528, SPSA 100x32 circuits per barrier); 10 seeds.')
save(fig, F('fig06_batching_speedup.png'), [R('processed', 'exp2_batching_speedup_q0.csv'), R('raw', 'exp2_des.csv')])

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
note(axs[0], 'Async submission, b = 16, no queue; COBYLA identical to SPSA (same trace shape); dotted line = ideal.')
save(fig, F('fig07_worker_scaling.png'), [R('processed', 'exp2_worker_speedup_q0.csv'), R('raw', 'exp2_des.csv')])

# Strategy comparison (20 seeds, paired by seed index), v2 incl. parallel+session
k = pd.read_csv(R('processed', 'exp2_key_comparison_summary_v2.csv'))
fig, ax = plt.subplots(figsize=(6.8, 3.4))
strats = ['individual', 'batched', 'session', 'parallel', 'parallel_session']
SL = {'individual': 'Individual (b = 1)', 'batched': 'Batched (b = 16)', 'session': 'Batched + session',
      'parallel': 'Async, 4 workers', 'parallel_session': 'Async, 4 workers + session'}
wfs = ['ps', 'spsa', 'kernel']
w = 0.16
for i, st in enumerate(strats):
    g = k[k.strategy == st].set_index('workflow').loc[wfs]
    x = np.arange(len(wfs)) + (i - 2) * w
    ax.bar(x, g['mean_s'], width=w * 0.9, color=PALETTE[i], label=SL[st], yerr=[g['mean_s'] - g.ci_lo, g.ci_hi - g['mean_s']],
           error_kw=dict(lw=0.8, capsize=2))
ax.set(yscale='log', xticks=range(len(wfs)), xticklabels=['Parameter shift', 'SPSA (= COBYLA trace)', 'Quantum kernel'],
       ylabel='Modelled training time (s)')
ax.legend(fontsize=6.5, ncol=3, loc='upper right')
note(ax, 'Modelled (DES) under assumed timings; latency 100 ms, queue 500 ms; mean and 95% t-interval over 20 seeds.')
save(fig, F('fig08_strategy_comparison.png'), [R('processed', 'exp2_key_comparison_summary_v2.csv'), R('raw', 'exp2_des.csv'), R('raw', 'exp2_des_parallel_session_v2.csv')])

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
    note(axs[1, 0], 'Simulated. Mean and 95% BCa bootstrap CI over 10 seeds (20 at baseline). Density-matrix simulation with binomial shot sampling.', y=-0.3)
    fig.subplots_adjust(hspace=0.45)
    save(fig, F('fig10_noise_sweeps.png'), [R('processed', 'exp3_quantum_summary.csv'), R('raw', 'exp3_quantum_v3.jsonl')])

    fig, axs = plt.subplots(3, 3, figsize=(9.2, 7.6), sharey='row')
    for j, ds in enumerate(['wbcd', 'wine', 'digits']):
        sweep_plot(axs[0, j], ds, ['S128', 'S256', 'base', 'S1024'], [128, 256, 512, 1024], 'Shots per circuit S', logx=True)
        sweep_plot(axs[1, j], ds, ['L1', 'base', 'L3'], [1, 2, 3], 'Ansatz layers L'); axs[1, j].set_xticks([1, 2, 3])
        sweep_plot(axs[2, j], ds, ['q4_ro', 'q6_ro', 'q8_ro'], [4, 6, 8], 'Qubits n (readout noise only)'); axs[2, j].set_xticks([4, 6, 8])
        axs[0, j].set_title(DSN[ds], fontsize=8)
    for r in range(3):
        axs[r, 0].set_ylabel('Test accuracy')
    axs[0, 2].legend(fontsize=6.5)
    note(axs[2, 0], 'Simulated; mean and 95% BCa bootstrap CI. Rows 1-2: p2 = 0.001, r = 0.01, n = 4. Row 3: p2 = 0, r = 0.01 (state vector). QKM has no layer sweep.', y=-0.42)
    for ax in axs[0]:
        ax.set_xticks([128, 256, 512, 1024]); ax.set_xticklabels([128, 256, 512, 1024])
    fig.subplots_adjust(hspace=0.55, wspace=0.12)
    save(fig, F('fig11_resource_sweeps.png'), [R('processed', 'exp3_quantum_summary.csv'), R('raw', 'exp3_quantum_v3.jsonl')])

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
        ax.set_title(DSN[ds], fontsize=8); ax.set_xlabel('Test accuracy (mean, 95% BCa bootstrap CI, 20 seeds)')
    note(axs[0], 'Blue: simulated quantum (p2 = 0.001, r = 0.01, S = 512). Orange: classical on the same PCA-4 features. Green: classical on all features.')
    save(fig, F('fig09_quantum_vs_classical.png'), [R('processed', 'exp3_quantum_summary.csv'), R('processed', 'exp3_classical_summary.csv')])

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
    note(axs[0], 'Simulated. Configs: optimiser x {L, S} x checkpoint at p2 = 0.001, r = 0.01; validation-selected; shaded: 95% BCa bootstrap CI (10 seeds).')
    save(fig, F('fig12_matched_budget.png'), [R('processed', 'exp4_matched_budget_curves.csv'), R('processed', 'exp4_quantum_with_costs_v3.csv')])

# ---- Counts validation (E1a): a priori Eq.(1) vs instrumented TRAINING counts
c1 = pd.read_csv(R('raw', 'exp1_counts.csv'))
qt3 = pd.read_json(R('raw', 'exp3_qkm_timing_v3.jsonl'), lines=True)
fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.4))
ax = axs[0]
for i, w in enumerate(['ps', 'spsa', 'cobyla']):
    g = c1[c1.workflow == w]
    ax.scatter(g.circ_eq8_apriori, g.circ_counted, s=10, color=PALETTE[i], marker=MARKERS[i], label=WFN[w], alpha=0.7, linewidths=0)
qa = qt3.N_train * (qt3.N_train - 1) // 2
ax.scatter(qa, qt3.train_circuits, s=14, color=PALETTE[3], marker=MARKERS[3], label='QKM (E3 runs)', alpha=0.7, linewidths=0)
allv = pd.concat([c1[c1.workflow != 'kernel'].circ_eq8_apriori, c1[c1.workflow != 'kernel'].circ_counted, qa])
lim = [allv.min() * 0.7, allv.max() * 1.4]
ax.plot(lim, lim, '--', color='#191919', lw=1)
ax.set(xscale='log', yscale='log', xlim=lim, ylim=lim, xlabel='A priori Eq. (1) training circuits', ylabel='Instrumented training circuits')
ax.legend(fontsize=7)
ax = axs[1]
cb = c1[c1.workflow == 'cobyla'].copy()
cb['rel'] = 100 * (cb.circ_counted - cb.circ_eq8_apriori) / cb.circ_eq8_apriori
for i, I in enumerate(sorted(cb.I.unique())):
    g = cb[cb.I == I].groupby('P').rel.agg(['min', 'max', 'mean']).reset_index()
    ax.errorbar(g.P + (i - 1) * 0.5, g['mean'], yerr=[g['mean'] - g['min'], g['max'] - g['mean']], marker=MARKERS[i],
                color=PALETTE[i], lw=1.6, ms=5, capsize=2, label=f'I = {int(I)}')
ax.axhline(0, color='#191919', lw=0.8)
ax.set(xlabel='Trainable parameters P', ylabel='COBYLA count error vs a priori (%)', xticks=[4, 8, 12, 16])
ax.legend(fontsize=7)
note(axs[0], 'Training circuits only (inference counted separately). VQC: 1296 E1 runs; QKM: 420 E3 runs.')
save(fig, F('fig03_counts_validation.png'), [R('raw', 'exp1_counts.csv'), R('raw', 'exp3_qkm_timing_v3.jsonl')])

# ---- R_QC vs cost ratio (E5)
Rq = pd.read_csv(R('processed', 'exp5_rqc.csv'))
fig, axs = plt.subplots(1, 2, figsize=(8.2, 3.5))
ax = axs[0]
QC = ['qpu_exec_s_simulated', 'e2e_s_modelled_0.01', 'e2e_s_modelled_0.1', 'e2e_s_modelled_1.0', 'host_s_measured']
QL = ['QPU exec. (simulated)', 'E2E, 10 ms (modelled)', 'E2E, 100 ms (modelled)', 'E2E, 1 s (modelled)', 'Host simulation (measured)']
for i, (qc, ql) in enumerate(zip(QC, QL)):
    g = Rq[Rq.q_cost == qc]
    ax.scatter(np.log10(g.cost_ratio), np.log10(g.R_QC), s=10, color=PALETTE[i], marker=MARKERS[i], label=ql, alpha=0.75, linewidths=0)
xx = np.linspace(np.log10(Rq.cost_ratio).min(), np.log10(Rq.cost_ratio).max(), 2)
ax.plot(xx, -xx, ':', color='#191919', lw=1, label='$\\log_{10}R=-\\log_{10}(C_Q/C_C)$')
ax.set(xlabel='$\\log_{10}(C_Q/C_C)$', ylabel='$\\log_{10} R_{QC}$')
ax.legend(fontsize=6)
ax = axs[1]
order = [Rq[Rq.q_cost == qc].log10_R.values for qc in QC]
bp = ax.boxplot(order, widths=0.55, patch_artist=True, medianprops=dict(color='#191919'))
for p, col in zip(bp['boxes'], PALETTE):
    p.set_facecolor(col); p.set_alpha(0.5)
ax.set_xticks(range(1, 6)); ax.set_xticklabels(['QPU exec.\n(sim.)', 'E2E\n10 ms', 'E2E\n100 ms', 'E2E\n1 s', 'Host\n(meas.)'], fontsize=7)
ax.axhline(0, color='#191919', lw=0.8, ls='--')
ax.set(ylabel='$\\log_{10} R_{QC}$ (96 cells per cost definition)')
note(axs[0], '480 cells: 3 datasets x 4 quantum x 4 classical models x 5 quantum x 2 classical cost definitions.')
save(fig, F('fig13_rqc_cost.png'), [R('processed', 'exp5_rqc.csv')])

# ---- Psi_R with bootstrap CIs, all datasets (E5)
Pq = pd.read_csv(R('processed', 'exp5_psi.csv'))
fig, axs = plt.subplots(1, 3, figsize=(10.5, 5.4), sharex=True)
for ax, ds in zip(axs, ['wbcd', 'wine', 'digits']):
    g = Pq[(Pq.dataset == ds) & np.isfinite(Pq.psi)].reset_index(drop=True)
    lab = g.model.map(WFN) + ' | ' + g.path.map({'shots_S': 'S', 'depth_L': 'L', 'iterations': 'it'}) + ' ' + g.from_pt.str.replace('base', 'b') + '→' + g.to_pt.str.replace('base', 'b')
    y = np.arange(len(g))[::-1]
    for i, r in g.iterrows():
        excl = (r.boot_lo > 0) or (r.boot_hi < 0)
        col = PALETTE[0] if r.resolved_v3 else (PALETTE[1] if excl else '#999999')
        ax.errorbar(r.psi, y[i], xerr=[[r.psi - r.boot_lo], [r.boot_hi - r.psi]], fmt='o', color=col, ms=3.5, capsize=1.5, lw=1)
    ax.axvline(0, color='#191919', lw=0.8, ls='--')
    ax.set_yticks(y); ax.set_yticklabels(lab, fontsize=5)
    ax.set(title=DSN[ds], xlabel='$\\hat\\Psi_R$ (paired bootstrap 95% CI)')
fig.text(0.12, -0.01, 'Blue: resolved (CI excludes 0 and |Psi| > 2 sigma_cov); orange: CI excludes 0 only; grey: CI includes 0. Undefined pairs omitted. b = baseline (L = 2, S = 512).', fontsize=6.5, color='#666666')
fig.subplots_adjust(wspace=0.75)
save(fig, F('fig14_psi.png'), [R('processed', 'exp5_psi.csv')])
print('figures done')
