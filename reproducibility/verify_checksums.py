"""Verify (or, with --write, create) SHA-256 manifests of the supplied result files.

Manifests checked:
  results/SHA256SUMS_raw_v3.txt                       v3 raw outputs (from the source project, unchanged)
  results/historical/raw_v1_original/SHA256SUMS.txt   frozen v1 raw outputs
  results/historical/raw_v2_frozen/SHA256SUMS.txt     frozen v2 raw outputs
  results/SHA256SUMS_release.txt                      every file in results/raw and results/processed (release manifest)

Usage:  python reproducibility/verify_checksums.py            # verify, exit code 1 on any mismatch
        python reproducibility/verify_checksums.py --write    # (re)create the release manifest; maintainers only
"""
from __future__ import annotations
import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFESTS = [
    (REPO / 'results' / 'SHA256SUMS_raw_v3.txt', REPO / 'results' / 'raw'),
    (REPO / 'results' / 'historical' / 'raw_v1_original' / 'SHA256SUMS.txt', REPO / 'results' / 'historical' / 'raw_v1_original'),
    (REPO / 'results' / 'historical' / 'raw_v2_frozen' / 'SHA256SUMS.txt', REPO / 'results' / 'historical' / 'raw_v2_frozen'),
    (REPO / 'results' / 'SHA256SUMS_release.txt', REPO / 'results'),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def parse(manifest: Path):
    for line in manifest.read_text().splitlines():
        if line.strip():
            digest, name = line.split(None, 1)
            yield digest, name.strip().lstrip('*')


def write_release_manifest() -> None:
    lines = []
    for sub in ('raw', 'processed'):
        for p in sorted((REPO / 'results' / sub).rglob('*')):
            if p.is_file():
                lines.append(f'{sha256(p)}  {p.relative_to(REPO / "results").as_posix()}')
    (REPO / 'results' / 'SHA256SUMS_release.txt').write_text('\n'.join(lines) + '\n')
    print(f'wrote {len(lines)} entries to results/SHA256SUMS_release.txt')


def verify() -> int:
    bad = 0
    for manifest, base in MANIFESTS:
        if not manifest.exists():
            print(f'MISSING manifest: {manifest.relative_to(REPO)}'); bad += 1; continue
        n = 0
        for digest, name in parse(manifest):
            p = base / name; n += 1
            if not p.exists():
                print(f'MISSING  {p.relative_to(REPO)}'); bad += 1
            elif sha256(p) != digest:
                print(f'CHANGED  {p.relative_to(REPO)}'); bad += 1
        print(f'{manifest.relative_to(REPO)}: {n} files checked')
    print('ALL CHECKSUMS OK' if bad == 0 else f'{bad} PROBLEM(S)')
    return 1 if bad else 0


if __name__ == '__main__':
    if '--write' in sys.argv:
        write_release_manifest()
    else:
        sys.exit(verify())
