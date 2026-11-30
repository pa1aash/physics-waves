"""The six EE figures, each a question about the beta effect.

Physics first. (1) Does a Rossby wave's westward speed fall with degree as
``2 Omega / [n(n+1)]`` says, and by how much does the free surface slow it?
(2) How does that slowing depend on Lamb's parameter? (3) Is the speed linear in
the rotation rate, as the beta effect requires? (4) Where, as the jet's
curvature grows against beta, does instability become permitted, and where does
it actually begin? (5) Which zonal wavenumber grows fastest on the Galewsky jet,
in the eigenvalue problem and in the time integration? (6) Is a westward branch
visible in 500 hPa reanalysis once the zonal-mean wind is removed?

House style from ``src/figures/style.py``. No text inside the axes beyond the
legend: every explanation is in ``docs/ee/captions.md``. Reads ``results/ee/``
and ``results/ledger.json``; writes ``figures/ee/EE<k>_<name>.pdf`` and a
provenance sidecar beside each.

Usage: ``python src/figures/ee_figures.py``
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EE = ROOT / "results" / "ee"
OUT = ROOT / "figures" / "ee"
OMEGA0 = 7.292e-05
A = 6371220.0


def _j(name):
    return json.loads((EE / name).read_text())


def _save(fig, name, runs, files, extra=None):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.pdf"
    fig.savefig(path)
    fig.savefig(path.with_suffix(".png"), dpi=200)
    plt.close(fig)
    style.provenance_sidecar(path, run_ids=runs, processed_files=files, extra=extra)
    print(path.relative_to(ROOT))


def _sim_points(ax, sim, x, y, yerr, what):
    """Simulation markers, split by initial condition and gate verdict.

    Legendre-start runs that pass the gate: open squares; that fail it: open
    triangles. Hough-mode starts (run IDs ending ``-H``): orange crosses if they
    pass, orange filled triangles if they fail. The legend carries the
    distinction; nothing else is drawn.
    """
    groups = (
        ("Legendre start, gate passed", False, True, "s", dict(mfc="none", mec="k", ms=6)),
        ("Legendre start, gate failed", False, False, "^", dict(mfc="none", mec="k", ms=6)),
        ("Hough-mode start, gate passed", True, True, "x", dict(mec="C1", ms=7, mew=1.5)),
        ("Hough-mode start, gate failed", True, False, "^", dict(mfc="C1", mec="C1", ms=6)),
    )
    for label, hough_start, passed, marker, style_kw in groups:
        rows = [
            r
            for r in sim
            if r["run_id"].endswith("-H") == hough_start and bool(r["gate_pass"]) == passed
        ]
        if not rows:
            continue
        ax.errorbar(
            [x(r) for r in rows],
            [y(r) for r in rows],
            yerr=[yerr(r) for r in rows],
            fmt=marker,
            ecolor=style_kw.get("mec", "k"),
            label=f"simulation{what}, {label}",
            **style_kw,
        )


def fig1_dispersion(h, runs):
    fig, ax = plt.subplots(figsize=style.figure_size("single"))
    n = np.linspace(1, 12.5, 300)
    ax.plot(n, 1e6 * 2 * OMEGA0 / (n * (n + 1)), color="0.2", label="Rossby–Haurwitz (all m)")
    cmap = plt.get_cmap("viridis")
    for m in range(1, 7):
        rows = [r for r in h["rows"] if r["m"] == m]
        ax.plot(
            [r["n"] for r in rows],
            [-1e6 * r["c_ang_hough_rad_s"] for r in rows],
            "o",
            ms=3,
            color=cmap((m - 1) / 5),
            label=f"Hough, m = {m}",
        )
    sim = [r for r in runs["phase_runs"].values() if r.get("omega_s") == OMEGA0]
    _sim_points(
        ax,
        sim,
        lambda r: r["degree_n"],
        lambda r: -1e6 * r["measured_c_angular_rad_s"],
        lambda r: 1e6 * r["measured_stderr_rad_s"],
        " (m = 2)",
    )
    ax.set_yscale("log")
    ax.set_xlabel("spherical-harmonic degree n")
    ax.set_ylabel(r"westward angular phase speed $-c_{\rm ang}$ ($10^{-6}$ rad s$^{-1}$)")
    ax.set_ylim(0.5, 2000)
    ax.legend(ncol=1, frameon=False, loc="upper right", fontsize="x-small")
    _save(
        fig,
        "EE1_dispersion",
        [k for k, r in runs["phase_runs"].items() if r.get("omega_s") == OMEGA0],
        ["results/ee/hough_dispersion.json", "results/ee/runs.json"],
    )


def fig2_eps(e, runs):
    fig, ax = plt.subplots(figsize=style.figure_size("single"))
    eps = np.array([r["eps"] for r in e["rows"]])
    ax.plot(
        eps,
        [-100 * r["fractional_slowing"] for r in e["rows"]],
        "-o",
        ms=2.5,
        color="C0",
        label="Hough eigenvalue, (m, n) = (2, 4)",
    )
    ax.plot(
        eps,
        [-100 * r["equivalent_barotropic_slowing"] for r in e["rows"]],
        "--",
        color="0.4",
        label=r"closed form $-m/[n(n+1)+\varepsilon]$",
    )
    sim = [
        r for r in runs["phase_runs"].values() if r.get("degree_n") == 4 and "lambs_parameter" in r
    ]
    _sim_points(
        ax,
        sim,
        lambda r: r["lambs_parameter"],
        lambda r: -100 * r["measured_vs_nondivergent"],
        lambda r: 100 * r["measured_stderr_rad_s"] / abs(r["nondivergent_c_angular_rad_s"]),
        "",
    )
    ax.plot(
        [r["lambs_parameter"] for r in sim],
        [-100 * r["hough_vs_nondivergent"] for r in sim],
        "D",
        color="C0",
        ms=3,
        label=r"Hough at each run's $\varepsilon$",
    )
    ax.axvline(8.8044, color="C3", lw=0.8, ls=":", label=r"Earth, $\varepsilon$ = 8.80")
    ax.set_xscale("log")
    ax.set_xlabel(r"Lamb's parameter $\varepsilon = 4\Omega^2 a^2/(gH)$")
    ax.set_ylabel("slowing relative to Rossby–Haurwitz (%)")
    ax.legend(frameon=False)
    _save(
        fig,
        "EE2_eps_slowing",
        [r["run_id"] for r in sim],
        ["results/ee/eps_sweep.json", "results/ee/runs.json"],
    )


def fig3_omega(runs):
    sim = sorted(
        (
            r
            for r in runs["phase_runs"].values()
            if r.get("degree_n") == 4 and r.get("resolution") == "L1"
        ),
        key=lambda r: r["omega_s"],
    )
    fig, ax = plt.subplots(figsize=style.figure_size("single"))
    ratio = np.linspace(0, 2.2, 50)
    # Hough (2, 4) as a continuous function of rotation rate: eps scales as Omega^2.
    from src.solver import evp_hough

    r_curve = np.linspace(0.1, 2.2, 22)
    c_curve = [
        -evp_hough.angular_phase_speed(
            evp_hough.track_rossby_mode(2, 4, 8.8044 * r**2, 60), 2, OMEGA0 * r
        )
        for r in r_curve
    ]
    ax.plot(r_curve, 1e6 * np.array(c_curve), color="C0", lw=1.0, label="Hough, continuous in Ω")
    ax.plot(
        ratio,
        1e6 * 2 * OMEGA0 * ratio / 20,
        color="0.2",
        label=r"Rossby–Haurwitz, $2\Omega/[n(n+1)]$",
    )
    ax.plot(
        [r["omega_s"] / OMEGA0 for r in sim],
        [-1e6 * r["hough_c_angular_rad_s"] for r in sim],
        "o",
        color="C0",
        ms=4,
        label=r"Hough at each run's $\varepsilon$",
    )
    _sim_points(
        ax,
        sim,
        lambda r: r["omega_s"] / OMEGA0,
        lambda r: -1e6 * r["measured_c_angular_rad_s"],
        lambda r: 1e6 * r["measured_stderr_rad_s"],
        "",
    )
    ax.set_xlim(0, 2.2)
    ax.set_ylim(0, 22)
    ax.set_xlabel(r"rotation rate $\Omega/\Omega_0$")
    ax.set_ylabel(r"$-c_{\rm ang}$ ($10^{-6}$ rad s$^{-1}$)")
    ax.legend(frameon=False, loc="upper left", fontsize="small")
    _save(fig, "EE3_omega_scaling", [r["run_id"] for r in sim], ["results/ee/runs.json"])


def fig4_ladder(s, runs):
    fig, ax = plt.subplots(figsize=style.figure_size("single"))
    rows = s["rows"]
    S = np.array([r["shear_parameter_S"] for r in rows])
    sig = np.array([r["sigma_max_s"] if r["actually_grows"] else 0.0 for r in rows])
    grow = sig > 0
    ax.plot(
        S[grow],
        1e6 * sig[grow],
        "o",
        color="C0",
        ms=3.5,
        label="growing normal mode (nondivergent EVP)",
    )
    ax.plot(
        S[~grow],
        1e6 * sig[~grow],
        "o",
        mfc="none",
        mec="C0",
        ms=3.5,
        label="no resolved growing mode",
    )
    t = s["thresholds"]
    ax.axvline(
        t["rayleigh_kuo_S"], color="C3", ls="--", lw=0.9, label="Rayleigh–Kuo (= Ripa) threshold"
    )
    ax.axvline(t["growth_onset_S"], color="C2", ls=":", lw=1.1, label="bisected growth onset")
    g = {r["m"]: r for r in runs["galewsky"]["rows"]}[6]
    unc = max(
        g["sigma_fit_stderr_s"],
        0.5 * (g["window_sensitivity"]["max_s"] - g["window_sensitivity"]["min_s"]),
    )
    ax.errorbar(
        [1.0],
        [1e6 * g["sigma_fit_s"]],
        yerr=[1e6 * unc],
        fmt="D",
        color="k",
        ms=4,
        label="I-00 time integration, m = 6",
    )
    ax.set_xscale("log")
    ax.set_xlabel(r"shear parameter $S = u_{\max}\,/\,80$ m s$^{-1}$")
    ax.set_ylabel(r"growth rate $\sigma$ ($10^{-6}$ s$^{-1}$)")
    ax.legend(frameon=False, loc="upper left")
    _save(
        fig, "EE4_shear_ladder", ["I-00"], ["results/ee/shear_ladder.json", "results/ee/runs.json"]
    )


def fig5_galewsky(runs):
    g = runs["galewsky"]
    fig, ax = plt.subplots(figsize=style.figure_size("single"))
    ev = g["evp_by_m"]
    res = [e for e in ev if e["resolved"]]
    unr = [e for e in ev if not e["resolved"]]
    ax.plot(
        [e["m"] for e in res],
        [1e5 * e["sigma_s"] for e in res],
        "o-",
        color="C0",
        ms=4,
        label="nondivergent EVP, resolved",
    )
    ax.plot(
        [e["m"] for e in unr],
        [1e5 * e["sigma_s"] for e in unr],
        "o",
        mfc="none",
        mec="C0",
        ms=4,
        label="nondivergent EVP, not resolved",
    )
    rows = g["rows"]
    unc = [
        max(
            r["sigma_fit_stderr_s"],
            0.5 * (r["window_sensitivity"]["max_s"] - r["window_sensitivity"]["min_s"]),
        )
        for r in rows
    ]
    ax.errorbar(
        [r["m"] for r in rows],
        [1e5 * r["sigma_fit_s"] for r in rows],
        yerr=[1e5 * u for u in unc],
        fmt="s",
        mfc="none",
        mec="k",
        ecolor="k",
        ms=5,
        label="I-00 fit, days {:.2f}–{:.2f}".format(*(x / 86400 for x in rows[0]["fit_window_s"])),
    )
    ax.set_xlabel("zonal wavenumber m")
    ax.set_ylabel(r"growth rate $\sigma$ ($10^{-5}$ s$^{-1}$)")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False)
    _save(fig, "EE5_galewsky_growth", ["I-00"], ["results/ee/runs.json"])


def fig6_hayashi():
    from src.analysis import process_reanalysis as pr
    from src.analysis.spectral_decompose import hayashi_decompose

    lat = 50.0
    scale = A * np.cos(np.deg2rad(lat))
    fig, axes = plt.subplots(1, 3, figsize=style.figure_size("double", aspect=0.34), sharey=True)
    styles = {
        ("era5", "2013-14"): ("C0", "-"),
        ("era5", "2015-16"): ("C1", "-"),
        ("ncep", "2013-14"): ("C0", ":"),
        ("ncep", "2015-16"): ("C1", ":"),
    }
    ubars = []
    for (ds, season), (col, ls) in styles.items():
        t, _, z = pr.load_height(ds, season, 500, lat)
        ub = pr.zonal_mean_wind(ds, season, 500, lat, "zonal")
        ubars.append(ub)
        dec = hayashi_decompose(pr.doppler_to_moving_frame(z, t, ub, lat), t)
        k = min(dec["westward"].shape[1], dec["eastward"].shape[1])
        f = dec["frequencies_rad_s"][:k]
        use = f > pr.MIN_FREQUENCY_BINS * dec["frequency_resolution_rad_s"]
        for ax, m in zip(axes, pr.WAVENUMBERS, strict=False):
            c = -f[use] / m * scale
            ax.plot(
                c,
                dec["westward"][m][:k][use],
                color=col,
                ls=ls,
                lw=0.9,
                label=f"{ds.upper()} DJF {season}",
            )
    hough = {(r["m"], r["n"]): r for r in _j("hough_dispersion.json")["rows"]}
    for ax, m in zip(axes, pr.WAVENUMBERS, strict=False):
        ax.axvline(
            -np.mean(ubars), color="0.5", lw=0.8, ls="--", label=r"$-\bar u$ (ground-stationary)"
        )
        rh = -2 * OMEGA0 / ((m + 1) * (m + 2)) * scale
        ax.axvline(rh, color="C3", lw=0.9, label="Rossby–Haurwitz, n = m + 1")
        c_hough = hough[(m, m + 1)]["c_ang_hough_rad_s"] * scale
        ax.axvline(c_hough, color="C3", lw=0.9, ls="-.", label="Hough, n = m + 1")
        ax.set_xlabel(f"intrinsic phase speed, m = {m} (m s$^{{-1}}$)")
        ax.set_yscale("log")
        ax.set_xlim(-40, 0)
    axes[0].set_ylabel("westward power in the moving frame (m$^2$)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles, labels, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.30)
    )
    _save(
        fig,
        "EE6_hayashi_reanalysis",
        [],
        ["results/ee/reanalysis.json", "data/external (ERA5, NCEP/NCAR)"],
        extra={"latitude": lat, "level_hPa": 500, "wind": "zonal mean"},
    )


def main() -> int:
    style.apply_style()
    runs = _j("runs.json")
    fig1_dispersion(_j("hough_dispersion.json"), runs)
    fig2_eps(_j("eps_sweep.json"), runs)
    fig3_omega(runs)
    fig4_ladder(_j("shear_ladder.json"), runs)
    fig5_galewsky(runs)
    fig6_hayashi()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
