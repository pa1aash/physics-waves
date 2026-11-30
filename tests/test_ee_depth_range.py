"""Tests for ``scripts/ee_depth_range.py``: the (2,4) free-surface answer against depth.

Checks: Lamb's parameter at 10 km reproduces Earth's value used everywhere else;
the 10 km row reproduces the committed Hough slowing of the (2,4) mode; the
overestimate by the Rossby-Haurwitz speed falls monotonically as the layer
deepens (a deeper layer is stiffer, so the free surface slows the wave less);
and the ledger matches the committed output.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee" / "depth_range.json"
LEDGER = ROOT / "results" / "ledger.json"


@pytest.fixture(scope="module")
def out():
    return json.loads(OUT.read_text())


def test_lamb_parameter_at_ten_km_is_earths(out):
    row = next(r for r in out["rows"] if r["H_m"] == 10000.0)
    ledger = json.loads(LEDGER.read_text())
    assert row["eps"] == pytest.approx(ledger["hough.eps_earth"]["value"], rel=1e-4)


def test_ten_km_row_matches_the_hough_table(out):
    row = next(r for r in out["rows"] if r["H_m"] == 10000.0)
    ledger = json.loads(LEDGER.read_text())
    assert row["hough_slowing_pct"] == pytest.approx(
        ledger["hough.m2n4.slowing_pct"]["value"], rel=1e-4
    )


def test_overestimate_falls_as_the_layer_deepens(out):
    rows = sorted(out["rows"], key=lambda r: r["H_m"])
    over = [r["rh_over_hough_pct"] for r in rows]
    assert all(a > b for a, b in zip(over, over[1:], strict=False))
    assert all(v > 100.0 for v in over)


def test_ledger_matches_committed_output(out):
    ledger = json.loads(LEDGER.read_text())
    for r in out["rows"]:
        k = f"depth.H{int(round(r['H_m']))}"
        assert ledger[f"{k}.rh_over_hough_pct"]["value"] == pytest.approx(r["rh_over_hough_pct"])
        assert ledger[f"{k}.eps"]["value"] == pytest.approx(r["eps"])
