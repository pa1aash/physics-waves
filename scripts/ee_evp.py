"""EE evidence, Stage 2a: the eigenvalue results the essay quotes, recomputed in one place.

Physics first. Every number this script writes is a statement about the beta
effect. The Rossby-Haurwitz relation ``c_ang = -2 Omega / [n(n+1)]`` is the beta
effect on a sphere with a rigid lid; the Hough eigenfrequency is the same wave
once the free surface is allowed to move, which slows it by an amount set by
Lamb's parameter ``eps = 4 Omega^2 R^2 / (g H)``; and the shear-ladder sweep finds
where a zonal jet's curvature first overturns ``beta`` in the potential-vorticity
gradient (Rayleigh-Kuo) and where a mode actually begins to grow.

Nothing here integrates in time. Three products, all small JSON tables:

* ``results/ee/hough_dispersion.json`` -- Hough vs Rossby-Haurwitz for
  ``m = 1..6``, ``n = m..12`` at Earth's ``eps = 8.8044`` (truncation 60);
* ``results/ee/eps_sweep.json`` -- the fractional slowing of ``(m=2, n=4)`` for
  25 log-spaced ``eps`` in ``[0.05, 20]``;
* ``results/ee/shear_ladder.json`` -- Rayleigh-Kuo, Ripa and the resolved modal
  growth rate across ``S in [0.03, 1.0]``, refined around 0.073 and 0.158, at
  truncation 240/480, plus the bisected thresholds.

Growth rates are **nondivergent modal** rates (``docs/EE_SCOPE.md``): they are an
upper indication, biased high relative to the divergent jet, and are reported as
such.

Usage: ``python scripts/ee_evp.py [--only hough|eps|ladder]``
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from src.analysis.stability_evp import (
    EARTH,
    REPORTING_TRUNCATION,
    evaluate_shear,
    locate_thresholds,
)
from src.solver import evp_hough

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee"
EPS_EARTH = 8.8044
TRUNCATION_HOUGH = 60


def _rh(m: int, n: int) -> float:
    """Nondimensional Rossby-Haurwitz frequency, units of 2 Omega."""
    return -m / (n * (n + 1.0))


def hough_table() -> dict:
    rows = []
    for m in range(1, 7):
        for n in range(m, 13):
            sigma = evp_hough.track_rossby_mode(m, n, EPS_EARTH, TRUNCATION_HOUGH)
            nd = _rh(m, n)
            rows.append(
                {
                    "m": m,
                    "n": n,
                    "sectoral": n == m,
                    "sigma_rh": nd,
                    "sigma_hough": float(np.real(sigma)),
                    "sigma_hough_imag": float(np.imag(sigma)),
                    "fractional_slowing": float(np.real(sigma)) / nd - 1.0,
                    "c_ang_rh_rad_s": evp_hough.angular_phase_speed(nd, m, EARTH["Omega"]),
                    "c_ang_hough_rad_s": evp_hough.angular_phase_speed(sigma, m, EARTH["Omega"]),
                }
            )
    return {
        "eps": EPS_EARTH,
        "truncation": TRUNCATION_HOUGH,
        "Omega": EARTH["Omega"],
        "note": "sigma in units of 2 Omega; c_ang = 2 Omega sigma / m, negative westward",
        "rows": rows,
    }


def eps_sweep(m: int = 2, n: int = 4) -> dict:
    eps_values = np.geomspace(0.05, 20.0, 25)
    rows = []
    for eps in eps_values:
        sigma = evp_hough.track_rossby_mode(m, n, float(eps), TRUNCATION_HOUGH)
        rows.append(
            {
                "eps": float(eps),
                "sigma_hough": float(np.real(sigma)),
                "fractional_slowing": float(np.real(sigma)) / _rh(m, n) - 1.0,
                # The equivalent-barotropic closed form, -m / [n(n+1) + eps], is the
                # textbook estimate of the same slowing; carried as a reference curve.
                "equivalent_barotropic_slowing": (-m / (n * (n + 1.0) + eps)) / _rh(m, n) - 1.0,
            }
        )
    return {"m": m, "n": n, "truncation": TRUNCATION_HOUGH, "rows": rows}


def shear_ladder() -> dict:
    coarse = list(np.round(np.geomspace(0.03, 1.0, 16), 4))
    fine_rk = list(np.round(np.linspace(0.06, 0.09, 7), 4))
    fine_onset = list(np.round(np.linspace(0.14, 0.18, 9), 4))
    values = sorted(set(float(s) for s in coarse + fine_rk + fine_onset))
    rows = [evaluate_shear(s).as_dict() for s in values]
    thresholds = locate_thresholds(tolerance=0.005).as_dict()
    thresholds["growth_onset_bracket"] = list(thresholds["growth_onset_bracket"])
    thresholds["truncation"] = list(thresholds["truncation"])
    return {
        "truncation": list(REPORTING_TRUNCATION),
        "physical": EARTH,
        "status": "nondivergent modal growth rates",
        "rows": rows,
        "thresholds": thresholds,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", choices=["hough", "eps", "ladder"])
    args = parser.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = {
        "hough": ("hough_dispersion.json", hough_table),
        "eps": ("eps_sweep.json", eps_sweep),
        "ladder": ("shear_ladder.json", shear_ladder),
    }
    for key, (name, fn) in jobs.items():
        if args.only and key != args.only:
            continue
        start = time.time()
        payload = fn()
        payload["wall_seconds"] = round(time.time() - start, 2)
        payload["script"] = "scripts/ee_evp.py"
        (OUT / name).write_text(json.dumps(payload, indent=1, default=float) + "\n")
        print(f"{name}: {payload['wall_seconds']} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
