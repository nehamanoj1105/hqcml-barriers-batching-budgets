"""Stage 4a pilot: choose optimiser hyperparameters using VALIDATION accuracy only, on pilot
seeds (900-902) that are never used in the main experiments. WBCD, n=4, L=2, S=512,
p2=0.001, readout=0.01 (the Exp-3 baseline condition)."""
import sys, os, json, time, itertools
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.data import make_split
from hqcml.vqc import VQC

OUT = os.path.join(os.path.dirname(__file__), '..', 'results', 'raw', 'pilot_hparams.csv')
SEEDS = [900, 901, 902]
CK = [10, 25, 50, 100]
grid = ([('ps', dict(lr=lr), 50, 16) for lr in (0.03, 0.1, 0.3)]
        + [('spsa', dict(spsa_a=a, spsa_c=c), 100, 16) for a in (0.2, 0.6, 1.5) for c in (0.1, 0.3)]
        + [('cobyla', dict(cobyla_rhobeg=r), 100, 32) for r in (0.3, 1.0)])
rows = []
for opt, hp, I, B in grid:
    for seed in SEEDS:
        d = make_split('wbcd', 4, seed)
        t0 = time.perf_counter()
        m = VQC(4, 2, opt, S=512, p2=0.001, readout=0.01, seed=seed, **hp)
        m.fit(d['Xtr'], d['ytr'], I, B, checkpoint_at=CK)
        wall = time.perf_counter() - t0
        for it, th in sorted(m.checkpoints.items()):
            rows.append(dict(opt=opt, hp=json.dumps(hp), I=I, B=B, seed=seed, iteration=it,
                             val_acc=m.accuracy(d['Xva'], d['yva'], theta=th), host_seconds=wall))
        rows.append(dict(opt=opt, hp=json.dumps(hp), I=I, B=B, seed=seed, iteration='final',
                         val_acc=m.accuracy(d['Xva'], d['yva']), host_seconds=wall))
        print(opt, hp, seed, rows[-1]['val_acc'], f'{wall:.1f}s', flush=True)
pd.DataFrame(rows).to_csv(OUT, index=False)
df = pd.DataFrame(rows)
print(df[df.iteration == 'final'].groupby(['opt', 'hp']).val_acc.agg(['mean', 'std']))
