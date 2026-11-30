"""Write the EE tables as CSV, straight from results/ledger.json.

Physics first. The tables are the essay's evidence for the beta effect in its
two regimes (wave propagation; jet instability) and for the reanalysis test.
They are generated rather than typed so that a table can never disagree with
the ledger: one row per ledger key, long format, with the key, value,
uncertainty, unit and window carried over verbatim. ``scripts/ledger_trace.py``
checks every row.

Usage: ``python scripts/ee_tables.py`` -> ``docs/ee/tables/*.csv``
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = json.loads((ROOT / "results" / "ledger.json").read_text())
OUT = ROOT / "docs" / "ee" / "tables"

FIELDS = ["quantity", "ledger_key", "value", "uncertainty", "unit", "window"]


def _fmt(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, str):
        return v
    return f"{v:.6g}"


def _row(quantity, key, **extra):
    e = LEDGER[key]
    row = {
        "quantity": quantity,
        "ledger_key": key,
        "value": _fmt(e["value"]),
        "uncertainty": _fmt(e["uncertainty"]),
        "unit": e["unit"],
        "window": e["window"] or "",
    }
    row.update(extra)
    return row


def _write(name, rows, fields=FIELDS):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"docs/ee/tables/{name}: {len(rows)} rows")


def waves():
    rows = []
    legendre = ("P-17", "P-10", "P-02", "P-04", "P-09", "P-11")
    hough_start = ("P-02-H", "P-04-H", "P-09-H", "P-10-H", "P-11-H")
    for run in legendre + hough_start:
        k = f"run.{run}"
        if f"{k}.c_ang" not in LEDGER:
            continue
        rows += [
            _row(f"{run} measured angular phase speed", f"{k}.c_ang"),
            _row(f"{run} measured slowing vs Rossby-Haurwitz", f"{k}.slowing_pct"),
            _row(f"{run} Hough slowing at run eps", f"{k}.hough_slowing_pct"),
            _row(f"{run} simulation-Hough agreement", f"{k}.agreement_pp"),
            _row(f"{run} gate passed", f"{k}.gate"),
            _row(f"{run} amplitude change over fit window", f"{k}.amplitude_change_pct"),
        ]
    for key in (
        "omega.loglog_slope",
        "omega.loglog_slope_hough",
        "omega.c_over_rh_min",
        "omega.c_over_rh_max",
        "omega.loglog_slope_hough_start",
        "omega.loglog_slope_hough_start_eig",
    ):
        if key in LEDGER:
            rows.append(_row(key.replace("omega.", "rotation sweep: ").replace("_", " "), key))
    _write("table_waves.csv", rows)


def hough():
    rows = []
    for m in range(1, 7):
        for n in range(m, 13):
            key = f"hough.m{m}n{n}.slowing_pct"
            rows.append(_row(f"Hough slowing (m={m}, n={n})", key))
    rows += [
        _row("smallest slowing", "hough.slowing_min_pct"),
        _row("largest slowing", "hough.slowing_max_pct"),
    ]
    _write("table_hough.csv", rows)


def stability():
    rows = [
        _row("Rayleigh-Kuo threshold S", "stab.rk_S"),
        _row("Ripa threshold S", "stab.ripa_S"),
        _row("growth onset S (bisected)", "stab.onset_S"),
        _row("first growing sweep point S", "stab.onset_first_growing_S"),
        _row("last non-growing sweep point S", "stab.onset_last_quiet_S"),
        _row("permitted-but-quiet band width", "stab.permitted_band_width"),
        _row("smallest Ripa criticality margin", "stab.ripa_margin"),
        _row("Galewsky fastest m (EVP)", "stab.galewsky.m_star_evp"),
        _row("Galewsky fastest m (I-00 fit)", "run.I-00.m_star_fit"),
        _row("m=6 vs m=7 EVP gap", "stab.galewsky.m6_m7_gap_pct"),
        _row("m=6 e-folding time (EVP)", "stab.galewsky.efold_days_m6_evp"),
        _row("nondivergent excess over I-00 fit, m=6", "stab.galewsky.nd_excess_pct_m6"),
    ]
    for m in range(4, 9):
        rows.append(_row(f"EVP growth rate m={m}", f"stab.galewsky.sigma_m{m}_evp"))
        rows.append(_row(f"I-00 fitted growth rate m={m}", f"run.I-00.sigma_m{m}"))
    _write("table_stability.csv", rows)


def reanalysis():
    rows = [
        _row("any separable westward branch", "obs.any_separable"),
        _row("single-winter single-dataset tests", "obs.member_tests"),
        _row("tests above threshold", "obs.member_tests_above_threshold"),
        _row(
            "above-threshold tests that are ground-stationary",
            "obs.above_threshold_ground_stationary",
        ),
        _row("speed resolution at m=5, 50N", "obs.speed_resolution_50N_m5"),
        _row("largest ERA5-NCEP correction-wind difference", "obs.ubar.max_dataset_spread"),
    ]
    for key in sorted(
        k
        for k in LEDGER
        if k.startswith("obs.")
        and not k.startswith(("obs.member.", "obs.target."))
        and k.endswith(".separable")
    ):
        rows.append(_row(f"separable: {key[4:-10]}".replace(".", " "), key))
        ck = key.replace(".separable", ".c_intrinsic")
        rows.append(_row(f"moving-frame peak speed: {key[4:-10]}".replace(".", " "), ck))
    rows += [
        _row("targeted test: any case detected in every winter", "obs.target.any_separable"),
        _row("targeted test: member detections", "obs.target.member_detections"),
        _row(
            "targeted test: false-positive rate, white noise", "obs.target.false_positive_white_pct"
        ),
        _row("targeted test: false-positive rate, red noise", "obs.target.false_positive_red_pct"),
    ]
    for key in sorted(
        k for k in LEDGER if k.startswith("obs.ubar.500.50N.zonal") and not k.endswith("ncep")
    ):
        rows.append(_row(f"correction wind {key[9:]}".replace(".", " "), key))
    for key in sorted(k for k in LEDGER if k.startswith("pred.50N.")):
        rows.append(_row(f"prediction {key[5:]}".replace(".", " "), key))
    _write("table_reanalysis.csv", rows)


def budget():
    fields = FIELDS + ["dominant_quantified_source", "unquantified_sources"]
    spec = [
        (
            "Simulated slowing, (2,4), Omega_0, L1",
            "run.P-10.slowing_pct",
            "phase-fit standard error (on c_ang)",
            "resolution ladder; hyperdiffusion; timestep",
        ),
        (
            "Simulation-Hough agreement, (2,4)",
            "run.P-10.agreement_pp",
            "phase-fit standard error",
            "resolution ladder; hyperdiffusion",
        ),
        (
            "Simulated angular speed, (2,4)",
            "run.P-10.c_ang",
            "phase-fit standard error",
            "resolution ladder; hyperdiffusion; timestep",
        ),
        (
            "Hough slowing, (2,4), Earth",
            "hough.m2n4.slowing_pct",
            "none: eigenvalue, truncation-converged",
            "mean depth H = 10 km (sets eps)",
        ),
        (
            "Rotation-scaling exponent",
            "omega.loglog_slope",
            "three points only",
            "resolution; hyperdiffusion",
        ),
        ("Rayleigh-Kuo threshold", "stab.rk_S", "none: closed form", "jet-family shape"),
        (
            "Growth onset S",
            "stab.onset_S",
            "non-monotone resolved-growth verdict near onset",
            "divergence (L1); truncation",
        ),
        (
            "I-00 growth rate m=6",
            "run.I-00.sigma_m6",
            "fit-window choice (window-trim range)",
            "resolution; perturbation; hyperdiffusion",
        ),
        (
            "EVP growth rate m=6",
            "stab.galewsky.sigma_m6_evp",
            "none quoted; truncation 240/480",
            "nondivergent formulation bias (L1)",
        ),
        (
            "Moving-frame peak speed m=5, 50N, 500 hPa",
            "obs.500.50N.zonal.m5.c_intrinsic",
            "winter and reanalysis spread; one frequency bin",
            "vertical and meridional shear of the wind",
        ),
        (
            "Correction wind spread",
            "obs.ubar.max_dataset_spread",
            "ERA5 minus NCEP",
            "ERA5 from monthly means",
        ),
    ]
    rows = []
    for q, key, dom, unq in spec:
        if key in LEDGER:
            rows.append(_row(q, key, dominant_quantified_source=dom, unquantified_sources=unq))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "docs" / "ee" / "uncertainty_budget.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"docs/ee/uncertainty_budget.csv: {len(rows)} rows")


def main() -> int:
    waves()
    hough()
    stability()
    reanalysis()
    budget()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
