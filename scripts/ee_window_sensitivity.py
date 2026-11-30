"""Fit-window sensitivity of the Hough gate for the single-harmonic phase runs.

Physics first. The gate compares the westward speed of an initialised spherical
harmonic with the Hough eigenfrequency to 0.1 pp of slowing. The speed is the
slope of the unwrapped phase of the m = 2 Fourier coefficient of the 45 N
height slice. If the initial Legendre harmonic projects onto more than one
Hough mode, the phase is not a straight line: it wobbles at the beat period and
the amplitude is modulated with it. A straight-line fit over one fixed window
then has an error set by where the window cuts the beat, not by the white-noise
standard error of the slope. This script measures that error directly by
refitting over every 15-day window that starts on a whole day within the 20-day
record, and records how strongly phase and amplitude wobble.

Reads ``runs/<ID>/slices/slices_s1.h5`` and the Hough speed in
``results/ee/runs.json``; writes ``results/ee/window_sensitivity.json``.
Nothing here changes the gate or the full-window result; it only adds the
spread that the full-window verdict carries.
"""

from __future__ import annotations

import json
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "ee" / "runs.json"
OUT = ROOT / "results" / "ee" / "window_sensitivity.json"
WINDOW_DAYS = 15
STARTS_DAYS = range(0, 6)
DAY = 86400.0


def analyse(run_id: str, row: dict, gate_pp: float) -> dict:
    path = ROOT / "runs" / run_id / "slices" / "slices_s1.h5"
    with h5py.File(path, "r") as f:
        t = f["scales/sim_time"][:] * 3600.0  # solver time unit is the hour
        h = f["tasks/height_45N"][:, :, 0]
    coeff = np.fft.rfft(h, axis=1)[:, row["wavenumber_m"]]
    phase = np.unwrap(np.angle(coeff))
    amp = np.abs(coeff)
    m = row["wavenumber_m"]
    rh = row["nondivergent_c_angular_rad_s"]
    hough_slow = 100 * (row["hough_c_angular_rad_s"] / rh - 1)

    def agreement(mask):
        c = -np.polyfit(t[mask], phase[mask], 1)[0] / m
        return abs(100 * (c / rh - 1) - hough_slow)

    full = agreement(np.ones_like(t, dtype=bool))
    windows = []
    for d0 in STARTS_DAYS:
        mask = (t >= d0 * DAY - 1) & (t <= (d0 + WINDOW_DAYS) * DAY + 1)
        windows.append(agreement(mask))
    resid = phase - np.polyval(np.polyfit(t, phase, 1), t)
    return {
        "full_window_agreement_pp": full,
        "window_days": WINDOW_DAYS,
        "window_starts_days": list(STARTS_DAYS),
        "window_agreement_pp": windows,
        "window_agreement_min_pp": min(windows),
        "window_agreement_max_pp": max(windows),
        "window_gate_passes": int(sum(w <= gate_pp for w in windows)),
        "window_count": len(windows),
        "phase_residual_rms_rad": float(resid.std()),
        "amplitude_wobble_rms_pct": float(100 * (amp / amp.mean() - 1).std()),
    }


def main() -> int:
    runs = json.loads(RUNS.read_text())
    out = {"script": "scripts/ee_window_sensitivity.py", "gate_pp": runs["gate_pp"], "runs": {}}
    for run_id, row in runs["phase_runs"].items():
        if "measured_c_angular_rad_s" not in row:
            continue
        out["runs"][run_id] = analyse(run_id, row, runs["gate_pp"])
        r = out["runs"][run_id]
        print(
            f"{run_id}: full {r['full_window_agreement_pp']:.3f} pp; 15-d windows "
            f"{r['window_agreement_min_pp']:.3f}-{r['window_agreement_max_pp']:.3f} pp, "
            f"{r['window_gate_passes']}/{r['window_count']} pass; amplitude wobble "
            f"{r['amplitude_wobble_rms_pct']:.1f}%"
        )
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
