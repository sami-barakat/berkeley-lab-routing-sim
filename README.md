# Berkeley Lab Routing Simulation

Discrete-event simulation of routing diagnostic-test orders across the UC Berkeley lab network (UHS Tang Center + four real Berkeley-area partner labs). Built for IEOR 156 — Service Operations, Spring 2026.

The simulation compares three routing policies on mean turnaround time, p95 turnaround, queue wait, and urgent-test SLA compliance.

## Policies

| | Description |
|---|---|
| **A — Baseline** | Send every student to Tang Center. |
| **B — Threshold** | Spill to the nearest partner lab when Tang's queue exceeds τ. |
| **C — Index** | For each student pick the lab `L*` minimizing `T(z,L) + Wₗ(t) + 1/μₗ + R(L,k)`, subject to eligibility, supply, hours, and a 24h cap for urgent orders. |

## Headline result (200 weekdays, ~196k orders)

| Policy | Mean TAT | p95 TAT | Mean wait | Urgent ≤24h SLA |
|---|---|---|---|---|
| A baseline | 27.7 h | 75.0 h | 165 min | 33% |
| B threshold | 26.3 h | 72.3 h | 65 min | 32% |
| **C index** | **18.8 h** | **37.1 h** | **56 min** | **40%** |

Policy C cuts mean turnaround by 32% and the 95th-percentile tail by 51%, mostly by routing microbiology orders to Quest and endocrine orders to Sutter where the result-delay term `R(L,k)` dominates.

## Files

- `config.py` — labs, zones, travel matrix, demand profile, test-type result-delay table `R(L,k)`, inventory, simulation horizon
- `policies.py` — three routing policies + Erlang-C wait predictor + eligibility filter
- `simulation.py` — SimPy discrete-event simulator (Tang + 4 partner labs as M/M/c queues with background non-UCB traffic)
- `run.py` — entrypoint: runs all three policies, writes `results.csv` / `summary.csv`, generates plots
- `summary.csv`, `results.csv` — output from a 200-day run
- `plot_*.png` — comparison figures

## Run it

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py [n_days]   # default 200
```

Tune anything in `config.py` (demand profile, inventory levels, background load, threshold τ, R-table) and rerun.

## Team

Sami Barakat · Malak Dahbour · Harry Sharma · Anahan Baptist
