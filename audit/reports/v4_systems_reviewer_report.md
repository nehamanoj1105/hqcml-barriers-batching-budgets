# Reviewer B: computer-systems specialist (internal, adversarial review of v4)

**Scope assessed:**
- workload modelling
- DES architecture
- scheduling assumptions
- batching, queueing, parallelism and session modelling
- resource evaluation
- systems contribution

## 1. Major concerns
1. **No measured execution data.** Every execution time comes from assumed distributions. The 72-cell sensitivity grid shows which conclusions are stable *within* the grid: batching and sessions are stable, while the SPSA strategy preference and closed-form model errors are not. It cannot show that real services lie inside the grid. This is the main weakness of the paper as a systems contribution. A small measured trace would change the paper's standing considerably: for example, per-job latency, queueing and per-circuit overhead from a cloud QPU's free tier, or from a provider's runtime with a local simulator backend.
2. **Model–simulator circularity (handled in v4, but limits the contribution).** The DES equals Eq. (3) plus I·N_it·t_load and zero-mean noise; the audit verified this to 1e-14. The "error of Eq. (3)" is therefore the share of an assumed cost. v4 correctly reframes it as a consistency analysis. Once reframed, however, RQ1's time-model part has no empirical content beyond showing that "omitted per-circuit costs bias closed-form models". The paper should not lean on it.
3. **Session semantics.** Parallel-with-session gives all W workers to one run after a single queueing delay. No provider documents such a mode for a single backend. v4 states this as an idealisation. Results for that strategy (Table 9's fastest row) depend on it.
4. **Single-tenant, exogenous queueing.** Contention between several HQCML jobs, the defining multi-tenant scenario of a shared accelerator, is not modelled. QOS and Qonductor address exactly this, so the positioning must keep this limitation visible. It does, in the threats table and the related-work table.

## 2. Minor concerns
1. DES traces come from one executed run per workflow. This is harmless for parameter shift and SPSA, whose traces are deterministic, but COBYLA's variable trace is not modelled.
2. Inference is not simulated in the DES. Inference is 58–79% of the kernel's circuits, so kernel deployment time is not modelled at all.
3. The DES t_shot (averaged over M measurement settings) differs from the analytical t_shot by at most 0.79%. This is now stated.
4. Time intervals are t-intervals. Times are positive and skewed, but with 20 seeds and narrow intervals this does not matter here.
5. Implications (Sec. 8.2) are stated as scheduler guidance but not evaluated by any scheduling experiment.

## 3. Required corrections (status in v4)
| # | Correction | Status |
|---|---|---|
| B1 | Do not present the Eq. (3) vs DES gap as empirical | **Done** (Secs. 5.2, 7.1; abstract; highlights; discussion) |
| B2 | Correct the overstatement of sensitivity robustness | **Done**: C3 is strict in 33/72, fastest or tied in 69/72, within 1% in 71/72; C4 holds in 8/12 |
| B3 | State the DES idealisations | **Done**: new paragraph in Sec. 5.2 and threats table |
| B4 | Ground the systems implications in measured workload quantities | **Done**: Sec. 8.2 rewritten (batch size, sessions and workers, co-location, accounting) |
| B5 | Measured trace or calibration against real services | **Not done**: needs QPU access; the authors' decision (see unresolved_issues.md) |
| B6 | Rule-based policy experiment (scheduler using barrier structure) | **Not done**: optional extension; framed as future work |

## 4. Questions likely in peer review
- How do the assumed latencies and queueing delays compare with published measurements, such as Ravi et al.'s IBM job statistics?
- Would the session conclusion survive with sessions limited to one worker, as on real single-backend sessions?
- Why not use iQuantum or a CloudSim-based simulator? What does the custom DES capture that those do not? (The answer is barrier-synchronised traces from executed optimisers; v4 says this in related work.)
- How would contention from co-scheduled jobs change the optimal strategy?
- Can the barrier structure be exposed by real runtimes, for example as a hint to the session API?

## 5. Assessment
**Internal consistency of the systems analysis:** resolved. Claims are now within the evidence.

**Remaining weakness:** the absence of any real-infrastructure measurement is the main remaining weakness. It is disclosed throughout and is not fatal for an FGCS submission positioned as a characterisation study under explicit assumptions. Reviewers in the systems community will very likely raise it, however.

**Recommendation from this reviewer:** major revision is a likely outcome unless B5 is at least partially addressed. Minor revision is possible if the editor accepts a simulation-based characterisation.
