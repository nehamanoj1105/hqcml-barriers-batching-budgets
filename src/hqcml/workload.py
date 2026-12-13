"""Workload generator: converts executed optimiser runs (Executor traces) or analytical
per-barrier counts into lists of circuits per synchronisation barrier for the DES."""
from __future__ import annotations
from .analytic import n_it


def trace_from_executor(executor):
    """Circuits per barrier as actually executed (training only)."""
    return list(executor.trace)


def trace_analytic(workflow, I, P, B, M, N_fwd=None):
    """I barriers of N_it circuits each (Table 4 conventions)."""
    return [n_it(workflow, P, B, M, N_fwd)] * I


def trace_kernel(N):
    """QKM training: one barrier containing all N(N-1)/2 Gram circuits."""
    return [N * (N - 1) // 2]
