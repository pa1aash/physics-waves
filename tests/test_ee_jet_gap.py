"""Tests for ``scripts/ee_jet_gap.py``: the gap between the Rayleigh-Kuo threshold
and the onset of resolved growth in the Galewsky jet family.

Checks: the per-flank closed form reproduces the whole-jet threshold on the flank
where the gradient first reverses, and the other flank reverses later; Fjortoft's
condition is met as soon as the gradient reverses (so it cannot move the
threshold); the growth-rate routine recovers the known S = 1 rate; and the
committed output is internally consistent and matches the ledger.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ee_jet_gap.py"


@pytest.fixture(scope="module")
def gap():
    spec = importlib.util.spec_from_file_location("ee_jet_gap", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def out():
    return json.loads((ROOT / "results" / "ee" / "jet_gap.json").read_text())


def test_flank_thresholds_match_the_whole_jet_closed_form(gap):
    from src.analysis.stability_evp import EARTH
    from src.solver.initial_conditions.jet_family import critical_shear_parameter

    ft = gap.flank_thresholds()
    rk = critical_shear_parameter(EARTH["R"], EARTH["Omega"])
    assert ft["poleward"]["S"] == pytest.approx(rk, rel=1e-6)
    assert ft["equatorward"]["S"] > 1.3 * rk
    assert ft["poleward"]["lat_deg"] > 45.0 > ft["equatorward"]["lat_deg"]


def test_fjortoft_is_met_as_soon_as_the_gradient_reverses(gap):
    from src.analysis.stability_evp import EARTH
    from src.solver.initial_conditions.jet_family import critical_shear_parameter

    rk = critical_shear_parameter(EARTH["R"], EARTH["Omega"])
    assert not gap.gradient_geometry(0.99 * rk)["reversed"]
    g = gap.gradient_geometry(1.01 * rk)
    assert g["reversed"] and len(g["regions"]) == 1
    assert g["fjortoft_permits"] and g["fjortoft_strong_permits"]


def test_growth_routine_recovers_the_galewsky_rate(gap, monkeypatch):
    ledger = json.loads((ROOT / "results" / "ledger.json").read_text())
    monkeypatch.setattr(gap, "ORDERS", (6,))
    r = gap.growth_at(1.0)
    expected = ledger["stab.galewsky.sigma_m6_evp"]["value"]
    assert r["per_m"][0]["rate_s"]["240"] == pytest.approx(expected, rel=1e-2)


def test_committed_output_is_consistent(out):
    floor = out["noise_floor_s"]
    assert out["last_unresolved_S_480_640"] < out["first_resolved_S_480_640"]
    for b in out["band"]:
        if b["resolved_m"] is not None:
            assert b["resolved_max_rate_640_s"] > 2 * floor
    assert out["flank_thresholds"]["equatorward"]["S"] < out["first_resolved_S_480_640"]


def test_ledger_matches_committed_output(out):
    ledger = json.loads((ROOT / "results" / "ledger.json").read_text())
    assert ledger["stab.gap.noise_floor_s"]["value"] == pytest.approx(out["noise_floor_s"])
    assert ledger["stab.gap.first_resolved_S"]["value"] == pytest.approx(
        out["first_resolved_S_480_640"]
    )
    assert ledger["stab.gap.fjortoft_permits_everywhere"]["value"] is True


def test_first_resolved_mode_has_a_critical_latitude_in_each_reversed_strip(out):
    geo = {round(g["S"], 6): g for g in out["geometry"]}
    for c in out["critical_layers"]:
        lats = sorted(c["critical_lat_deg"])
        strips = sorted(geo[round(c["S"], 6)]["regions"], key=lambda r: r["lat_from_deg"])
        assert len(lats) == 2 and len(strips) == 2
        for lat, strip in zip(lats, strips, strict=True):
            assert strip["lat_from_deg"] <= lat <= strip["lat_to_deg"]
