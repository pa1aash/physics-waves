"""EE evidence: the free-surface answer for the (2,4) wave over a range of mean depths.

Physics first. The slowing of a Rossby wave by the free surface depends on the
depth H only through Lamb's parameter eps = 4 Omega^2 a^2 / (g H). The model
uses H = 10 km, the equivalent depth of the atmosphere's external (barotropic)
mode. Kasahara (1976, Mon. Wea. Rev. 104, Table 1) computes that equivalent
height as 9525, 9717 and 9973 m for model tops at 18, 36 and 54 km, and quotes
an estimate of 10.6 km from the propagation of the Krakatoa pressure wave. This
script evaluates the exact (Hough) eigenvalue of the (2,4) Rossby mode at the
end points of that range (9.525 and 10.6 km), at 10 km, and at 8 and 12 km as a
wider bracket, and reports for each:

* eps;
* the Hough slowing relative to the Rossby-Haurwitz speed, in percent;
* the Rossby-Haurwitz speed as a percentage of the Hough speed, which is how far
  the beta effect alone overstates the wave's westward angular speed;
* the equivalent-barotropic (polar f^2) closed form -m / [n(n+1) + eps] as a
  percentage of the Hough speed.

Same solver and truncation (60) as ``scripts/ee_evp.py``. Writes
``results/ee/depth_range.json``. Nothing integrates in time.

Usage: ``python scripts/ee_depth_range.py``
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from src.analysis.stability_evp import EARTH
from src.solver import evp_hough

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee" / "depth_range.json"
TRUNCATION_HOUGH = 60
M, N = 2, 4
DEPTHS_M = (8000.0, 9525.0, 10000.0, 10600.0, 12000.0)
SOURCE_RANGE_M = (9525.0, 10600.0)


def lamb_parameter(depth_m: float, physical: dict = EARTH) -> float:
    return 4 * physical["Omega"] ** 2 * physical["R"] ** 2 / (physical["g"] * depth_m)


def row(depth_m: float) -> dict:
    eps = lamb_parameter(depth_m)
    rh = -M / (N * (N + 1.0))
    sigma = float(np.real(evp_hough.track_rossby_mode(M, N, eps, TRUNCATION_HOUGH)))
    eb = -M / (N * (N + 1.0) + eps)
    return {
        "H_m": depth_m,
        "eps": eps,
        "sigma_hough": sigma,
        "hough_slowing_pct": 100 * (sigma / rh - 1.0),
        "rh_over_hough_pct": 100 * rh / sigma,
        "eqbaro_over_hough_pct": 100 * eb / sigma,
    }


def main() -> int:
    start = time.time()
    rows = [row(h) for h in DEPTHS_M]
    payload = {
        "script": "scripts/ee_depth_range.py",
        "m": M,
        "n": N,
        "truncation": TRUNCATION_HOUGH,
        "source_range_m": list(SOURCE_RANGE_M),
        "rows": rows,
        "wall_seconds": round(time.time() - start, 1),
    }
    OUT.write_text(json.dumps(payload, indent=1) + "\n")
    for r in rows:
        print(
            f"H={r['H_m']:7.0f} eps={r['eps']:.4f} slowing={r['hough_slowing_pct']:.3f}% "
            f"RH/Hough={r['rh_over_hough_pct']:.2f}% EB/Hough={r['eqbaro_over_hough_pct']:.2f}%"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
