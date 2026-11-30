"""The Nyquist floor is applied on the run path, not only in the sweep planner.

Physics first. A single Rossby-Haurwitz mode of degree ``n`` and order ``m``
advances its phase by ``m |c_ang| dt`` per output sample, with
``c_ang = -2 Omega / [n(n+1)]``. Above ``pi`` per sample the fitted phase speed
is an alias, possibly of the wrong sign — for this project, the difference
between confirming the beta effect and refuting it. ``src/solver/cadence.py``
computes the floor ``dt_safe = 0.5 pi n(n+1) / (2 m Omega)``; Session L7a found
nothing applied it when a config was run directly. ``harness.apply_cadence_floor``
now does, before any output handler is attached.
"""

from __future__ import annotations

import copy
import math

import pytest

from src.solver.cadence import nyquist_safe_cadence, phase_step_rad
from src.solver.harness import apply_cadence_floor, load_config


def _config(path):
    return copy.deepcopy(load_config(path))


def test_floor_tightens_an_aliasing_snapshot_cadence_and_records_it():
    # P-02 (n = 3, m = 2, Earth rate): the shared 86 400 s snapshot cadence
    # exceeds the floor of 0.5 pi * 12 / (4 Omega) = 64 624 s.
    config = _config("configs/phase_speed/P-02.yaml")
    floor = nyquist_safe_cadence(3, 2, config["physical"]["Omega"])
    assert floor == pytest.approx(0.5 * math.pi * 12 / (4 * 7.292e-05), rel=1e-12)
    applied = apply_cadence_floor(config)
    assert [a["output"] for a in applied] == ["snapshot_cadence"]
    assert applied[0]["stated_s"] == 86400.0
    assert config["outputs"]["snapshot_cadence"] == pytest.approx(floor)
    step = phase_step_rad(config["outputs"]["snapshot_cadence"], 3, 2, config["physical"]["Omega"])
    assert step == pytest.approx(0.5 * math.pi, rel=1e-12)
    # The slice cadence was already safe and is left exactly as stated.
    assert config["outputs"]["slice_cadence"] == 3600.0


def test_floor_scales_with_rotation_rate():
    # P-11 at 2 Omega_0: the same n = 4 wave moves twice as fast, so 86 400 s
    # (safe at Earth rate) now exceeds the floor.
    config = _config("configs/phase_speed/P-11.yaml")
    applied = apply_cadence_floor(config)
    assert [a["output"] for a in applied] == ["snapshot_cadence"]
    assert config["outputs"]["snapshot_cadence"] < 86400.0


def test_floor_leaves_safe_configs_and_other_cases_untouched():
    for path in ("configs/phase_speed/P-17.yaml", "configs/phase_speed/P-09.yaml"):
        config = _config(path)
        before = dict(config["outputs"])
        assert apply_cadence_floor(config) == []
        assert config["outputs"] == before
    galewsky = _config("configs/instability/I-00.yaml")
    before = dict(galewsky["outputs"])
    assert apply_cadence_floor(galewsky) == []
    assert galewsky["outputs"] == before
