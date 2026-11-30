"""Pipeline stage 10: the results ledger -- every headline number, keyed, with where it came from.

Physics first. The essay's argument is that one mechanism, the beta effect,
accounts for westward Rossby propagation and for the onset of barotropic
instability. A reader can only check that argument if every number in it can be
traced to the computation that produced it, with its uncertainty and the window
or truncation it depends on. This module reads the small JSON products of
``scripts/ee_evp.py``, ``scripts/ee_runs.py`` and ``scripts/ee_reanalysis.py``
under ``results/ee/`` and writes ``results/ledger.json``: one entry per key,

    {"value", "uncertainty", "unit", "source", "window", "note"}

``uncertainty`` is ``null`` when the number is exact by construction (a count, a
closed-form value) and the note says so. Nothing is computed here that changes a
result; the module only gathers, converts units and derives simple ratios, so
that a disagreement between the ledger and a product file is always a bug here.

``docs/ee/`` cites numbers as ``value [L:key]``; ``scripts/ledger_trace.py``
proves every such citation resolves to this file and matches it.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EE = ROOT / "results" / "ee"
LEDGER = ROOT / "results" / "ledger.json"

A_EARTH = 6371220.0
OMEGA0 = 7.292e-05


def _entry(value, unit, source, window=None, uncertainty=None, note=None):
    return {
        "value": (
            None if value is None else (value if isinstance(value, bool | str) else float(value))
        ),
        "uncertainty": None if uncertainty is None else float(uncertainty),
        "unit": unit,
        "source": source,
        "window": window,
        "note": note,
    }


def _load(name):
    path = EE / name
    return json.loads(path.read_text()) if path.exists() else None


def hough_entries(ledger: dict) -> None:
    h = _load("hough_dispersion.json")
    if h is None:
        return
    src = "scripts/ee_evp.py -> results/ee/hough_dispersion.json"
    win = f"eps = {h['eps']}, Legendre truncation {h['truncation']}"
    ledger["hough.eps_earth"] = _entry(h["eps"], "1", src, win, note="Lamb's parameter, H = 10 km")
    rows = h["rows"]
    for r in rows:
        key = f"hough.m{r['m']}n{r['n']}"
        ledger[f"{key}.slowing_pct"] = _entry(100 * r["fractional_slowing"], "%", src, win)
        ledger[f"{key}.c_ang_rh"] = _entry(r["c_ang_rh_rad_s"], "rad s^-1", src, win)
        ledger[f"{key}.c_ang_hough"] = _entry(r["c_ang_hough_rad_s"], "rad s^-1", src, win)
    slow = [abs(100 * r["fractional_slowing"]) for r in rows]
    lo, hi = rows[int(np.argmin(slow))], rows[int(np.argmax(slow))]
    ledger["hough.slowing_min_pct"] = _entry(
        min(slow), "%", src, win, note=f"at (m, n) = ({lo['m']}, {lo['n']}); m = 1-6, n = m-12"
    )
    ledger["hough.slowing_max_pct"] = _entry(
        max(slow), "%", src, win, note=f"at (m, n) = ({hi['m']}, {hi['n']})"
    )
    ledger["hough.n_modes"] = _entry(len(rows), "count", src, win, note="exact")
    max_imag = max(abs(r["sigma_hough_imag"]) for r in rows)
    ledger["hough.max_imag_sigma"] = _entry(
        max_imag, "units of 2 Omega", src, win, note="all modes neutral to round-off"
    )


def eps_entries(ledger: dict) -> None:
    e = _load("eps_sweep.json")
    if e is None:
        return
    src = "scripts/ee_evp.py -> results/ee/eps_sweep.json"
    win = (
        f"(m, n) = ({e['m']}, {e['n']}), 25 log-spaced eps in [0.05, 20], "
        f"truncation {e['truncation']}"
    )
    rows = e["rows"]
    ledger["eps.m2n4.slowing_pct_at_eps_min"] = _entry(
        100 * rows[0]["fractional_slowing"], "%", src, win
    )
    ledger["eps.m2n4.slowing_pct_at_eps_max"] = _entry(
        100 * rows[-1]["fractional_slowing"], "%", src, win
    )
    # Equivalent-barotropic closed form at Earth eps, against the Hough value.
    eps = 8.8044
    m, n = e["m"], e["n"]
    eb = (-m / (n * (n + 1.0) + eps)) / (-m / (n * (n + 1.0))) - 1.0
    ledger["eps.m2n4.equiv_barotropic_slowing_pct_earth"] = _entry(
        100 * eb,
        "%",
        "closed form -m/[n(n+1)+eps]",
        "eps = 8.8044",
        note="textbook estimate; compare hough.m2n4.slowing_pct",
    )
    # Small-eps slope: slowing / eps as eps -> 0.
    slope = rows[0]["fractional_slowing"] / rows[0]["eps"]
    ledger["eps.m2n4.small_eps_slope"] = _entry(100 * slope, "% per unit eps", src, "eps = 0.05")


def run_entries(ledger: dict) -> None:
    r = _load("runs.json")
    if r is None:
        return
    src = "scripts/ee_runs.py -> results/ee/runs.json"
    ledger["run.gate_pp"] = _entry(
        r["gate_pp"], "pp", "scripts/ee_runs.py", note="Session L6 regression tolerance, exact"
    )
    omegas = []
    hough_family = []
    for run_id, row in r["phase_runs"].items():
        if "measured_c_angular_rad_s" not in row:
            ledger[f"run.{run_id}.status"] = _entry("not run", "-", src)
            continue
        win = (
            f"fit {row['fit_window_s'][0] / 86400:.2f}-{row['fit_window_s'][1] / 86400:.2f} d, "
            f"{row['latitude_deg']:.0f} N {row['fit_source']}, {row['resolution']}, "
            f"eps = {row['lambs_parameter']:.4f}"
        )
        k = f"run.{run_id}"
        ledger[f"{k}.c_ang"] = _entry(
            row["measured_c_angular_rad_s"],
            "rad s^-1",
            src,
            win,
            uncertainty=row["measured_stderr_rad_s"],
            note="standard error of the phase fit; no resolution-ladder error bar exists",
        )
        ledger[f"{k}.slowing_pct"] = _entry(100 * row["measured_vs_nondivergent"], "%", src, win)
        ledger[f"{k}.hough_slowing_pct"] = _entry(100 * row["hough_vs_nondivergent"], "%", src, win)
        ledger[f"{k}.agreement_pp"] = _entry(
            row["agreement_percentage_points"], "pp", src, win, note=f"gate <= {r['gate_pp']} pp"
        )
        if "diagnostic_30N" in row:
            d30 = row["diagnostic_30N"]
            ledger[f"{k}.agreement_pp_30N"] = _entry(
                d30["agreement_percentage_points"],
                "pp",
                src,
                "full record, 30 N, interpolated snapshots",
                note=f"diagnostic only, not gated; aliasing risk {d30['aliasing_risk']}",
            )
        ledger[f"{k}.gate"] = _entry(bool(row["gate_pass"]), "bool", src, win)
        ledger[f"{k}.amplitude_change_pct"] = _entry(100 * row["amplitude_change"], "%", src, win)
        ledger[f"{k}.wall_s"] = _entry(row["wall_seconds"], "s", f"runs/{run_id}/provenance.json")
        ledger[f"{k}.m"] = _entry(row["wavenumber_m"], "1", src, note="exact")
        ledger[f"{k}.n"] = _entry(row["degree_n"], "1", src, note="exact")
        ledger[f"{k}.omega_ratio"] = _entry(row["omega_s"] / OMEGA0, "Omega_0", src, note="exact")
        hough_start = row.get("initial_mode") == "hough"
        ledger[f"{k}.initial_mode"] = _entry(row.get("initial_mode", "legendre"), "-", src)
        if row["wavenumber_m"] == 2 and row["degree_n"] == 4 and row["resolution"] == "L1":
            if hough_start:
                hough_family.append(
                    (row["omega_s"], row["measured_c_angular_rad_s"], row["gate_pass"], run_id)
                )
                continue
            omegas.append(
                (row["omega_s"], row["measured_c_angular_rad_s"], row["hough_c_angular_rad_s"])
            )
    if len(omegas) >= 2:
        om, c, ch = (np.array(x) for x in zip(*sorted(omegas), strict=False))
        # Rossby-Haurwitz: c = -2 Omega / 20 exactly linear. Measured: c / (RH) per run.
        ratio = c / (-2 * om / 20.0)
        slope = np.polyfit(np.log(om), np.log(np.abs(c)), 1)[0]
        win = "P-09, P-10, P-11 (0.5, 1, 2 Omega_0), (m, n) = (2, 4), L1"
        ledger["omega.loglog_slope"] = _entry(slope, "1", src, win, note="RH predicts exactly 1")
        hslope = np.polyfit(np.log(om), np.log(np.abs(ch)), 1)[0]
        ledger["omega.loglog_slope_hough"] = _entry(
            hslope, "1", src, win, note="Hough at each run's eps"
        )
        ledger["omega.c_over_rh_min"] = _entry(ratio.min(), "1", src, win)
        ledger["omega.c_over_rh_max"] = _entry(ratio.max(), "1", src, win)
        # The same exponent from gate-passing runs only (P-11 failed the gate).
        gated = [
            i
            for i, o in enumerate(om)
            for rid, row in r["phase_runs"].items()
            if row.get("omega_s") == o
            and row.get("degree_n") == 4
            and row.get("resolution") == "L1"
            and row.get("gate_pass")
            and row.get("initial_mode", "legendre") != "hough"
        ]
        if len(gated) >= 2:
            win2 = "gate-passing members only: P-09, P-10 (0.5, 1 Omega_0), (m, n) = (2, 4), L1"
            gs = np.polyfit(np.log(om[gated]), np.log(np.abs(c[gated])), 1)[0]
            ghs = np.polyfit(np.log(om[gated]), np.log(np.abs(ch[gated])), 1)[0]
            ledger["omega.loglog_slope_gated"] = _entry(gs, "1", src, win2, note="two points")
            ledger["omega.loglog_slope_hough_gated"] = _entry(ghs, "1", src, win2)

    # Rotation exponent from the Hough-mode starts (P-09-H, P-10-H, P-11-H): one
    # initial condition throughout, and only runs that pass the unchanged gate.
    passing = sorted(x for x in hough_family if x[2])
    if len(passing) >= 2:
        om_h = np.array([x[0] for x in passing])
        c_h = np.array([x[1] for x in passing])
        ids = ", ".join(x[3] for x in passing)
        win3 = f"Hough-mode starts passing the gate: {ids}, (m, n) = (2, 4), L1"
        slope_h = np.polyfit(np.log(om_h), np.log(np.abs(c_h)), 1)[0]
        hough_c = [r["phase_runs"][x[3]]["hough_c_angular_rad_s"] for x in passing]
        slope_hh = np.polyfit(np.log(om_h), np.log(np.abs(hough_c)), 1)[0]
        note = f"{len(passing)} points" + ("" if len(passing) > 2 else "; two points")
        ledger["omega.loglog_slope_hough_start"] = _entry(slope_h, "1", src, win3, note=note)
        ledger["omega.loglog_slope_hough_start_eig"] = _entry(
            slope_hh, "1", src, win3, note="Hough eigenvalue at the same runs' eps"
        )
        ledger["omega.hough_start_points"] = _entry(len(passing), "1", src, win3, note="exact")

    g = r["galewsky"]
    win_g = None
    fits = {}
    for row in g["rows"]:
        m = row["m"]
        ws = row["window_sensitivity"]
        t0, t1 = (x / 86400 for x in row["fit_window_s"])
        win_g = f"eddy enstrophy, fit {t0:.2f}-{t1:.2f} d, I-00 {g['resolution']}"
        unc = max(row["sigma_fit_stderr_s"], 0.5 * (ws["max_s"] - ws["min_s"]))
        ledger[f"run.I-00.sigma_m{m}"] = _entry(
            row["sigma_fit_s"],
            "s^-1",
            src,
            win_g,
            uncertainty=unc,
            note="uncertainty = larger of slope s.e. and half the window-trim range",
        )
        ledger[f"run.I-00.window_spread_pct_m{m}"] = _entry(
            100 * ws["relative_spread"], "%", src, win_g
        )
        ledger[f"run.I-00.share_day5_m{m}"] = _entry(
            row["share_of_eddy_enstrophy_day5"], "1", src, win_g
        )
        fits[m] = row["sigma_fit_s"]
    first = g["rows"][0]
    ledger["run.I-00.fit_window_start_d"] = _entry(
        first["fit_window_s"][0] / 86400, "d", src, win_g
    )
    ledger["run.I-00.fit_window_end_d"] = _entry(first["fit_window_s"][1] / 86400, "d", src, win_g)
    m_fit = max(fits, key=fits.get)
    ledger["run.I-00.m_star_fit"] = _entry(
        m_fit, "1", src, win_g, note="largest fitted sigma over m = 4-8"
    )
    ledger["run.I-00.wall_s"] = _entry(g["wall_seconds"], "s", "runs/I-00/provenance.json")
    src_e = "scripts/ee_runs.py (resolved_growth_rate) -> results/ee/runs.json"
    win_e = "nondivergent modal EVP, truncation 240/480, Galewsky jet (S = 1)"
    evp = {e["m"]: e for e in g["evp_by_m"]}
    for m, e in evp.items():
        ledger[f"stab.galewsky.sigma_m{m}_evp"] = _entry(
            e["sigma_s"],
            "s^-1",
            src_e,
            win_e,
            note=None if e["resolved"] else "not resolved (doubling filter)",
        )
    resolved = {m: e["sigma_s"] for m, e in evp.items() if e["resolved"]}
    m_star = max(resolved, key=resolved.get)
    ledger["stab.galewsky.m_star_evp"] = _entry(m_star, "1", src_e, win_e)
    s6, s7 = evp[6]["sigma_s"], evp[7]["sigma_s"]
    ledger["stab.galewsky.m6_m7_gap_pct"] = _entry(100 * (s6 - s7) / s6, "%", src_e, win_e)
    ledger["stab.galewsky.efold_days_m6_evp"] = _entry(1 / s6 / 86400, "d", src_e, win_e)
    ledger["stab.galewsky.nd_excess_pct_m6"] = _entry(
        100 * (s6 / fits[6] - 1),
        "%",
        src_e + " and I-00 fit",
        win_e + "; " + win_g,
        note=(
            "nondivergent modal vs divergent nonlinear fit; consistent with, "
            "not a measurement of, the published bias"
        ),
    )


def ladder_entries(ledger: dict) -> None:
    s = _load("shear_ladder.json")
    if s is None:
        return
    src = "scripts/ee_evp.py -> results/ee/shear_ladder.json"
    win = f"nondivergent modal EVP, truncation {s['truncation'][0]}/{s['truncation'][1]}, m = 1-12"
    t = s["thresholds"]
    ledger["stab.rk_S"] = _entry(t["rayleigh_kuo_S"], "1", src, win, note="closed form")
    ledger["stab.ripa_S"] = _entry(t["ripa_S"], "1", src, win)
    rows = s["rows"]
    grows = [r["shear_parameter_S"] for r in rows if r["actually_grows"]]
    quiet = [
        r["shear_parameter_S"]
        for r in rows
        if not r["actually_grows"] and r["rayleigh_kuo_permits"]
    ]
    first_grow = min(grows)
    last_quiet = max(quiet)
    lo, hi = t["growth_onset_bracket"]
    ledger["stab.onset_S"] = _entry(
        t["growth_onset_S"],
        "1",
        src,
        win + f"; bisection bracket [{lo:.4f}, {hi:.4f}]",
        uncertainty=0.5 * (last_quiet - first_grow),
        note=(
            "resolved-growth verdict is not monotone in S near onset: first growing sweep point "
            f"{first_grow}, last non-growing {last_quiet}; uncertainty is half that band"
        ),
    )
    ledger["stab.onset_first_growing_S"] = _entry(first_grow, "1", src, win)
    ledger["stab.onset_last_quiet_S"] = _entry(last_quiet, "1", src, win)
    ledger["stab.permitted_band_width"] = _entry(
        t["growth_onset_S"] - t["rayleigh_kuo_S"], "1", src, win
    )
    ledger["stab.ripa_margin"] = _entry(
        min(r["ripa_criticality_margin"] for r in rows),
        "1",
        src,
        win,
        note="smallest gravity-wave criticality margin on the ladder",
    )
    ledger["stab.ladder_points"] = _entry(len(rows), "count", src, win, note="exact")
    for r in rows:
        if r["actually_grows"]:
            ledger[f"stab.ladder.S{r['shear_parameter_S']:.4f}.sigma"] = _entry(
                r["sigma_max_s"], "s^-1", src, win, note=f"m* = {r['m_star']}"
            )


def reanalysis_entries(ledger: dict) -> None:
    d = _load("reanalysis.json")
    if d is None:
        return
    from src.analysis import process_reanalysis as pr

    src = "scripts/ee_reanalysis.py -> results/ee/reanalysis.json"
    groups = defaultdict(list)
    members = 0
    above = 0
    above_gs = 0
    target_hits = 0
    for c in d["cases"]:
        for m, b in c["branches"].items():
            br = pr.BranchResult(**b)
            groups[(c["level_hPa"], c["latitude"], c["wind_mode"], int(m))].append((c, br))
            members += 1
            mk = (
                f"obs.member.{c['dataset']}.{c['season']}.{c['level_hPa']}."
                f"{int(c['latitude'])}N.{c['wind_mode']}.m{m}"
            )
            mwin = f"{c['dataset']} DJF {c['season']}, {c['level_hPa']} hPa, {c['latitude']:.0f} N"
            ledger[f"{mk}.peak_to_background"] = _entry(br.peak_to_background, "1", src, mwin)
            ledger[f"{mk}.separable"] = _entry(br.separable, "bool", src, mwin)
            ledger[f"{mk}.ground_stationary"] = _entry(br.ground_stationary, "bool", src, mwin)
            ledger[f"{mk}.target_detected"] = _entry(br.target_detected, "bool", src, mwin)
            target_hits += br.target_detected
            if br.separable:
                above += 1
                above_gs += br.ground_stationary
    base = next(c for c in d["cases"] if c["level_hPa"] == 500 and c["latitude"] == 50.0)
    dw = base["branches"]["5"]["frequency_resolution_rad_s"]
    n_days = base["n_days"]
    base_freqs = np.arange(1, n_days // 2) * dw
    ledger["obs.speed_resolution_50N_m5"] = _entry(
        dw / 5 * A_EARTH * np.cos(np.deg2rad(50.0)),
        "m s^-1",
        src,
        f"{base['n_days']}-day record",
        note="one frequency bin, 2 pi / T, converted to a phase speed at m = 5",
    )
    n_usable = int(np.sum(np.array(base_freqs) > pr.MIN_FREQUENCY_BINS * dw))
    ledger["obs.peak_threshold_50N"] = _entry(
        pr.peak_threshold(n_usable),
        "1",
        "src/analysis/process_reanalysis.py::peak_threshold",
        f"{n_usable} usable frequency bins, 95% on the maximum",
    )
    ledger["obs.member_tests"] = _entry(members, "count", src, note="exact")
    ledger["obs.member_tests_above_threshold"] = _entry(above, "count", src, note="exact")
    ledger["obs.above_threshold_ground_stationary"] = _entry(above_gs, "count", src, note="exact")
    ledger["obs.false_positive_rate_null_pct"] = _entry(
        5.0,
        "%",
        "tests/test_process_reanalysis.py",
        "1000 records x m = 4-6, white and red noise",
        note="declared bound; measured 3.9% (white) and 4.7% (red) on 3000 trials",
    )
    crit = d.get("criterion", {})
    ledger["obs.ground_mean_removed_first"] = _entry(
        bool(crit.get("ground_mean_removed_before_shift", False)),
        "bool",
        src,
        note="time mean at each longitude removed in the ground frame before the frame shift",
    )
    ledger["obs.target.half_width_bins"] = _entry(
        crit.get("target_half_width_bins", float("nan")), "count", src, note="exact"
    )
    ledger["obs.target.member_detections"] = _entry(target_hits, "count", src, note="exact")
    noise = _load("target_noise.json")
    if noise is not None:
        nsrc = "scripts/ee_target_noise.py -> results/ee/target_noise.json"
        for kind, label in (("white", "white-noise"), ("red", "red-noise (lag-1 0.7)")):
            row = noise[kind]
            ledger[f"obs.target.false_positive_{kind}_pct"] = _entry(
                row["rate_pct"],
                "%",
                nsrc,
                f"{row['tests']} {label} tests ({row['records']} records x m = 4-6)",
                uncertainty=row["binomial_se_pct"],
                note=(
                    f"measured, seed {noise['seed']}; "
                    f"declared bound {noise['declared_bound_pct']:.0f} %"
                ),
            )
    target_sep = {}
    for (lev, lat, wind, m), items in groups.items():
        target_sep[(lev, lat, wind, m)] = len(items) > 1 and all(
            br.target_detected for _, br in items
        )
        ledger[f"obs.target.{lev}.{int(lat)}N.{wind}.m{m}.separable"] = _entry(
            target_sep[(lev, lat, wind, m)],
            "bool",
            src,
            note="detected by the targeted test in every winter and reanalysis",
        )
    ledger["obs.target.any_separable"] = _entry(any(target_sep.values()), "bool", src)
    any_sep = defaultdict(bool)
    for (lev, lat, wind, m), items in groups.items():
        verdict = pr.separable_across([br for _, br in items])
        tag = f"obs.{lev}.{int(lat)}N.{wind}.m{m}"
        dsets = sorted({c["dataset"] for c, _ in items})
        win = (
            f"DJF 2013/14 and 2015/16, {'+'.join(dsets)}, {lev} hPa, {lat:.0f} N, {wind}-mean wind"
        )
        ledger[f"{tag}.separable"] = _entry(verdict["separable"], "bool", src, win)
        ledger[f"{tag}.c_intrinsic"] = _entry(
            verdict["c_intrinsic_m_s"],
            "m s^-1",
            src,
            win,
            uncertainty=verdict["c_intrinsic_unc_m_s"],
            note="peak of the westward moving-frame spectrum; a speed only if separable",
        )
        any_sep[(lev, lat, wind)] |= verdict["separable"]
    for (lev, lat, wind), v in any_sep.items():
        ledger[f"obs.{lev}.{int(lat)}N.{wind}.any_separable"] = _entry(v, "bool", src)
    ledger["obs.any_separable"] = _entry(
        any(any_sep.values()), "bool", src, "all levels, latitudes, winds"
    )

    # Correction winds and their observational spread.
    by = defaultdict(dict)
    for c in d["cases"]:
        by[(c["level_hPa"], c["latitude"], c["wind_mode"], c["season"])][c["dataset"]] = c[
            "ubar_m_s"
        ]
    for (lev, lat, wind, season), ds in by.items():
        for name, u in ds.items():
            ledger[f"obs.ubar.{lev}.{int(lat)}N.{wind}.{season}.{name}"] = _entry(u, "m s^-1", src)
        if len(ds) == 2:
            ledger[f"obs.ubar.{lev}.{int(lat)}N.{wind}.{season}.era5_minus_ncep"] = _entry(
                ds["era5"] - ds["ncep"], "m s^-1", src
            )
    spreads = [abs(v["era5"] - v["ncep"]) for v in by.values() if len(v) == 2]
    ledger["obs.ubar.max_dataset_spread"] = _entry(
        max(spreads), "m s^-1", src, note="ERA5 minus NCEP, largest |.|"
    )

    # Predictions at 50 N for comparison.
    h = _load("hough_dispersion.json")
    hrows = {(r["m"], r["n"]): r for r in h["rows"]} if h else {}
    for lat in (40, 50, 60):
        scale = A_EARTH * np.cos(np.deg2rad(lat))
        for m in (4, 5, 6):
            for n in range(m, m + 4):
                rh = -2 * OMEGA0 / (n * (n + 1.0)) * scale
                ledger[f"pred.{lat}N.m{m}n{n}.c_rh"] = _entry(
                    rh, "m s^-1", "closed form -2 Omega a cos(phi)/[n(n+1)]"
                )
                if (m, n) in hrows:
                    ledger[f"pred.{lat}N.m{m}n{n}.c_hough"] = _entry(
                        hrows[(m, n)]["c_ang_hough_rad_s"] * scale,
                        "m s^-1",
                        "scripts/ee_evp.py -> results/ee/hough_dispersion.json",
                        "eps = 8.8044",
                    )


def projection_entries(ledger: dict) -> None:
    """Legendre start projected onto Hough modes (scripts/ee_hough_projection.py)."""
    pj = _load("hough_projection.json")
    if pj is None:
        return
    src = "scripts/ee_hough_projection.py -> results/ee/hough_projection.json"
    for run_id, row in pj["runs"].items():
        k = f"proj.{run_id}"
        win = f"linear operator, eps = {row['lambs_parameter']:.4f}, truncation m + 60"
        second = row["by_energy"][0]
        ledger[f"{k}.energy_outside_pct"] = _entry(row["energy_outside_target_pct"], "%", src, win)
        ledger[f"{k}.second_mode_energy_pct"] = _entry(
            100 * second["energy_fraction"], "%", src, win, note=second["mode"]
        )
        ledger[f"{k}.second_mode_degree"] = _entry(
            int(second["mode"].rsplit(" ", 1)[1]), "1", src, win, note="dominant vorticity degree"
        )
        ledger[f"{k}.beat_period_pred_d"] = _entry(second["beat_period_days"], "d", src, win)
        ledger[f"{k}.amplitude_wobble_pred_pct"] = _entry(
            second["predicted_amplitude_wobble_rms_pct"], "%", src, win, note="45 N, a / sqrt(2)"
        )
        obs = row["observed"]
        ledger[f"{k}.beat_period_obs_d"] = _entry(
            obs["phase_residual_peak_period_days"],
            "d",
            src,
            "peak of the phase-residual spectrum, 20-day record, 45 N",
            note="resolution about a day (two to three beat cycles)",
        )


def window_entries(ledger: dict) -> None:
    w = _load("window_sensitivity.json")
    if w is None:
        return
    src = "scripts/ee_window_sensitivity.py -> results/ee/window_sensitivity.json"
    for run_id, row in w["runs"].items():
        k = f"run.{run_id}"
        win = (
            f"{row['window_days']}-day windows starting days "
            f"{row['window_starts_days'][0]}-{row['window_starts_days'][-1]}, 45 N slice"
        )
        ledger[f"{k}.window_agreement_min_pp"] = _entry(
            row["window_agreement_min_pp"], "pp", src, win
        )
        ledger[f"{k}.window_agreement_max_pp"] = _entry(
            row["window_agreement_max_pp"], "pp", src, win
        )
        ledger[f"{k}.window_gate_passes"] = _entry(
            row["window_gate_passes"], "1", src, win, note=f"of {row['window_count']}, exact"
        )
        ledger[f"{k}.phase_residual_rms_rad"] = _entry(
            row["phase_residual_rms_rad"], "rad", src, "full record, residual of linear phase fit"
        )
        ledger[f"{k}.amplitude_wobble_rms_pct"] = _entry(
            row["amplitude_wobble_rms_pct"], "%", src, "full record, m-coefficient modulus"
        )


def gap_entries(ledger: dict) -> None:
    """Why growth starts above the Rayleigh-Kuo threshold (scripts/ee_jet_gap.py)."""
    g = _load("jet_gap.json")
    if g is None:
        return
    src = "scripts/ee_jet_gap.py -> results/ee/jet_gap.json"
    win = "nondivergent modal EVP, m = 1-12, truncations 240/480/640"
    ft = g["flank_thresholds"]
    for side in ("poleward", "equatorward"):
        ledger[f"stab.gap.rk_S_{side}"] = _entry(
            ft[side]["S"], "1", src, note="closed form, one flank"
        )
        ledger[f"stab.gap.rk_lat_{side}_deg"] = _entry(ft[side]["lat_deg"], "deg", src)
    rev = [x for x in g["geometry"] if x.get("reversed")]
    ledger["stab.gap.fjortoft_permits_everywhere"] = _entry(
        all(x["fjortoft_permits"] and x["fjortoft_strong_permits"] for x in rev),
        "bool",
        src,
        f"{len(rev)} values of S from the Rayleigh-Kuo threshold to 0.165",
        note="textbook and strong forms, angular velocity",
    )
    ledger["stab.gap.noise_floor_s"] = _entry(
        g["noise_floor_s"], "s^-1", src, win, note="largest rate at S = 0.05 and 0.065 (stable)"
    )
    ledger["stab.gap.first_resolved_S"] = _entry(
        g["first_resolved_S_480_640"], "1", src, "rate changes < 0.1 % between degree 480 and 640"
    )
    ledger["stab.gap.last_unresolved_S"] = _entry(
        g["last_unresolved_S_480_640"], "1", src, "rate changes < 0.1 % between degree 480 and 640"
    )
    eqw = ft["equatorward"]["S"]
    below = [b for b in g["band"] if b["S"] < eqw]
    top = max(below, key=lambda b: b["max_rate_640_s"])
    ledger["stab.gap.max_rate_below_equatorward_s"] = _entry(
        top["max_rate_640_s"], "s^-1", src, win, note=f"at S = {top['S']}, not converged"
    )
    ledger["stab.gap.max_rate_below_equatorward_over_floor"] = _entry(
        top["max_rate_640_s"] / g["noise_floor_s"], "1", src, win
    )
    ledger["stab.gap.max_movement_below_equatorward_pct"] = _entry(
        100 * max(b["max_movement_480_640"] for b in below), "%", src, win
    )
    ledger["stab.gap.min_movement_below_equatorward_pct"] = _entry(
        100 * min(b["max_movement_480_640"] for b in below), "%", src, win
    )
    for b in g["band"]:
        k = f"stab.gap.S{b['S']:.4f}"
        ledger[f"{k}.max_rate_s"] = _entry(
            b["max_rate_640_s"], "s^-1", src, win, note=f"m = {b['m_at_max']}"
        )
        ledger[f"{k}.movement_480_640"] = _entry(b["max_movement_480_640"], "1", src, win)
        if b["resolved_m"] is not None:
            ledger[f"{k}.resolved_rate_s"] = _entry(
                b["resolved_max_rate_640_s"], "s^-1", src, win, note=f"m = {b['resolved_m']}"
            )
            ledger[f"{k}.resolved_m"] = _entry(b["resolved_m"], "1", src, win)
        per = {r["m"]: r for r in b["per_m"]}
        if 8 in per:
            ledger[f"{k}.m8_movement_240_480"] = _entry(per[8]["movement_240_480"], "1", src, win)
            ledger[f"{k}.m8_movement_480_640"] = _entry(per[8]["movement_480_640"], "1", src, win)
    for c in g.get("critical_layers", []):
        k = f"stab.gap.S{c['S']:.4f}.critical"
        lats = sorted(c["critical_lat_deg"])
        ledger[f"{k}.lat_equatorward_deg"] = _entry(
            lats[0], "deg", src, note=f"m = {c['m']}, degree 640"
        )
        ledger[f"{k}.lat_poleward_deg"] = _entry(
            lats[-1], "deg", src, note=f"m = {c['m']}, degree 640"
        )
        ledger[f"{k}.m"] = _entry(c["m"], "1", src)
    for x in g["geometry"]:
        if x.get("reversed"):
            k = f"stab.gap.S{x['S']:.4f}"
            ledger[f"{k}.reversed_width_deg"] = _entry(x["total_width_deg"], "deg", src)
            ledger[f"{k}.min_dQdy_over_beta"] = _entry(x["min_over_local_beta"], "1", src)
            ledger[f"{k}.reversed_regions"] = _entry(len(x["regions"]), "count", src, note="exact")


def beta_entries(ledger: dict) -> None:
    """Jet onset with the rotation rate, and so beta, varied (scripts/ee_jet_beta.py)."""
    j = _load("jet_beta.json")
    if j is None:
        return
    src = "scripts/ee_jet_beta.py -> results/ee/jet_beta.json"
    win = "nondivergent modal EVP, m = 1-12, truncations 240/480/640, Galewsky profile fixed"
    for fkey, tag in (("0.5", "half"), ("2", "double")):
        r = j["factors"].get(fkey)
        if r is None:
            continue
        k = f"stab.beta.{tag}"
        note = f"rotation rate x {fkey}"
        ledger[f"{k}.rk_S"] = _entry(r["rayleigh_kuo_S"], "1", src, note=f"{note}; closed form")
        ledger[f"{k}.rk_S_equatorward"] = _entry(
            r["flank_thresholds"]["equatorward"]["S"], "1", src, note=f"{note}; closed form"
        )
        ledger[f"{k}.grid_step"] = _entry(r["grid_step"], "1", src, note=note)
        ledger[f"{k}.first_resolved_S"] = _entry(
            r["first_resolved_S_480_640"], "1", src, win, note=f"{note}; < 0.1 % 480/640"
        )
        ledger[f"{k}.last_unresolved_S"] = _entry(
            r["last_unresolved_S_480_640"], "1", src, win, note=note
        )
        ledger[f"{k}.rk_over_first_resolved_pct"] = _entry(
            100 * r["rk_over_first_resolved"], "%", src, win, note=note
        )
        ledger[f"{k}.rk_over_last_unresolved_pct"] = _entry(
            100 * r["rayleigh_kuo_S"] / r["last_unresolved_S_480_640"], "%", src, win, note=note
        )
        ledger[f"{k}.first_resolved_S_over_factor"] = _entry(
            r["first_resolved_S_480_640"] / r["factor"],
            "1",
            src,
            win,
            note=f"{note}; the onset expressed at Earth's rotation rate",
        )
        ledger[f"{k}.last_unresolved_S_over_factor"] = _entry(
            r["last_unresolved_S_480_640"] / r["factor"],
            "1",
            src,
            win,
            note=f"{note}; expressed at Earth's rotation rate",
        )
        ledger[f"{k}.onset_m"] = _entry(r["onset_resolved_m"], "1", src, win, note=note)
        ledger[f"{k}.onset_rate_s"] = _entry(
            r["onset_resolved_rate_s"], "s^-1", src, win, note=note
        )
        ledger[f"{k}.noise_floor_s"] = _entry(
            r["noise_floor_s"], "s^-1", src, win, note=f"{note}; largest rate at 0.9 S_RK"
        )
        ledger[f"{k}.scan_points"] = _entry(len(r["band"]), "count", src, note="exact")
        ledger[f"{k}.scaling_max_rel_diff"] = _entry(
            r["scaling"]["max_rel_diff_rate_over_factor"],
            "1",
            src,
            win,
            note="rate / factor against the Earth scan at S / factor, degree 640",
        )


def depth_entries(ledger: dict) -> None:
    """The (2,4) free-surface answer over a range of mean depth (scripts/ee_depth_range.py)."""
    d = _load("depth_range.json")
    if d is None:
        return
    src = "scripts/ee_depth_range.py -> results/ee/depth_range.json"
    win = f"(m, n) = ({d['m']}, {d['n']}), Hough truncation {d['truncation']}"
    for r in d["rows"]:
        k = f"depth.H{int(round(r['H_m']))}"
        ledger[f"{k}.H_km"] = _entry(r["H_m"] / 1000.0, "km", src, note="exact")
        ledger[f"{k}.eps"] = _entry(r["eps"], "1", src, win)
        ledger[f"{k}.hough_slowing_pct"] = _entry(r["hough_slowing_pct"], "%", src, win)
        ledger[f"{k}.rh_over_hough_pct"] = _entry(r["rh_over_hough_pct"], "%", src, win)
        ledger[f"{k}.eqbaro_over_hough_pct"] = _entry(r["eqbaro_over_hough_pct"], "%", src, win)


def numerics_entries(ledger: dict) -> None:
    """Time-step and hyperdiffusion sensitivity (scripts/ee_numerics_sensitivity.py)."""
    n = _load("numerics_sensitivity.json")
    if n is None:
        return
    src = "scripts/ee_numerics_sensitivity.py -> results/ee/numerics_sensitivity.json"
    for wkey, w in n["windows"].items():
        win = f"fit days 0-{wkey[:-1]}, 45 N slice, m = 2"
        for run_id, v in w.items():
            k = f"num.{run_id}.{wkey}"
            ledger[f"{k}.c_ang"] = _entry(
                v["c_ang_rad_s"], "rad/s", src, win, uncertainty=v["c_ang_stderr_rad_s"]
            )
            ledger[f"{k}.residual_pp"] = _entry(
                v["residual_pp"], "pp", src, win, note="measured minus Hough slowing"
            )
            ledger[f"{k}.residual_over_se"] = _entry(v["residual_over_se"], "1", src, win)
            if "label" in v:
                ledger[f"{k}.change_c_ang_pct"] = _entry(
                    v["change_c_ang_pct"], "%", src, win, note=v["label"]
                )
                ledger[f"{k}.change_residual_pp"] = _entry(
                    v["change_residual_pp"], "pp", src, win, note=v["label"]
                )
                ledger[f"{k}.change_over_base_se"] = _entry(v["change_over_base_se"], "1", src, win)


def build() -> dict:
    ledger: dict = {}
    for fn in (
        hough_entries,
        eps_entries,
        run_entries,
        window_entries,
        projection_entries,
        ladder_entries,
        gap_entries,
        beta_entries,
        depth_entries,
        numerics_entries,
        reanalysis_entries,
    ):
        fn(ledger)
    return dict(sorted(ledger.items()))


def main() -> int:
    ledger = build()
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(ledger, indent=1) + "\n")
    print(f"{len(ledger)} ledger keys -> {LEDGER.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
