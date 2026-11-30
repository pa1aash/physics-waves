"""EE evidence: false-positive rate of the targeted reanalysis test on noise.

Physics first. The targeted test in ``src/analysis/process_reanalysis.py`` asks
whether the westward moving-frame power is above the 95 % threshold within a few
frequency bins of the speed the Hough eigenvalue predicts for the gravest
mid-latitude mode ``(m, m + 1)``. A detection rule is only worth its declared
bound if pure noise trips it no more often than that bound. This script measures
the rate on white noise and on red noise (lag-one autocorrelation 0.7 in time,
which is close to that of daily 500 hPa height anomalies), with the same record
shape as the reanalysis (90 daily maps, 144 longitudes), the same frame shift
(15 m/s at 50 N) and the real Hough predictions, and writes
``results/ee/target_noise.json``. Seeded, so the numbers are reproducible.

Usage: ``python scripts/ee_target_noise.py [--trials 1000]``
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from src.analysis import process_reanalysis as pr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee" / "target_noise.json"
HOUGH = ROOT / "results" / "ee" / "hough_dispersion.json"
SEED = 20261130
UBAR, LAT, DAYS, NLON = 15.0, 50.0, 90, 144


def predicted_speeds() -> dict:
    rows = json.loads(HOUGH.read_text())["rows"]
    table = {(r["m"], r["n"]): r["c_ang_hough_rad_s"] for r in rows}
    return {m: table[(m, m + 1)] for m in pr.WAVENUMBERS}


def red_noise(rng, rho: float) -> np.ndarray:
    x = rng.normal(size=(DAYS, NLON))
    for j in range(1, DAYS):
        x[j] = rho * x[j - 1] + np.sqrt(1 - rho**2) * x[j]
    return x


def false_positive_rate(trials: int, rho: float, seed: int, predicted: dict) -> dict:
    rng = np.random.default_rng(seed)
    t = np.arange(DAYS) * pr.DAY
    hits = 0
    for _ in range(trials):
        res = pr.analyse(red_noise(rng, rho), t, UBAR, LAT, predicted=predicted)
        hits += sum(b.target_detected for b in res.values())
    tests = trials * len(pr.WAVENUMBERS)
    p = hits / tests
    return {
        "lag1": rho,
        "records": trials,
        "tests": tests,
        "detections": hits,
        "rate_pct": 100 * p,
        "binomial_se_pct": 100 * float(np.sqrt(p * (1 - p) / tests)),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=1000)
    args = ap.parse_args()
    start = time.time()
    pred = predicted_speeds()
    payload = {
        "script": "scripts/ee_target_noise.py",
        "seed": SEED,
        "record": {"days": DAYS, "longitudes": NLON, "ubar_m_s": UBAR, "latitude": LAT},
        "predicted_c_ang_rad_s": {str(m): v for m, v in pred.items()},
        "declared_bound_pct": 100 * (1 - pr.CONFIDENCE),
        "white": false_positive_rate(args.trials, 0.0, SEED, pred),
        "red": false_positive_rate(args.trials, 0.7, SEED + 1, pred),
    }
    payload["wall_seconds"] = round(time.time() - start, 2)
    OUT.write_text(json.dumps(payload, indent=1) + "\n")
    print(json.dumps({k: payload[k] for k in ("white", "red")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
