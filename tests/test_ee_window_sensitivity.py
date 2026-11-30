"""Unit tests for ``scripts/ee_window_sensitivity.py`` on synthetic slices.

A pure travelling wave has a phase exactly linear in time, so every fit window
must return the same speed and, when that speed is the Hough speed, zero
agreement error in every window. A second mode of a different speed makes the
phase wobble at the beat period: the window results must then spread and the
amplitude must wobble, which is the signature the script exists to measure.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import h5py
import numpy as np
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ee_window_sensitivity.py"
DAY = 86400.0
M = 2
RH = -1.2e-5  # rad/s, nondivergent angular speed
HOUGH = 0.85 * RH


@pytest.fixture()
def module(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("ee_window_sensitivity", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    return mod


def write_run(root: Path, run_id: str, second_amplitude: float, second_speed: float) -> None:
    t_h = np.arange(0, 20 * 24 + 1, 1.0)  # hourly, 20 days, solver time unit = hour
    t = t_h * 3600.0
    lon = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    h = np.cos(M * (lon[None, :] - HOUGH * t[:, None]))
    h += second_amplitude * np.cos(M * (lon[None, :] - second_speed * t[:, None]))
    path = root / "runs" / run_id / "slices"
    path.mkdir(parents=True)
    with h5py.File(path / "slices_s1.h5", "w") as f:
        f["scales/sim_time"] = t_h
        f["tasks/height_45N"] = h[:, :, None]


def row() -> dict:
    return {
        "wavenumber_m": M,
        "nondivergent_c_angular_rad_s": RH,
        "hough_c_angular_rad_s": HOUGH,
    }


def test_single_mode_agrees_in_every_window(module, tmp_path):
    write_run(tmp_path, "X", 0.0, 0.0)
    out = module.analyse("X", row(), 0.1)
    assert out["full_window_agreement_pp"] < 1e-6
    assert max(out["window_agreement_pp"]) < 1e-6
    assert out["window_gate_passes"] == out["window_count"] == 6
    assert out["phase_residual_rms_rad"] < 1e-8
    assert out["amplitude_wobble_rms_pct"] < 1e-6


def test_second_mode_spreads_windows_and_wobbles_amplitude(module, tmp_path):
    write_run(tmp_path, "Y", 0.15, 0.5 * RH)  # beat period = 2 pi / (M |dc|) ~ 6 d
    out = module.analyse("Y", row(), 0.1)
    w = out["window_agreement_pp"]
    assert max(w) - min(w) > 0.05
    assert out["phase_residual_rms_rad"] > 0.01
    # |1 + a e^{i theta}| wobbles with rms close to a / sqrt(2)
    assert out["amplitude_wobble_rms_pct"] == pytest.approx(100 * 0.15 / np.sqrt(2), rel=0.2)
    assert out["window_starts_days"] == list(range(6))
