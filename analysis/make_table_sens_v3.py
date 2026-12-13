"""v3: LaTeX table for the DES sensitivity analysis (reads processed sensitivity outputs; no hand-typed numbers)."""
import os, json, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, '..', 'results', 'processed')
OUT = os.path.join(H, '..', 'manuscript', 'tables')  # release layout
S = json.load(open(os.path.join(P, 'sensitivity_summary_v3.json')))
rows = [
 ('C1', 'Batching faster than individual submission', 'all cells', S['C1']),
 ('C2', 'Session faster than batching', 'queue $>0$', S['C2']),
 ('C3', 'Async + session strictly fastest', 'all cells', S['C3']),
 ('C3b', 'Async + session fastest or within 1\\%', 'all cells', S['C3b']),
 ('C4', 'SPSA: async without session slower than session', 'SPSA, queue $>0$', S['C4']),
 ('C5', 'Worker scaling order kernel, PS $>$ SPSA ($W=8$)', 'all $t_{\\mathrm{load}}\\times$latency', S['worker_order_holds']),
]
L = ['\\begin{tabular}{llll}', '\\toprule', 'ID & Baseline conclusion & Cells tested & Holds \\\\', '\\midrule']
L += [f'{a} & {b} & {c} & {d} \\\\' for a, b, c, d in rows]
def _fmt(d): return ', '.join(f"{v:.1f}" for v in d.values())
L += ['\\midrule',
      'M1 & MAPE (\\%) of Eq.~\\eqref{eq:tbatch}, latency 10\\,ms & $t_{\\mathrm{load}}=0, 0.1, 0.5, 2$\\,ms & ' + _fmt(S['eq3_mape_by_tload_lat10ms']) + ' \\\\',
      'M2 & MAPE (\\%) of Eq.~\\eqref{eq:tbatch}, latency 1\\,s & $t_{\\mathrm{load}}=0, 0.1, 0.5, 2$\\,ms & ' + _fmt(S['eq3_mape_by_tload_lat1s']) + ' \\\\',
      f"M3 & Maximum MAPE (\\%) of Eq.~\\eqref{{eq:tbatchext}} & all cells & {S['eq4_mape_max']:.1f} \\\\",
      '\\bottomrule', '\\end{tabular}']
open(os.path.join(OUT, 'tab_sens.tex'), 'w').write('\n'.join(L) + '\n')
pd.DataFrame(rows, columns=['id', 'conclusion', 'cells', 'holds']).to_csv(os.path.join(OUT, 'tab_sens.csv'), index=False)
print('tab_sens written')
