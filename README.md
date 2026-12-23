# Karaj–Tehran Traffic Simulation
Educational microscopic stochastic freeway model. Reference implementation, not a calibrated engineering tool.

## Setup
Python 3.11 recommended. Create a virtual environment and install dependencies:
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```
## Reproduce a short run and report
```sh
python main.py --hours 0.0166666667 --warmup-min 0 --output outputs/report-pilot
python -m experiments.report_results --run outputs/report-pilot
cd report
pdflatex main.tex
pdflatex main.tex
```
LaTeX requires a local TeX installation. The pilot is not a scientific result.

## Experiments
Run `python -m experiments.validate_engine` for verification. See `python -m experiments.calibrate --help`, `python -m experiments.scenarios --help`, and `python -m experiments.grid_search --help` for experiment options. Use fresh output directories. Full protocol: 12 hours, 30 minutes warm-up, at least 10 calibration and 20 grid replications per combination. Benchmark first: the reference engine is not yet suitable for thousands of full runs. Do not treat pilot output as calibrated or optimal.

## Layout
`config/` contains geometry, demand and safety assumptions; `src/` contains model modules; `experiments/` contains experiment drivers; `tests/` contains verification; `docs/` contains model notes; `report/` contains LaTeX and generated evidence. Raw CSV/JSON outputs should be retained separately with seeds and settings.

## Status
Full calibration, sensitivity experiments, grid search, independent confirmation, segment-specific speed limits and further performance work are pending. See `docs/delivery.md` for the submission checklist.
