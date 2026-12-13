"""Discrete-event simulator of hybrid HQCML execution.

Implemented independently of the analytical equations: it schedules individual events
(job submission, uplink, queueing, worker allocation, circuit execution, downlink,
synchronisation barrier, classical processing) on a heap-ordered event list.

Components (module list in the task specification):
  workload generator -> list of circuits per barrier (trace)
  batch manager       -> splits the circuits of a barrier into jobs of at most b circuits
  job submission mgr  -> 'blocking' (next job only after previous returns), 'async'
                          (all jobs of a barrier submitted at once)
  queue/resource model-> FIFO device queue with `workers` identical QPUs, background
                          queueing delay ~ Exp(mean queue_mean) per job (paid once per
                          session in 'session' mode)
  sync model          -> barrier waits for all jobs; then classical processing t_cl
Stochastic elements: lognormal network latency (mean t_lat, CV lat_cv), exponential
queueing delay, Gaussian classical time (mean t_cl, CV cl_cv, truncated at 0).
Unmodelled-by-Eq.(11) effect included by default: per-circuit load/compile time t_load
inside a job.
"""
from __future__ import annotations
import heapq
from collections import deque
import math
from dataclasses import dataclass, field
import numpy as np


@dataclass
class DESConfig:
    t_shot: float              # seconds per shot (circuit duration + reset + readout)
    S: int                     # shots per circuit
    b: int = 1                 # circuits per job
    t_lat: float = 0.1         # mean submission round-trip latency per job (s)
    lat_cv: float = 0.25
    queue_mean: float = 0.0    # mean background queueing delay per job (s)
    workers: int = 1
    mode: str = 'blocking'     # 'blocking' | 'async'
    session: bool = False      # queueing delay paid once per run
    t_cl: float = 0.0          # mean classical time per barrier (s)
    cl_cv: float = 0.1
    t_load: float = 0.0005     # per-circuit load/compile time inside a job (s)
    seed: int = 0


@dataclass
class DESResult:
    total: float = 0.0
    latency: float = 0.0       # sum over jobs of latency (s)
    queue_wait: float = 0.0    # sum over jobs of queueing delay incl. waiting for a worker
    exec_time: float = 0.0     # sum over jobs of QPU execution time (shots + load)
    classical: float = 0.0     # sum of classical processing time
    n_jobs: int = 0
    n_circuits: int = 0
    busy: list = field(default_factory=list)

    def as_dict(self):
        d = {k: v for k, v in self.__dict__.items() if k != 'busy'}
        return d


def simulate(trace, cfg: DESConfig) -> DESResult:
    rng = np.random.default_rng(cfg.seed)
    sig = math.sqrt(math.log(1 + cfg.lat_cv ** 2)) if cfg.lat_cv > 0 else 0.0
    mu = math.log(cfg.t_lat) - sig ** 2 / 2 if cfg.t_lat > 0 else None

    def lat():
        if cfg.t_lat <= 0:
            return 0.0
        return float(rng.lognormal(mu, sig)) if sig > 0 else cfg.t_lat

    res = DESResult()
    ev = []
    seq = [0]

    def push(t, fn, *args):
        seq[0] += 1
        heapq.heappush(ev, (t, seq[0], fn, args))

    free_workers = [cfg.workers]
    waiting = deque()      # FIFO of (ready_time, job) waiting for a worker
    session_paid = [False]
    state = {'it': 0, 'pending': 0, 'jobs_left': [], 'now': 0.0}

    def job_exec_time(nc):
        return nc * (cfg.S * cfg.t_shot + cfg.t_load)

    def start_barrier(t):
        if state['it'] >= len(trace):
            res.total = t
            return
        nc = int(trace[state['it']])
        sizes = [cfg.b] * (nc // cfg.b) + ([nc % cfg.b] if nc % cfg.b else [])
        res.n_circuits += nc
        state['jobs_left'] = deque(sizes)
        state['pending'] = len(sizes)
        if cfg.mode == 'async':
            for s in sizes:
                submit(t, s)
            state['jobs_left'] = deque()
        else:
            submit(t, state['jobs_left'].popleft())

    def submit(t, nc):
        res.n_jobs += 1
        l = lat()
        up, down = l / 2, l / 2
        res.latency += l
        if cfg.session and session_paid[0]:
            q = 0.0
        else:
            q = float(rng.exponential(cfg.queue_mean)) if cfg.queue_mean > 0 else 0.0
            session_paid[0] = True
        res.queue_wait += q
        push(t + up + q, arrive, nc, down)

    def arrive(t, nc, down):
        if free_workers[0] > 0:
            free_workers[0] -= 1
            run_job(t, nc, down)
        else:
            waiting.append((t, nc, down))

    def run_job(t, nc, down):
        d = job_exec_time(nc)
        res.exec_time += d
        push(t + d, finish, nc, down)

    def finish(t, nc, down):
        if waiting:
            t_ready, nc2, down2 = waiting.popleft()
            res.queue_wait += t - t_ready
            run_job(t, nc2, down2)
        else:
            free_workers[0] += 1
        push(t + down, returned)

    def returned(t):
        state['pending'] -= 1
        if cfg.mode != 'async' and state['jobs_left']:
            submit(t, state['jobs_left'].popleft())
        elif state['pending'] == 0:
            c = max(0.0, rng.normal(cfg.t_cl, cfg.cl_cv * cfg.t_cl)) if cfg.t_cl > 0 else 0.0
            res.classical += c
            state['it'] += 1
            push(t + c, start_barrier)

    push(0.0, start_barrier)
    while ev:
        t, _, fn, args = heapq.heappop(ev)
        fn(t, *args)
    return res


def t_shot_from_gates(g1, g2, cfg_dev):
    """Per-shot time: reset + readout + serial gate durations (conservative, no gate parallelism)."""
    return cfg_dev['t_reset'] + cfg_dev['t_readout'] + g1 * cfg_dev['t_1q'] + g2 * cfg_dev['t_2q']
