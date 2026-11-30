"""The reanalysis stage is validated where the answer is known before it is used where it is not.

Physics first. The beta effect predicts a branch of the height spectrum moving
west relative to the air; ``process_reanalysis`` moves into the frame of the
zonal-mean wind (``c_ground = u_bar + c_intrinsic``) and looks for that branch
with the Session L6 Hayashi decomposition. These tests fabricate latitude-circle
fields whose westward branch is known exactly, sampled daily for a 90-day
winter as the reanalysis is, and require:

1. the intrinsic speed is recovered to the L6 fitter tolerance (0.1%) beside an
   eastward contaminant at the same wavenumber;
2. the sign convention is the documented one: a ground-fixed pattern comes out
   at exactly ``-u_bar`` and is tagged ground-stationary;
3. pure noise, white or red, passes the declared criterion no more than 5% of
   the time (the criterion is set on the *maximum* over searched bins);
4. a slow eastward wave (ground speed below ``u_bar``) also appears westward
   after the correction -- the confound the essay must discuss;
5. the combined verdict needs every winter and reanalysis, and agreement;
6. ERA5 geopotential is divided by ``g`` exactly once, so the two reanalyses
   agree on the 500 hPa height to tens of metres.
"""

from __future__ import annotations

import numpy as np
import pytest

from src.analysis import process_reanalysis as pr

FITTER_TOLERANCE = 1e-3
LAT = 50.0
UBAR = 15.0


@pytest.mark.parametrize("m,n", [(4, 5), (5, 6), (6, 7)])
def test_known_westward_branch_is_recovered_beside_an_eastward_contaminant(m, n):
    c = pr.rh_angular_speed(m, n)
    t, _, f = pr.synthetic_advected_field(m, c, UBAR, LAT, baroclinic=(m, 25.0, 2.0), noise=0.3)
    # Frame shift and Hayashi split only: with the ground-frame mean removed, a
    # wave that is (nearly) ground-stationary is removed with it, which is the
    # documented cost of that step (see test_ground_mean_removal_cost below).
    result = pr.analyse(f, t, UBAR, LAT, ground_mean_removed=False)[m]
    assert result.separable
    assert result.c_angular_rad_s == pytest.approx(c, rel=FITTER_TOLERANCE)
    assert not result.ground_stationary


def test_ground_fixed_pattern_lands_at_minus_ubar():
    t, _, f = pr.synthetic_advected_field(
        5, -UBAR / (pr.A_EARTH * np.cos(np.deg2rad(LAT))), UBAR, LAT, baroclinic=None
    )
    # amplitude modulation so the pattern has power off the zero-frequency line
    f = f * (1.0 + 0.5 * np.sin(2 * np.pi * t / (30 * pr.DAY)))[:, None]
    result = pr.analyse(f, t, UBAR, LAT, wavenumbers=(5,), ground_mean_removed=False)[5]
    assert result.c_ground_m_s == pytest.approx(0.0, abs=1.0)
    assert result.ground_stationary


@pytest.mark.parametrize("kind", ["white", "red"])
def test_noise_passes_the_declared_criterion_at_most_five_percent_of_the_time(kind):
    # 1000 records x 3 wavenumbers: the sampling error on the rate is about 0.4%,
    # so the 5% bound is tested, not sampled. (200 records gave +/-1.5% and failed
    # on white noise at 5.5% while the 3000-trial rate is 3.9%.)
    hits, trials = 0, 0
    for seed in range(1000):
        rng = np.random.default_rng(seed)
        if kind == "white":
            x = rng.normal(0.0, 1.0, (90, 144))
        else:
            x = np.zeros((90, 144))
            for i in range(1, 90):
                x[i] = 0.8 * x[i - 1] + rng.normal(0.0, 1.0, 144)
        t = np.arange(90) * pr.DAY
        for branch in pr.analyse(x, t, UBAR, LAT).values():
            hits += branch.separable
            trials += 1
    assert hits / trials <= 0.05


def test_slow_eastward_wave_masquerades_as_westward_after_correction():
    t, _, f = pr.synthetic_advected_field(6, 0.0, 0.0, LAT, amplitude=0.0, baroclinic=(6, 8.0, 1.0))
    result = pr.analyse(f, t, UBAR, LAT, wavenumbers=(6,))[6]
    assert result.separable
    assert result.c_m_s == pytest.approx(8.0 - UBAR, rel=0.02)


def test_combined_verdict_requires_every_member_and_agreement():
    c = pr.rh_angular_speed(5, 6)
    members = []
    for seed in (0, 1):
        t, _, f = pr.synthetic_advected_field(5, c, UBAR, LAT, noise=0.3, seed=seed)
        members.append(pr.analyse(f, t, UBAR, LAT, wavenumbers=(5,))[5])
    assert pr.separable_across(members)["separable"]
    t, _, noise = pr.synthetic_advected_field(
        5, c, UBAR, LAT, amplitude=0.0, baroclinic=None, noise=1.0, seed=3
    )
    quiet = pr.analyse(noise, t, UBAR, LAT, wavenumbers=(5,))[5]
    if not quiet.separable:
        assert not pr.separable_across(members + [quiet])["separable"]


@pytest.mark.skipif(
    not (pr.DATA / "era5_daily_z500_djf_2013-2014.nc").exists()
    or not (pr.DATA / "hgt.2013.nc").exists(),
    reason="reanalysis files not present (gitignored)",
)
def test_era5_geopotential_is_divided_by_g_once():
    _, _, era5 = pr.load_height("era5", "2013-14", 500, 50.0)
    _, _, ncep = pr.load_height("ncep", "2013-14", 500, 50.0)
    assert 5000.0 < era5.mean() < 6000.0
    assert era5.mean() == pytest.approx(ncep.mean(), abs=30.0)


def test_ground_mean_removal_removes_stationary_pattern():
    """A ground-fixed pattern plus noise: removing the ground-frame mean first
    leaves no peak at -u_bar in the moving frame."""
    import numpy as np

    from src.analysis import process_reanalysis as pr

    t = np.arange(90) * pr.DAY
    lon = np.linspace(0, 2 * np.pi, 144, endpoint=False)
    rng = np.random.default_rng(3)
    field = 50.0 * np.cos(5 * lon)[None, :] + rng.normal(0, 1, (90, 144))
    kept = pr.analyse(field, t, 15.0, 50.0, ground_mean_removed=False)[5]
    removed = pr.analyse(field, t, 15.0, 50.0, ground_mean_removed=True)[5]
    assert kept.separable and kept.ground_stationary
    assert not (removed.separable and removed.ground_stationary)


def test_targeted_test_false_positive_rate_on_noise():
    """The targeted test at the predicted frequency stays near the declared 5 %
    false-positive bound on white and red noise. The full measurement (3000 tests
    each, real Hough speeds) is scripts/ee_target_noise.py; 600 tests here keep
    the suite fast, so the bound allows about two binomial standard errors."""
    import numpy as np

    from src.analysis import process_reanalysis as pr

    pred = {4: -1.9e-6, 5: -1.3e-6, 6: -0.95e-6}
    rng = np.random.default_rng(11)
    t = np.arange(90) * pr.DAY
    for rho in (0.0, 0.7):
        hits = 0
        for _ in range(200):
            x = rng.normal(size=(90, 144))
            for j in range(1, 90):
                x[j] = rho * x[j - 1] + np.sqrt(1 - rho**2) * x[j]
            hits += sum(
                b.target_detected for b in pr.analyse(x, t, 15.0, 50.0, predicted=pred).values()
            )
        assert hits / 600 <= 0.07


def test_targeted_test_finds_a_wave_at_the_predicted_speed():

    from src.analysis import process_reanalysis as pr

    c = -1.3e-6
    t, _, f = pr.synthetic_advected_field(5, c, 15.0, 50.0, noise=0.5, baroclinic=None, seed=4)
    b = pr.analyse(f, t, 15.0, 50.0, predicted={5: c})[5]
    assert b.target_detected


def test_ground_mean_removal_cost_free_wave_that_is_ground_stationary():
    """The documented cost: a free (5, 6) wave held still by the wind is removed
    with the stationary pattern, so the revised analysis cannot detect it, while
    the analysis without the ground-mean step does see it (at -u_bar)."""
    c = pr.rh_angular_speed(5, 6)
    ubar = -c * pr.A_EARTH * np.cos(np.deg2rad(LAT))  # wind that holds the wave still
    alpha = ubar / (pr.A_EARTH * np.cos(np.deg2rad(LAT)))
    assert abs(5 * (alpha + c)) <= 2 * np.pi / (90 * pr.DAY)
    t, _, f = pr.synthetic_advected_field(5, c, ubar, LAT, baroclinic=None, noise=0.3)
    kept = pr.analyse(f, t, ubar, LAT, wavenumbers=(5,), ground_mean_removed=False)[5]
    assert kept.separable and kept.ground_stationary
    assert not pr.analyse(f, t, ubar, LAT, wavenumbers=(5,))[5].separable
