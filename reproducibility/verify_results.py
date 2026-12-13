"""Re-run the result checks and summarise them, without writing anything into the repository.

Usage:  python reproducibility/verify_results.py [--skip-a01] [--keep DIR]

What it does
  1. Runs the independent audit scripts audit/scripts/a01..a05 and the pipeline self-check
     analysis/verify_v3.py with HQCML_AUDIT_OUT pointing to a temporary directory.
  2. Compares every fresh output with the supplied file in audit/outputs/:
       * a03-a05 macro cross-checks: number of macros, number with match == True, and any macro whose
         recomputed value or match flag differs from the supplied run;
       * a01/a02/verify_v3 JSON: identical content, otherwise the list of differing keys;
       * verify_v3: boolean checks that are False.
  3. Reports the status counts of audit/traceability/result_traceability_matrix.csv (read only).

What it does NOT do: it does not re-execute experiments, does not regenerate processed outputs (use
reproducibility/run_all.sh for that) and does not rebuild the traceability matrix (a06 writes into the
repository; run it in a workspace copy via run_all.sh verify if needed).

Exit code 0 only if every audit macro matches, no fresh output differs from the supplied one, and every
boolean self-check is True.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SUPPLIED = REPO / 'audit' / 'outputs'
SCRIPTS = ['audit/scripts/a01_simulator_reference_check.py', 'audit/scripts/a02_independent_recompute.py',
           'audit/scripts/a03_macro_crosscheck.py', 'audit/scripts/a04_extended_recompute.py',
           'audit/scripts/a05_remaining_recompute.py', 'analysis/verify_v3.py']


def run(script: str, out: Path) -> tuple[int, float]:
    import time
    env = dict(os.environ, HQCML_AUDIT_OUT=str(out), MPLBACKEND='Agg', PYTHONDONTWRITEBYTECODE='1',
               PYTHONPATH=os.pathsep.join([str(REPO / 'src'), os.environ.get('PYTHONPATH', '')]))
    t0 = time.time()
    r = subprocess.run([sys.executable, str(REPO / script)], cwd=REPO / Path(script).parent, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (out / (Path(script).stem + '.log')).write_text(r.stdout)
    return r.returncode, time.time() - t0


def json_diff(a: Path, b: Path) -> list[str]:
    x, y = json.loads(a.read_text()), json.loads(b.read_text())
    if not isinstance(x, dict) or not isinstance(y, dict):
        return [] if x == y else ['<whole file>']
    return sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))


def main() -> int:
    import pandas as pd
    keep = sys.argv[sys.argv.index('--keep') + 1] if '--keep' in sys.argv else None
    scripts = [s for s in SCRIPTS if not ('a01' in s and '--skip-a01' in sys.argv)]
    out = Path(keep) if keep else Path(tempfile.mkdtemp(prefix='hqcml_verify_'))
    out.mkdir(parents=True, exist_ok=True)
    ok = True
    print(f'fresh outputs: {out}')
    for s in scripts:
        rc, dt = run(s, out)
        print(f'  {"ok  " if rc == 0 else "FAIL"} {s} ({dt:.0f} s)')
        if rc != 0:
            ok = False
            print('    ' + '\n    '.join((out / (Path(s).stem + '.log')).read_text().splitlines()[-8:]))

    print('\nMacro cross-checks (a03-a05)')
    for name in ('a03_macro_crosscheck.csv', 'a04_macro_crosscheck.csv', 'a05_macro_crosscheck.csv'):
        f = out / name
        if not f.exists():
            print(f'  {name}: not produced'); ok = False; continue
        x = pd.read_csv(f)
        y = pd.read_csv(SUPPLIED / name)
        nmatch = int(x['match'].astype(str).eq('True').sum())
        changed = []
        if list(x['macro']) == list(y['macro']):
            for col in ('recomputed', 'match'):
                d = x[col].astype(str) != y[col].astype(str)
                changed += [f'{m} ({col})' for m in x.loc[d, 'macro']]
        else:
            changed = ['<macro list differs>']
        print(f'  {name}: {nmatch}/{len(x)} match manuscript; differences from supplied run: {changed or "none"}')
        ok &= nmatch == len(x) and not changed

    print('\nJSON outputs')
    for name in ('a01_simulator_reference_check.json', 'a02_results.json', 'verify_v3.json'):
        f = out / name
        if not f.exists():
            if name.startswith('a01') and '--skip-a01' in sys.argv:
                continue
            print(f'  {name}: not produced'); ok = False; continue
        d = json_diff(f, SUPPLIED / name)
        print(f'  {name}: {"identical to supplied" if not d else "DIFFERS in " + ", ".join(d[:10])}')
        ok &= not d
    vf = out / 'verify_v3.json'
    if vf.exists():
        v = json.loads(vf.read_text())
        bools = {k: x for k, x in v.items() if isinstance(x, bool)}
        false = [k for k, x in bools.items() if not x]
        print(f'  verify_v3 boolean self-checks: {len(bools) - len(false)}/{len(bools)} True'
              + (f'; False: {false}' if false else ''))
        ok &= not false

    m = REPO / 'audit' / 'traceability' / 'result_traceability_matrix.csv'
    if m.exists():
        t = pd.read_csv(m)
        print(f'\nTraceability matrix (read only): {len(t)} rows')
        for k, n in t['verification_status'].value_counts().items():
            print(f'  {n:4d}  {k}')
    print('\nRESULT:', 'ALL CHECKS PASSED' if ok else 'SOME CHECKS FAILED (see above)')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
