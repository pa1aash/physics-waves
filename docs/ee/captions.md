# Figure captions

Files are in `figures/ee/` (PDF for print, PNG for preview, `.pdf.json`
provenance sidecar). Figures carry no annotation inside the axes; everything a
reader needs is here. Each caption gives, in order: what the figure shows, the
data source, the uncertainty, and what the figure does not show.

## Figure 1 — `EE1_dispersion.pdf`

**Shows.** Westward angular phase speed against spherical-harmonic degree n.
The line is the rigid-lid Rossby–Haurwitz relation 2Ω/[n(n+1)], which is the
same for every zonal wavenumber m; the coloured points are the divergent Hough
eigenfrequencies at Earth's Lamb parameter 8.8044 [L:hough.eps_earth] for
m = 1–6. Simulations at m = 2 and Earth rotation are marked by initial
condition and gate verdict: open squares are Legendre-harmonic starts that pass
the gate (P-17 at L0, P-10 and P-04 at L1), the open triangle is the
Legendre start that fails it (P-02), and orange crosses are the same
configurations restarted from the Hough eigenvector (P-02-H, P-10-H, P-04-H),
which pass. Every Hough point lies below the line:
the free surface slows every mode, by between 0.98% [L:hough.slowing_min_pct]
and 40.4% [L:hough.slowing_max_pct], most at low degree.
**Source.** `results/ee/hough_dispersion.json` (`scripts/ee_evp.py`) and
`results/ee/runs.json` (`scripts/ee_runs.py`).
**Uncertainty.** Error bars are the standard error of the phase fit, smaller
than the symbols (for example 1.4e-09 rad s⁻¹ [L:run.P-10.c_ang#unc] on P-10's
speed). P-02 failed the 0.1 pp [L:run.gate_pp] Hough gate with a disagreement of
0.165 pp [L:run.P-02.agreement_pp] (**failed run, shown but not relied on**), and P-04 is included as a diagnostic only (its run
family was stopped after P-02; it passes over the full window but in no 15-day window); see `docs/ee/READY_S2.md`. Restarted from the Hough eigenvector, n = 3 agrees to 0.0002 pp [L:run.P-02-H.agreement_pp] and n = 5 to 0.00017 pp [L:run.P-04-H.agreement_pp], in all six 15-day windows. For Legendre starts the phase-fit standard error understates the true uncertainty: the start excites a second Rossby mode, and refitting over shorter windows moves the agreement by about a tenth of a percentage point (`docs/ee/LIMITATIONS.md`, L16).
**Does not show.** Any resolution-ladder error bar (none exists), any mode with
m other than 2 in simulation, or the meridional structure of the modes.

## Figure 2 — `EE2_eps_slowing.pdf`

**Shows.** How much the free surface slows the (m, n) = (2, 4) wave, as a
function of Lamb's parameter ε = 4Ω²a²/(gH), which measures how many
deformation radii fit on the sphere. The Hough slowing rises from 0.11%
[L:eps.m2n4.slowing_pct_at_eps_min] at the smallest ε swept to 29.2%
[L:eps.m2n4.slowing_pct_at_eps_max] at the largest. The dashed line is the
textbook equivalent-barotropic closed form −m/[n(n+1)+ε], which at Earth's ε
predicts 30.6% [L:eps.m2n4.equiv_barotropic_slowing_pct_earth] where the
eigenvalue gives 15.8% [L:hough.m2n4.slowing_pct]: the closed form roughly
doubles the slowing. Diamonds are the Hough values at the ε of each run;
open squares and the open triangle are the Legendre-start simulations (P-09 at
half, P-10 and P-17 at once, and P-11 at twice Earth's rotation rate; ε scales
as Ω²); orange crosses are the Hough-eigenvector starts at the same three rates
(P-09-H, P-10-H, P-11-H). **P-11 failed the Hough gate** (open triangle) and is
shown but not relied on; P-11-H passes at 0.0029 pp [L:run.P-11-H.agreement_pp].
**Source.** `results/ee/eps_sweep.json`, `results/ee/runs.json`.
**Uncertainty.** Eigenvalues are truncation-converged; simulation error bars
are the phase-fit standard error converted to a percentage, smaller than the
symbols, and understate the fit-window uncertainty (`docs/ee/LIMITATIONS.md`, L16).
**Does not show.** A change of mean depth H at fixed Ω (ε is varied here only
through the sweep and through Ω), or any mode other than (2, 4).

## Figure 3 — `EE3_omega_scaling.pdf`

**Shows.** The westward angular phase speed of the (2, 4) wave against rotation
rate, for half, once and twice Earth's rotation rate Ω₀. The straight line is
the rigid-lid Rossby–Haurwitz prediction, linear in Ω because beta is
proportional to Ω. The curve is the Hough eigenfrequency computed continuously
in Ω: because Lamb's parameter grows as Ω², the free-surface slowing grows with
rotation and the curve bends away from the line. The simulations follow the
curve, not the line. Open symbols are Legendre-harmonic starts (triangle: failed
the gate); orange crosses are Hough-eigenvector starts, all passing. From the
Hough starts the speed scales as Ω to the power 0.655
[L:omega.loglog_slope_hough_start] against 0.655
[L:omega.loglog_slope_hough_start_eig] for the Hough eigenvalues at the same
three rates (Legendre starts: 0.659 [L:omega.loglog_slope]), and falls from 0.956
[L:omega.c_over_rh_max] of the Rossby–Haurwitz speed at half rate to 0.596
[L:omega.c_over_rh_min] at twice the rate.
**Source.** Runs P-09, P-10, P-11 and P-09-H, P-10-H, P-11-H (`results/ee/runs.json`); the Hough curve is
computed in `src/figures/ee_figures.py` with `src/solver/evp_hough.py`
(truncation 60).
**Uncertainty.** Phase-fit standard errors, smaller than the symbols. P-11
fails the Hough gate: measured slowing 40.4% [L:run.P-11.slowing_pct] against
40.8% [L:run.P-11.hough_slowing_pct], a disagreement of 0.40 pp
[L:run.P-11.agreement_pp] against the 0.1 pp [L:run.gate_pp] gate; P-09 passes
at 0.089 pp [L:run.P-09.agreement_pp]. The Legendre-start exponent 0.659 [L:omega.loglog_slope] depends on the
failed P-11, and its two gate-passing members alone give 0.819
[L:omega.loglog_slope_gated], a local slope over half to once Earth's rotation. The quoted exponent
now rests on the three Hough starts, which pass in every 15-day window (worst
0.0035 pp [L:run.P-11-H.window_agreement_max_pp]); Legendre-start phase-fit
errors understate the fit-window uncertainty (`docs/ee/LIMITATIONS.md`, L9, L16).
**Does not show.** The cut quarter- and fourfold-rate members (P-08, P-12), or
any check that the trend is independent of resolution. Three points do not
establish the exponent; the exponent is a summary of these three runs, not a
power law.

## Figure 4 — `EE4_shear_ladder.pdf`

**Shows.** The fastest nondivergent modal growth rate of the Galewsky jet
family against the shear parameter S (the jet's peak speed over 80 m s⁻¹),
on 32 [L:stab.ladder_points] values of S. The dashed line is where the
potential-vorticity gradient first changes sign, S = 0.0688 [L:stab.rk_S]
(Rayleigh–Kuo; Ripa's sufficient condition coincides with it here). The dotted
line is the bisected onset of resolved growth, S = 0.159 [L:stab.onset_S].
Between them, instability is permitted but no normal mode grows. The diamond is
the m = 6 growth rate fitted from the time integration I-00 at S = 1.
**Source.** `results/ee/shear_ladder.json`; I-00 from `results/ee/runs.json`.
**Uncertainty.** The onset is uncertain by ±0.010 [L:stab.onset_S#unc]: near it the
resolved-growth verdict is not monotone in S (growth at S = 0.145
[L:stab.onset_first_growing_S], none at S = 0.165
[L:stab.onset_last_quiet_S]). The I-00 error bar is the larger of the slope
standard error and half the window-trim range.
**Does not show.** Divergent or non-modal (transient) growth. Growth rates are
nondivergent modal rates, biased high (`docs/ee/LIMITATIONS.md`, L1); a
point at zero means "no resolved growing normal mode", not "stable".

## Figure 5 — `EE5_galewsky_growth.pdf`

**Shows.** Growth rate against zonal wavenumber for the Galewsky jet (S = 1).
Filled circles: nondivergent modal rates that survive the resolution-doubling
filter; open circles: rates that do not. Squares: eddy-enstrophy growth rates
fitted from the time integration I-00 from day 2.50 [L:run.I-00.fit_window_start_d] to day 5.00 [L:run.I-00.fit_window_end_d] (the requested window clipped to the six-hourly snapshots). Both pick m = 6 as
the fastest ([L:stab.galewsky.m_star_evp], [L:run.I-00.m_star_fit]); the
eigenvalue rate exceeds the integrated one by 43.8%
[L:stab.galewsky.nd_excess_pct_m6] at m = 6.
**Source.** `results/ee/runs.json` (EVP at truncation 240/480; I-00 at L1).
**Uncertainty.** Fit error bars combine the slope standard error and the
window-trim range; at m = 6 the window-trim spread is 16.9%
[L:run.I-00.window_spread_pct_m6]. The EVP separates m = 6 from m = 7 by only
0.070% [L:stab.galewsky.m6_m7_gap_pct], far inside the formulation bias.
**Does not show.** A modal-to-modal comparison: the fitted rates are nonlinear,
from one perturbation, with hyperdiffusion acting, so the 43.8% [L:stab.galewsky.nd_excess_pct_m6] gap is
consistent with the published nondivergent bias but is not a measurement of it.

## Figure 6 — `EE6_hayashi_reanalysis.pdf`

**Shows.** Westward power of the 500 hPa height at 50° N in the frame moving
with the zonal-mean wind, against intrinsic phase speed, for m = 4, 5 and 6
(left to right), in ERA5 (solid) and NCEP/NCAR (dotted) for DJF 2013/14 (blue)
and 2015/16 (orange). Vertical lines: −ū (a ground-stationary pattern), and the
Rossby–Haurwitz and Hough intrinsic speeds of the gravest mid-latitude mode
n = m + 1. Under the declared criterion no westward branch is separable
[L:obs.500.50N.zonal.m5.separable], and with the ground-frame time mean
removed before the frame shift 0 [L:obs.above_threshold_ground_stationary]
above-threshold tests in the pack are ground-stationary.
**Source.** ERA5 (Hersbach et al. 2020) and NCEP/NCAR Reanalysis 1 (Kalnay et
al. 1996), `data/external/`; `src/analysis/process_reanalysis.py`.
**Uncertainty.** One frequency bin corresponds to 0.66 m s⁻¹
[L:obs.speed_resolution_50N_m5] at m = 5; the two reanalyses' correction winds
differ by at most 0.47 m s⁻¹ [L:obs.ubar.max_dataset_spread]. Each curve is a
single periodogram (no averaging), so individual bins scatter by a factor of
order e.
**Does not show.** The eastward branch, other latitudes or the band-mean wind
(all also not separable; `docs/ee/tables/table_reanalysis.csv`), 250 hPa, or
whether a stationary peak is a free or a forced wave.
