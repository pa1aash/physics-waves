"""EE evidence: time-step and hyperdiffusion sensitivity of the (2,4) Hough-start speed.

Physics first. The (2,4) wave started as a Hough mode at Earth's rotation rate
(P-10-H) agrees with the Hough eigenvalue to a few times 1e-4 percentage points of
slowing, but that residual is many fit standard errors. Two numerical choices
could produce it: the RK222 time step (600 s) and the fourth-order hyperdiffusion
coefficient. This script compares P-10-H with P-10-H-DT2 (half the time step) and
P-10-H-NU2 (half the coefficient), fitting the phase of the m = 2 Fourier
coefficient of the 45 N height slice with the same fitter as the main analysis
(``fit_phase_speed``), over the same 20-day record, so the runs are compared like
for like.

Reads ``runs/<ID>/slices`` and ``results/ee/runs.json`` (Rossby-Haurwitz and
Hough speeds of P-10-H, which share their physics with both variants); writes
``results/ee/numerics_sensitivity.json``.

Usage: ``python scripts/ee_numerics_sensitivity.py``
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.analysis.extract_hovmoller import extract_hovmoller
from src.analysis.fit_phase_speed import fit_phase_speed

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "ee" / "runs.json"
OUT = ROOT / "results" / "ee" / "numerics_sensitivity.json"
DAY = 86400.0
BASE = "P-10-H"
VARIANTS = {"P-10-H-DT2": "half time step", "P-10-H-NU2": "half hyperdiffusion"}
LATITUDE = 45.0
M = 2
R = 6371220.0


def fit(run_id: str, days: float, rh: float, hough: float) -> dict:
    d = extract_hovmoller(run_id, LATITUDE, field="height")
    keep = d.time_s <= days * DAY + 1.0
    if d.time_s[-1] < days * DAY - 3600.0:
        raise ValueError(f"{run_id} is shorter than {days} days")
    f = fit_phase_speed(
        np.asarray(d.values)[keep],
        np.asarray(d.time_s)[keep],
        wavenumber=M,
        latitude_rad=d.latitude_rad,
        radius_m=R,
        expected_c_angular=rh,
    )
    slowing = 100 * (f.c_angular_rad_s / rh - 1)
    hough_slowing = 100 * (hough / rh - 1)
    return {
        "c_ang_rad_s": f.c_angular_rad_s,
        "c_ang_stderr_rad_s": f.c_angular_stderr_rad_s,
        "slowing_pct": slowing,
        "residual_pp": slowing - hough_slowing,  # signed: measured minus Hough
        "residual_over_se": (f.c_angular_rad_s - hough) / f.c_angular_stderr_rad_s,
    }


def main() -> int:
    row = json.loads(RUNS.read_text())["phase_runs"][BASE]
    rh, hough = row["nondivergent_c_angular_rad_s"], row["hough_c_angular_rad_s"]
    out = {"script": "scripts/ee_numerics_sensitivity.py", "base": BASE, "windows": {}}
    for days, runs in ((20, [BASE, *VARIANTS]),):
        w = {r: fit(r, days, rh, hough) for r in runs}
        for r in runs[1:]:
            w[r]["change_c_ang_pct"] = 100 * (w[r]["c_ang_rad_s"] / w[BASE]["c_ang_rad_s"] - 1)
            w[r]["change_residual_pp"] = w[r]["residual_pp"] - w[BASE]["residual_pp"]
            w[r]["change_over_base_se"] = (w[r]["c_ang_rad_s"] - w[BASE]["c_ang_rad_s"]) / w[BASE][
                "c_ang_stderr_rad_s"
            ]
            w[r]["label"] = VARIANTS[r]
        out["windows"][f"{days}d"] = w
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    for k, w in out["windows"].items():
        for r, v in w.items():
            extra = (
                f" change {v['change_c_ang_pct']:+.2e} % / {v['change_residual_pp']:+.2e} pp"
                if "label" in v
                else ""
            )
            print(
                f"{k} {r}: residual {v['residual_pp']:+.2e} pp"
                f" ({v['residual_over_se']:+.1f} SE){extra}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
