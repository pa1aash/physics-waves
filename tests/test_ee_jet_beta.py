"""Tests for ``scripts/ee_jet_beta.py``: the jet onset with the rotation rate varied.

Checks: the Rayleigh-Kuo threshold is exactly proportional to the rotation rate
(the curvature is linear in S and independent of Omega, beta is proportional to
Omega); the committed scans locate the first resolved growth inside their grids,
after the threshold and after a grid point with no resolved mode; the onset
brackets, divided by the factor, overlap the Earth bracket; every rate in the
scans equals the Earth scan at S / factor times the factor; and the ledger
matches the committed output.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee" / "jet_beta.json"
LEDGER = ROOT / "results" / "ledger.json"
TAGS = {"0.5": "half", "2": "double"}


@pytest.fixture(scope="module")
def out():
    return json.loads(OUT.read_text())


def test_rayleigh_kuo_threshold_is_proportional_to_rotation_rate():
    from src.analysis.stability_evp import EARTH
    from src.solver.initial_conditions.jet_family import critical_shear_parameter

    s0 = critical_shear_parameter(EARTH["R"], EARTH["Omega"])
    for k in (0.5, 2.0):
        assert critical_shear_parameter(EARTH["R"], k * EARTH["Omega"]) == pytest.approx(
            k * s0, rel=1e-9
        )


def test_both_factors_were_scanned(out):
    assert set(out["factors"]) == set(TAGS)


@pytest.mark.parametrize("fkey", sorted(TAGS))
def test_onset_is_bracketed_inside_the_grid(out, fkey):
    r = out["factors"][fkey]
    first, last = r["first_resolved_S_480_640"], r["last_unresolved_S_480_640"]
    assert first is not None and last is not None
    assert r["rayleigh_kuo_S"] < last < first
    assert first - last == pytest.approx(r["grid_step"], rel=1e-6)
    resolved = [b for b in r["band"] if b["resolved_m"] is not None]
    assert all(b["S"] >= first for b in resolved)
    for b in resolved:
        assert b["resolved_max_rate_640_s"] > 2 * r["noise_floor_s"]


@pytest.mark.parametrize("fkey", sorted(TAGS))
def test_onset_scales_with_rotation_rate(out, fkey):
    earth = json.loads((ROOT / "results" / "ee" / "jet_gap.json").read_text())
    r = out["factors"][fkey]
    k = r["factor"]
    # The problem is homogeneous in (Omega, S), so the onset bracket divided by k
    # must overlap the Earth bracket (the grids differ, so the brackets need not
    # coincide), and the Rayleigh-Kuo threshold divided by k must equal Earth's.
    lo = max(earth["last_unresolved_S_480_640"], r["last_unresolved_S_480_640"] / k)
    hi = min(earth["first_resolved_S_480_640"], r["first_resolved_S_480_640"] / k)
    assert lo < hi
    assert r["rayleigh_kuo_S"] / k == pytest.approx(earth["rayleigh_kuo_S"], rel=1e-6)
    assert r["scaling"]["matched_S"], "no S value on the Earth grid"
    assert r["scaling"]["max_rel_diff_rate_over_factor"] < 1e-6


def test_ledger_matches_committed_output(out):
    ledger = json.loads(LEDGER.read_text())
    for fkey, tag in TAGS.items():
        r = out["factors"][fkey]
        k = f"stab.beta.{tag}"
        assert ledger[f"{k}.rk_S"]["value"] == pytest.approx(r["rayleigh_kuo_S"])
        assert ledger[f"{k}.first_resolved_S"]["value"] == pytest.approx(
            r["first_resolved_S_480_640"]
        )
        assert ledger[f"{k}.onset_m"]["value"] == r["onset_resolved_m"]
