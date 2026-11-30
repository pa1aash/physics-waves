"""EE evidence, Stage 3: the reanalysis test of westward Rossby propagation.

Physics first. The question is whether the beta effect's signature, a branch of
the 500 hPa height spectrum that moves **west relative to the air**, can be
separated from the eastward-advected pattern once the zonal-mean wind is removed
(``c_ground = u_bar + c_intrinsic``). The criterion and the frame change are in
``src/analysis/process_reanalysis.py``; this script only loops over datasets,
winters, levels, latitudes and correction winds, and writes
``results/ee/reanalysis.json``.

Baseline: 500 hPa, 50 N, zonal-mean correction wind, m = 4-6, ERA5 and NCEP,
DJF 2013/14 and 2015/16. Sensitivities: latitude 40/50/60 N; correction wind
zonal-mean vs +/-10 deg band-mean; 250 hPa (NCEP only: ERA5 daily height is
held at 500 hPa only).

Usage: ``python scripts/ee_reanalysis.py``
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from src.analysis import process_reanalysis as pr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee" / "reanalysis.json"


HOUGH = ROOT / "results" / "ee" / "hough_dispersion.json"


def predicted_speeds() -> dict:
    """Hough angular phase speed of the gravest mid-latitude mode (m, m + 1)."""
    rows = json.loads(HOUGH.read_text())["rows"]
    table = {(r["m"], r["n"]): r["c_ang_hough_rad_s"] for r in rows}
    return {m: table[(m, m + 1)] for m in pr.WAVENUMBERS}


def one_case(dataset, season, level, latitude, wind_mode):
    time_s, _, z = pr.load_height(dataset, season, level, latitude)
    ubar = pr.zonal_mean_wind(dataset, season, level, latitude, wind_mode)
    branches = pr.analyse(z, time_s, ubar, latitude, predicted=predicted_speeds())
    return {
        "dataset": dataset,
        "season": season,
        "level_hPa": level,
        "latitude": latitude,
        "wind_mode": wind_mode,
        "ubar_m_s": ubar,
        "n_days": int(time_s.size),
        "z_mean_m": float(np.mean(z)),
        "branches": {str(m): b.as_dict() for m, b in branches.items()},
    }


def main() -> int:
    start = time.time()
    cases = []
    for dataset in ("era5", "ncep"):
        for season in pr.SEASONS:
            for latitude in (40.0, 50.0, 60.0):
                for wind_mode in ("zonal", "band"):
                    cases.append(one_case(dataset, season, 500, latitude, wind_mode))
    for season in pr.SEASONS:
        cases.append(one_case("ncep", season, 250, 50.0, "zonal"))
    payload = {
        "script": "scripts/ee_reanalysis.py",
        "criterion": {
            "confidence": pr.CONFIDENCE,
            "min_frequency_bins": pr.MIN_FREQUENCY_BINS,
            "agreement_bins": pr.AGREEMENT_BINS,
            "wavenumbers": list(pr.WAVENUMBERS),
            "ground_mean_removed_before_shift": True,
            "target_half_width_bins": pr.TARGET_HALF_WIDTH_BINS,
            "target_mode": "Hough (m, m + 1)",
        },
        "cases": cases,
        "wall_seconds": round(time.time() - start, 2),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1, default=float) + "\n")
    print(f"{len(cases)} cases, {payload['wall_seconds']} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
