"""Release-level tests: seed reproducibility, workload construction, portable result-file generation and the
reproducibility helpers. Expected values come from the definitions in the code and the manuscript (no invented
numerical targets)."""
import importlib.util
import os
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'src'))
from hqcml.vqc import VQC                       # noqa: E402
from hqcml.kernel import QKernel                # noqa: E402
from hqcml.workload import trace_analytic, trace_kernel, trace_from_executor  # noqa: E402
from hqcml.data import make_split               # noqa: E402

RNG = np.random.default_rng(11)
X = RNG.uniform(0, np.pi, (24, 4)); Y = np.where(RNG.random(24) > 0.5, 1, -1)


@pytest.mark.parametrize('opt', ['ps', 'spsa', 'cobyla'])
def test_same_seed_gives_identical_training(opt):
    a = VQC(4, 1, opt, S=64, seed=7).fit(X, Y, iterations=3, batch_size=6)
    b = VQC(4, 1, opt, S=64, seed=7).fit(X, Y, iterations=3, batch_size=6)
    assert np.array_equal(a.theta, b.theta) and a.ex.trace == b.ex.trace


def test_different_seed_changes_training():
    a = VQC(4, 1, 'spsa', S=64, seed=7).fit(X, Y, iterations=3, batch_size=6)
    b = VQC(4, 1, 'spsa', S=64, seed=8).fit(X, Y, iterations=3, batch_size=6)
    assert not np.array_equal(a.theta, b.theta)


def test_split_is_seed_reproducible():
    s1, s2 = make_split('wine', 4, 3), make_split('wine', 4, 3)
    assert all(np.array_equal(s1[k], s2[k]) for k in s1)


def test_executor_trace_matches_analytic_trace_for_ps():
    m = VQC(4, 2, 'ps', S=32, seed=1).fit(X, Y, iterations=2, batch_size=4)
    assert trace_from_executor(m.ex) == trace_analytic('ps', 2, 16, 4, 1)


def test_kernel_trace_is_one_barrier_of_pairs():
    assert trace_kernel(120) == [120 * 119 // 2]


def test_figure_sources_are_repository_relative(tmp_path):
    pytest.importorskip('matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from hqcml.plotting import save
    fig, ax = plt.subplots(); ax.plot([0, 1], [0, 1])
    src = REPO / 'results' / 'raw' / 'exp1_counts.csv'
    save(fig, str(tmp_path / 'f.png'), [str(src)])
    text = (tmp_path / 'f.source.txt').read_text().strip()
    assert text == 'results/raw/exp1_counts.csv'
    assert (tmp_path / 'f.pdf').exists()


def _load(name):
    spec = importlib.util.spec_from_file_location(name, REPO / 'reproducibility' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


def test_checksum_helper_detects_changes(tmp_path):
    vc = _load('verify_checksums')
    p = tmp_path / 'a.txt'; p.write_text('x')
    d1 = vc.sha256(p); p.write_text('y')
    assert d1 != vc.sha256(p)


def test_supplied_v3_raw_checksums_hold():
    vc = _load('verify_checksums')
    for digest, name in vc.parse(REPO / 'results' / 'SHA256SUMS_raw_v3.txt'):
        assert vc.sha256(REPO / 'results' / 'raw' / name) == digest


def test_compare_outputs_alignment_and_host_columns(tmp_path):
    """Row order and host wall-clock columns may differ (EQUIVALENT); any deterministic difference must not."""
    co = _load('compare_outputs')
    a, b, c = tmp_path / 'a.csv', tmp_path / 'b.csv', tmp_path / 'c.csv'
    a.write_text('seed,acc,host_seconds_measured\n0,0.9,1.0\n1,0.8,2.0\n')
    b.write_text('seed,acc,host_seconds_measured\n1,0.8,2.5\n0,0.9,1.1\n')     # permuted, other timings
    c.write_text('seed,acc,host_seconds_measured\n1,0.8,2.0\n0,0.91,1.0\n')    # one accuracy differs
    assert co.numeric_diff(a, b).startswith('all ')
    assert co.numeric_diff(a, c).startswith('DETERMINISTIC COLUMNS DIFFER')
    assert co.is_host_measured('host_train_gram_s') and not co.is_host_measured('test_acc')
