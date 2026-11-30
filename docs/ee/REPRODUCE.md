# Reproducing the EE evidence pack

One page. Every command runs from the repository root on the Mac reference
environment (`docs/COMPUTE.md`, "Mac reference environment"), on one MPI rank.
Wall times are those measured on 2026-11-30 and are recorded in
`results/ledger.json` (`run.*.wall_s`) and `docs/COMPUTE.md`.

## 0. Environment

```bash
conda activate pw            # or: export PATH=<conda>/envs/pw/bin:$PATH
source scripts/env.sh        # single-threaded BLAS/FFTW, PYTHONPATH=repo root
```

The reanalysis files (`data/external/*.nc`) are gitignored. Fetch them with
`make data-ncep YEARS="2013 2014 2015 2016"` and `make data-era5` (ERA5 needs CDS
credentials; see `docs/SETUP_CHECKLIST.md`), then check
`sha256sum -c data/external/checksums.sha256`.

## 1. Eigenvalue problems (about 5 minutes)

```bash
python scripts/ee_evp.py     # -> results/ee/hough_dispersion.json, eps_sweep.json, shear_ladder.json
```

## 2. Time integrations (about 6–8 minutes each, serial)

Reused as is: `V-02`, `P-17`, `I-00` (their `runs/<ID>/provenance.json` are
tracked; the HDF5 output is not). To regenerate them, or to run the new ones:

```bash
python -m src.solver.harness configs/phase_speed/P-10.yaml   # Omega_0, n = 4
python -m src.solver.harness configs/phase_speed/P-02.yaml   # n = 3 (gate failed; see READY_S2.md)
python -m src.solver.harness configs/phase_speed/P-04.yaml   # n = 5 (diagnostic only)
python -m src.solver.harness configs/phase_speed/P-09.yaml   # 0.5 Omega_0
python -m src.solver.harness configs/phase_speed/P-11.yaml   # 2 Omega_0
# Hough-eigenvector starts (initial_mode: hough), ~6 min each; run at most two at once
python -m src.solver.harness configs/phase_speed/P-02-H.yaml
python -m src.solver.harness configs/phase_speed/P-04-H.yaml
python -m src.solver.harness configs/phase_speed/P-09-H.yaml
python -m src.solver.harness configs/phase_speed/P-10-H.yaml
python -m src.solver.harness configs/phase_speed/P-11-H.yaml
python -m scripts.ee_hough_projection    # -> results/ee/hough_projection.json
```

The harness applies the Nyquist cadence floor before attaching outputs and
records what it changed in `provenance.json` (`cadence_floor_applied`). A
completed run ID refuses to run again; pass `--force` only for a known-bad record.

## 2b. Jet onset with beta varied, and the wave answer against depth

```bash
python scripts/ee_jet_beta.py --factor 0.5   # rotation rate x 0.5 (about 5 min) -> results/ee/jet_beta.json
python scripts/ee_jet_beta.py --factor 2     # rotation rate x 2 (under 10 min), merged into the same file
python scripts/ee_depth_range.py             # (2,4) Hough eigenvalue for H = 8-12 km -> results/ee/depth_range.json
```

## 3. Run analysis and reanalysis

```bash
python scripts/ee_runs.py         # -> results/ee/runs.json (Hough comparison, I-00 growth fits)
python scripts/ee_reanalysis.py   # -> results/ee/reanalysis.json (about 10 s)
```

## 4. Ledger, figures, trace

```bash
python -m src.analysis.aggregate_results   # -> results/ledger.json
python src/figures/ee_figures.py           # -> figures/ee/EE1 ... EE6 (.pdf, .png, .pdf.json)
python scripts/ledger_trace.py             # every number in docs/ee/ resolves to the ledger
python scripts/ledger_trace.py --self-test # the trace check catches fabricated errors
```

## 5. Verification

```bash
python -m pytest tests/ -q   # full suite
make audit                   # repository compliance audit
make verify                  # audit + tests + Phase-0 gate
```
