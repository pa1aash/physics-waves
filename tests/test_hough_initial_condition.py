"""The Hough-eigenvector initial condition and the Legendre projection behind it.

The Legendre harmonic used by the phase runs is not a normal mode of the
divergent system; ``scripts/ee_hough_projection.py`` measures how much of its
energy lies outside the target Hough mode. These tests pin the pieces that
claim rests on: the eigenvector really is one, it reduces to the Legendre
harmonic as ``eps -> 0``, the operator is skew-adjoint in the energy norm used
for the projection, and the solver initial condition built from it has the
requested peak wind and a non-zero divergence (which a Legendre start lacks).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pytest

from src.solver.evp_hough import build_operator, hough_mode_vector, track_rossby_mode

ROOT = Path(__file__).resolve().parents[1]
EPS_EARTH = 8.8043954271698


def _projection():
    spec = importlib.util.spec_from_file_location(
        "ee_hough_projection", ROOT / "scripts" / "ee_hough_projection.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_hough_vector_is_the_tracked_eigenvector():
    m, n, nmax = 2, 4, 42
    degrees, z, d, e = hough_mode_vector(m, n, EPS_EARTH, nmax)
    A, _ = build_operator(m, nmax, EPS_EARTH)
    v = np.r_[z, d, e]
    sigma = track_rossby_mode(m, n, EPS_EARTH, nmax)
    assert np.allclose(A @ v, -1j * sigma * v, atol=1e-10)
    assert z[degrees == n][0] == pytest.approx(1.0)


def test_hough_vector_reduces_to_legendre_as_eps_vanishes():
    degrees, z, d, e = hough_mode_vector(2, 3, 1e-6, 30)
    others = np.abs(z[degrees != 3]).max()
    assert others < 1e-5 and np.abs(d).max() < 1e-2 and np.abs(e).max() < 1e-2


def test_energy_norm_is_conserved_and_projection_shrinks_with_eps():
    mod = _projection()
    small = mod.project(2, 3, 0.05, 7.292e-5)
    earth = mod.project(2, 3, EPS_EARTH, 7.292e-5)
    assert earth["skew_adjoint_residual"] < 1e-12
    assert small["energy_outside_target_pct"] < earth["energy_outside_target_pct"]
    assert small["energy_outside_target_pct"] < 0.1
    # the leading partner of a (2, 3) start is the (2, 5) Rossby branch
    assert "rossby" in earth["by_energy"][0]["mode"]
    assert "degree 5" in earth["by_energy"][0]["mode"]


def test_hough_initial_condition_sets_peak_wind_and_divergence():
    pytest.importorskip("dedalus.public")
    import dedalus.public as d3
    import yaml

    from src.solver import harness

    cfg = yaml.safe_load((ROOT / "configs" / "phase_speed" / "P-02-H.yaml").read_text())
    swp, meta = harness.build_run(cfg)
    assert meta["initial_mode"] == "hough"
    peak = np.abs(swp.u["g"]).max() / swp.units.velocity(1.0)
    assert peak == pytest.approx(1.0, rel=2e-3)
    div = d3.div(swp.u).evaluate()
    div.change_scales(1)
    vort = (-d3.div(d3.skew(swp.u))).evaluate()
    vort.change_scales(1)
    ratio = np.abs(div["g"]).max() / np.abs(vort["g"]).max()
    assert 1e-3 < ratio < 0.2
