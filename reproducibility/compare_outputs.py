"""Compare the outputs of a reproduction workspace with the supplied outputs of this repository.

Usage:  python reproducibility/compare_outputs.py <workspace_dir> [--scope analysis|experiments]

scope 'analysis' (default) compares, for every file present in BOTH trees:
  results/processed/*, manuscript/results_macros.tex, manuscript/tables/*, results/figures/*.source.txt
scope 'experiments' compares results/raw/* (re-executed experiments vs supplied raw outputs).

A file is IDENTICAL if its bytes match. Otherwise CSV/JSONL files are compared column by column after
aligning rows (sorted on all deterministic columns): EQUIVALENT means every deterministic column matches
exactly and only row order and/or host-measured wall-clock columns differ. Anything else is DIFFERENT.
Exit code 0 only if every compared file is IDENTICAL or EQUIVALENT. Nothing is written to the repository.
"""
from __future__ import annotations
import filecmp
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def is_host_measured(col: str) -> bool:
    """Host wall-clock columns are machine-dependent by nature and are reported separately."""
    return 'host' in col or col.endswith('seconds_measured') or col.endswith('_s_measured')


def numeric_diff(a: Path, b: Path) -> str:
    """Order-insensitive comparison. Rows are aligned by sorting on all non-host columns
    (parallel-pool experiments write rows in completion order). Deterministic columns must
    match exactly; host-measured wall-clock columns are summarised, never treated as equal."""
    try:
        import pandas as pd
        rd = (lambda p: pd.read_json(p, lines=True)) if a.suffix == '.jsonl' else pd.read_csv
        x, y = rd(a), rd(b)
        if x.shape != y.shape or list(x.columns) != list(y.columns):
            return f'STRUCTURE DIFFERS: shape {x.shape} vs {y.shape}'
        host = [c for c in x.columns if is_host_measured(c)]
        det = [c for c in x.columns if c not in host]
        xs, ys = x.astype({c: str for c in det if x[c].dtype == object}), y.astype({c: str for c in det if y[c].dtype == object})
        xs = xs.sort_values(det, kind='mergesort').reset_index(drop=True)
        ys = ys.sort_values(det, kind='mergesort').reset_index(drop=True)
        bad = []
        for c in det:
            if xs[c].dtype.kind in 'fi' and ys[c].dtype.kind in 'fi':
                d = float((xs[c] - ys[c]).abs().max())
                if d > 0:
                    bad.append(f'{c} (max |diff| {d:.3g})')
            elif not xs[c].astype(str).equals(ys[c].astype(str)):
                bad.append(c)
        order = 'same row order' if x[det].astype(str).equals(y[det].astype(str)) else 'row order differs'
        hs = ''
        if host:
            ratio = (xs[host[0]] / ys[host[0]]).median()
            hs = f'; host-measured columns {host} differ as expected (median ratio of {host[0]}: {ratio:.3f})'
        if bad:
            return f'DETERMINISTIC COLUMNS DIFFER: {bad[:6]} ({order}){hs}'
        return f'all {len(det)} deterministic columns identical after row alignment ({order}){hs}'
    except Exception as e:  # pragma: no cover - diagnostic only
        return f'not comparable numerically ({e})'


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__); return 2
    ws = Path(sys.argv[1]).resolve()
    scope = sys.argv[sys.argv.index('--scope') + 1] if '--scope' in sys.argv else 'analysis'
    if scope == 'experiments':
        pairs = [('results/raw', '*')]
    else:
        pairs = [('results/processed', '*'), ('manuscript', 'results_macros.tex'), ('manuscript/tables', '*'), ('results/figures', '*.source.txt')]
    n = same = equiv = 0
    for sub, pat in pairs:
        for f in sorted((ws / sub).glob(pat)):
            ref = REPO / sub / f.name
            if not f.is_file() or not ref.exists():
                continue
            n += 1
            if filecmp.cmp(f, ref, shallow=False):
                same += 1
            else:
                info = numeric_diff(f, ref) if f.suffix in ('.csv', '.jsonl') else 'bytes differ'
                if info.startswith('all '):
                    equiv += 1
                    print(f'EQUIVALENT {sub}/{f.name}: {info}')
                else:
                    print(f'DIFFERENT  {sub}/{f.name}: {info}')
    print(f'{same}/{n} compared files byte-identical, {equiv} equivalent, {n - same - equiv} different ({scope})')
    return 0 if n and same + equiv == n else 1


if __name__ == '__main__':
    sys.exit(main())
