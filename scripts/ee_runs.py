"""EE evidence, Stage 2b: what the time integrations say, beside their eigenvalue predictions.

Physics first. Two tests of the beta effect, one per regime.

* **Waves.** Each single-harmonic run is a Rossby-Haurwitz mode released into a
  resting atmosphere with a free surface. Its measured angular phase speed is set
  beside the rigid-lid Rossby-Haurwitz value ``-2 Omega / [n(n+1)]`` and the
  divergent Hough eigenvalue at the run's own Lamb parameter
  (``src/analysis/hough.py``). The gate is the Session L6 regression tolerance:
  measured and Hough slowings agree to within ``GATE_PP = 0.1`` percentage
  points, with no aliasing risk.
* **Instability.** The Galewsky jet run I-00 (reused as is: it *is* the Galewsky
  L1 run) is decomposed by zonal wavenumber, and the eddy enstrophy of each
  ``m`` is fitted for ``exp(2 sigma t)`` with ``fit_growth_rate``, beside the
  nondivergent modal rate of the same jet. The nondivergent rate is expected to be
  higher (``docs/EE_SCOPE.md``, L1); the test is whether the *fastest* ``m`` agrees.

Writes ``results/ee/runs.json``. Usage: ``python scripts/ee_runs.py``.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from src.analysis.extract_hovmoller import extract_hovmoller
from src.analysis.fit_growth_rate import fit_growth_rate, window_sensitivity
from src.analysis.fit_phase_speed import zonal_coefficients
from src.analysis.hough import compare_run
from src.analysis.stability_evp import EARTH, _profile_for
from src.diagnostics.slices import load_provenance, read_handler
from src.solver.evp_stability import resolved_growth_rate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee" / "runs.json"
DAY = 86400.0

PHASE_RUNS = ("P-17", "P-10", "P-02", "P-04", "P-06", "P-09", "P-11")
# The same configurations started from the Hough eigenvector instead of the
# Legendre harmonic (``initial_mode: hough``); see scripts/ee_hough_projection.py.
HOUGH_START_RUNS = ("P-02-H", "P-04-H", "P-09-H", "P-10-H", "P-11-H")
GATE_PP = 0.1
LATITUDE = 45.0
# The window Session L5 fitted I-00 over, after the seeded bump has been shed and
# before saturation; ``auto_window`` and trimmed windows are reported beside it.
I00_WINDOW_DAYS = (2.25, 5.25)
I00_ORDERS = (4, 5, 6, 7, 8)


def phase_run(run_id: str) -> dict:
    prov = load_provenance(run_id)
    comparison = compare_run(run_id, latitude_deg=LATITUDE)
    diagram = extract_hovmoller(run_id, LATITUDE, field="height")
    coef = zonal_coefficients(diagram.values)
    amp = np.abs(coef[:, comparison.wavenumber_m])
    raw = json.loads((ROOT / "runs" / run_id / "provenance.json").read_text())
    out = comparison.as_dict()
    # Diagnostic only, not part of the gate: the same fit on a second circle. A
    # single Hough mode has one angular speed at every latitude; a measured speed
    # that changes with latitude means the initial harmonic excited more than one.
    second = compare_run(run_id, latitude_deg=30.0)
    out["diagnostic_30N"] = {
        "agreement_percentage_points": second.agreement_percentage_points,
        "measured_vs_nondivergent": second.measured_vs_nondivergent,
        "aliasing_risk": second.aliasing_risk,
    }
    out.update(
        {
            "omega_s": float(prov.config["physical"]["Omega"]),
            "initial_mode": (prov.config.get("initial_condition_params") or {}).get(
                "initial_mode", "legendre"
            ),
            "resolution": prov.config["resolution"],
            "fit_window_s": [float(diagram.time_s[0]), float(diagram.time_s[-1])],
            "fit_source": diagram.source if hasattr(diagram, "source") else "slice",
            "amplitude_change": float(amp[-1] / amp[0] - 1.0),
            "wall_seconds": raw["outcome"]["wall_seconds"],
            "cadence_floor_applied": raw.get("cadence_floor_applied", []),
            "gate_pass": bool(
                comparison.agreement_percentage_points <= GATE_PP
                and comparison.aliasing_risk == "none"
                and comparison.mode_present
            ),
        }
    )
    return out


def eddy_enstrophy_by_order(run_id: str):
    out = read_handler(run_id, "snapshots", tasks=["vorticity"])
    zeta = out.tasks["vorticity"]  # (time, lon, colatitude)
    weights = np.sin(out.colatitude_rad)
    coef = np.fft.rfft(zeta, axis=1) / zeta.shape[1]
    power = (np.abs(coef) ** 2 * weights[None, None, :]).sum(axis=2) / weights.sum()
    return out.time_s, power  # (time, m)


def galewsky() -> dict:
    time_s, power = eddy_enstrophy_by_order("I-00")
    profile = _profile_for(1.0)
    w0, w1 = (d * DAY for d in I00_WINDOW_DAYS)
    rows = []
    for m in I00_ORDERS:
        series = power[:, m]
        fixed = fit_growth_rate(time_s, series, quantity="enstrophy", window=(w0, w1))
        auto = fit_growth_rate(time_s, series, quantity="enstrophy", auto_window=True)
        mask = (time_s >= w0) & (time_s <= w1)
        spread = window_sensitivity(time_s[mask], series[mask], quantity="enstrophy")
        evp = resolved_growth_rate(m, profile, EARTH["R"], EARTH["Omega"], (240, 480))
        rows.append(
            {
                "m": m,
                "sigma_fit_s": fixed.growth_rate_s,
                "sigma_fit_stderr_s": fixed.growth_rate_stderr_s,
                "fit_window_s": [fixed.window_start_s, fixed.window_end_s],
                "r_squared": fixed.r_squared,
                "window_sensitivity": spread,
                "sigma_auto_s": auto.growth_rate_s,
                "auto_window_s": [auto.window_start_s, auto.window_end_s],
                "share_of_eddy_enstrophy_day5": float(
                    power[np.argmin(np.abs(time_s - 5 * DAY)), m]
                    / power[np.argmin(np.abs(time_s - 5 * DAY)), 1:].sum()
                ),
                "sigma_evp_nondivergent_s": evp.get("growth_rate_s"),
                "evp_resolved": bool(evp.get("resolved")),
            }
        )
    evp_all = []
    for m in range(1, 13):
        e = resolved_growth_rate(m, profile, EARTH["R"], EARTH["Omega"], (240, 480))
        evp_all.append(
            {"m": m, "sigma_s": e.get("growth_rate_s"), "resolved": bool(e.get("resolved"))}
        )
    raw = json.loads((ROOT / "runs" / "I-00" / "provenance.json").read_text())
    return {
        "run_id": "I-00",
        "resolution": raw["config"]["resolution"],
        "wall_seconds": raw["outcome"]["wall_seconds"],
        "quantity": "eddy enstrophy per zonal order, cos-weighted, exp(2 sigma t)",
        "rows": rows,
        "evp_by_m": evp_all,
        "evp_truncation": [240, 480],
    }


def main() -> int:
    start = time.time()
    payload = {
        "script": "scripts/ee_runs.py",
        "gate_pp": GATE_PP,
        "latitude_deg": LATITUDE,
        "phase_runs": {},
    }
    for run_id in PHASE_RUNS + HOUGH_START_RUNS:
        if not (ROOT / "runs" / run_id / "provenance.json").exists():
            payload["phase_runs"][run_id] = {"status": "not run"}
            continue
        payload["phase_runs"][run_id] = phase_run(run_id)
    payload["galewsky"] = galewsky()
    payload["wall_seconds"] = round(time.time() - start, 2)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1, default=float) + "\n")
    keys = ("measured_vs_nondivergent", "hough_vs_nondivergent", "agreement_percentage_points")
    for run_id, row in payload["phase_runs"].items():
        if "measured_c_angular_rad_s" in row:
            print(run_id, {k: round(row[k], 5) for k in keys}, "gate", row["gate_pass"])
    for row in payload["galewsky"]["rows"]:
        print("I-00 m", row["m"], row["sigma_fit_s"], row["sigma_evp_nondivergent_s"])
    print(f"{payload['wall_seconds']} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
