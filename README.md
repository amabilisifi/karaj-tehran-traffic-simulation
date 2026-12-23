# Karaj–Tehran Traffic Simulation
Educational microscopic stochastic freeway model; not a calibrated engineering tool.

## Setup and verification
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m experiments.audit_results
```
The final audit passed 43 tests and checked 117 archived runs for conservation and unique scenario/seed keys.

## Reproduce the experiments
Use fresh output directories to preserve the archived evidence.
```sh
python main.py --hours 0.033333333333 --warmup-min 0 --seed 42 --output outputs/pilot
python -m experiments.reduced_grid --seconds 300 --reps 3 --workers 2 --output outputs/reduced-grid
python -m experiments.final_validation --seconds 600 --reps 3 --workers 2 --output outputs/validation-final
```
For interrupted experiments, repeat the same command with `--resume`. See each module's `--help` for options. Archived results are in `results/reduced-grid` and `results/validation-final`; do not overwrite them. The 81 screening runs and 36 validation runs total 12.75 simulated hours, not a single continuous run.

## Report
```sh
python -m experiments.audit_results
cd report
pdflatex main.tex
pdflatex main.tex
```
The compiled report is `report/main.pdf`. The audit script regenerates the grid table and heatmap from archived raw results; other report figures are retained evidence.

## Layout and limitations
`src/`: model; `config/`: assumptions; `experiments/`: drivers; `tests/`: verification; `docs/`: technical notes; `results/`: raw data and summaries; `report/`: LaTeX and figures.
Full 12-hour calibration (at least 10 replications), coarse grid (280 policies, at least 20 replications each), refinement, segment-specific limits and safety certification remain incomplete. Sigma 0.15 is provisional. No final feasible optimum has been established. Short empty-start experiments are exploratory. See `docs/delivery.md` and the report.
