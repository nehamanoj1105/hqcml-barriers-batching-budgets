"""Analytical resource model, implemented exactly as in the manuscript (Eqs. 5, 8, 9, 11)."""
from __future__ import annotations
import math


def f_proxy(eps, G):                       # Eq. (5)
    return (1.0 - eps) ** G


def n_it(workflow, P, B, M, N_fwd=None):
    """Circuits per synchronisation barrier, Table 4 conventions."""
    if workflow == 'ps':
        nf = 1 if N_fwd is None else N_fwd
        return B * M * (2 * P + nf)
    if workflow == 'spsa':
        nf = 0 if N_fwd is None else N_fwd
        return B * M * (2 + nf)
    if workflow == 'cobyla':
        return B * M                     # one objective evaluation per 'iteration'
    raise ValueError(workflow)


def n_circ(workflow, I, P, B, M, N_fwd=None):     # Eq. (8)
    return I * n_it(workflow, P, B, M, N_fwd)


def n_circ_kernel(N, N_test):                   # Table 4, QKM row
    return N * (N - 1) // 2 + N * N_test


def t_train_simple(N_shot, N_circ, t_shot, t_ovh):            # Eq. (9)
    return N_shot * t_shot + N_circ * t_ovh


def t_train_batched(I, Nit, S, t_shot, b, t_sub, t_cl):        # Eq. (11)
    return I * (Nit * S * t_shot + math.ceil(Nit / b) * t_sub + t_cl)
