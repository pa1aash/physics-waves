"""Tests for ``scripts/ee_target_noise.py`` and its ledger entries.

The script measures how often noise alone trips the targeted reanalysis test.
The checks here: the predicted speeds it uses are the Hough (m, m + 1) values and
are westward; a short seeded run is reproducible; and the committed ledger keys
carry exactly the rates in the committed output, with a binomial error.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ee_target_noise.py"


@pytest.fixture(scope="module")
def module():
    spec = importlib.util.spec_from_file_location("ee_target_noise", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_predicted_speeds_are_westward_hough_values(module):
    pred = module.predicted_speeds()
    assert sorted(pred) == [4, 5, 6]
    assert all(v < 0 for v in pred.values())
    assert pred[4] < pred[5] < pred[6]  # longer waves are faster westward


def test_short_run_is_seeded_and_bounded(module):
    pred = module.predicted_speeds()
    a = module.false_positive_rate(40, 0.7, 5, pred)
    b = module.false_positive_rate(40, 0.7, 5, pred)
    assert a == b
    assert a["tests"] == 120
    assert 0.0 <= a["rate_pct"] <= 15.0


def test_ledger_rates_match_committed_output():
    out = json.loads((ROOT / "results" / "ee" / "target_noise.json").read_text())
    ledger = json.loads((ROOT / "results" / "ledger.json").read_text())
    for kind in ("white", "red"):
        entry = ledger[f"obs.target.false_positive_{kind}_pct"]
        assert entry["value"] == pytest.approx(out[kind]["rate_pct"])
        assert entry["uncertainty"] == pytest.approx(out[kind]["binomial_se_pct"])
        assert out[kind]["tests"] == 3000
