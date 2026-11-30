"""Tests for ``scripts/ee_numerics_sensitivity.py``: the time-step and hyperdiffusion
sensitivity of the (2,4) Hough-start speed.

The variant configs must differ from P-10-H only in the one numerical setting
each halves, and the committed comparison must be internally consistent and
match the ledger.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs" / "phase_speed"


def _load(run_id):
    return yaml.safe_load((CFG / f"{run_id}.yaml").read_text())


def _strip(cfg):
    out = {k: v for k, v in cfg.items() if k not in ("run_id", "description")}
    out["numerics"] = dict(out["numerics"])
    return out


@pytest.mark.parametrize(
    "run_id, key, factor",
    [("P-10-H-DT2", "dt", 0.5), ("P-10-H-NU2", "hyperdiffusion_coefficient", 0.5)],
)
def test_variant_halves_one_setting_only(run_id, key, factor):
    base, var = _strip(_load("P-10-H")), _strip(_load(run_id))
    # resolve_configs writes coefficients to six significant figures
    assert float(var["numerics"][key]) == pytest.approx(
        factor * float(base["numerics"][key]), rel=5e-6
    )
    base["numerics"].pop(key)
    var["numerics"].pop(key)
    assert var == base


def test_committed_comparison_is_consistent_and_in_the_ledger():
    out = json.loads((ROOT / "results" / "ee" / "numerics_sensitivity.json").read_text())
    ledger = json.loads((ROOT / "results" / "ledger.json").read_text())
    w = out["windows"]["20d"]
    base = w["P-10-H"]
    runs = json.loads((ROOT / "results" / "ee" / "runs.json").read_text())["phase_runs"]
    # the base fit reproduces the main analysis of the same run
    assert base["c_ang_rad_s"] == pytest.approx(
        runs["P-10-H"]["measured_c_angular_rad_s"], rel=1e-9
    )
    for run_id in ("P-10-H-DT2", "P-10-H-NU2"):
        v = w[run_id]
        assert v["change_residual_pp"] == pytest.approx(v["residual_pp"] - base["residual_pp"])
        key = f"num.{run_id}.20d.change_residual_pp"
        assert ledger[key]["value"] == pytest.approx(v["change_residual_pp"])
