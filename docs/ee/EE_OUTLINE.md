# EE outline

Skeleton only: headings, word budget, one-line claim bullets. No essay prose.
Every claim cites `results/ledger.json` as `value [L:key]` (checked by
`scripts/ledger_trace.py`). Research question and scope: `docs/EE_SCOPE.md`.

Criteria: **A** focus and method · **B** knowledge and understanding ·
**C** critical thinking · **D** presentation · **E** engagement (reflections,
assessed from the Reflections on Planning and Progress Form, not the essay body).

## Word budget

| § | Heading | Criteria | Words |
|---|---------|----------|------:|
| 1 | Introduction and research question | A | 300 |
| 2 | The beta effect: theory | B | 650 |
| 3 | Method | A, B | 550 |
| 4 | Results I — wave propagation | B, C | 650 |
| 5 | Results II — the reanalysis test | B, C | 550 |
| 6 | Results III — jet instability (compressed) | B, C | 400 |
| 7 | Evaluation | C | 400 |
| 8 | Conclusion | A, C | 200 |
| | **Total** | | **3700** |

Figures, tables, captions, equations, references and appendices are outside the
word count. Presentation (D) is carried by the six figures and four tables
(`docs/ee/captions.md`, `docs/ee/tables/`).

## 1. Introduction and research question (A) — 300

- Research question as fixed in `docs/EE_SCOPE.md` (operator may overwrite).
- Thesis: one mechanism (beta) behind westward propagation and the onset of jet instability.
- Scope: one solver, one uncertainty budget; no new theory, no convergence study (`docs/EE_SCOPE.md`).
- What a negative observational answer would mean: separable westward branch found: no [L:obs.any_separable].
- [OPERATOR: reflection] (why this topic; personal engagement)

## 2. The beta effect: theory (B) — 650

- Background PV gradient from the poleward increase of f; westward drift of a PV anomaly.
- Rossby–Haurwitz relation on the sphere; (2, 4) mode: −7.29e-06 rad s⁻¹ [L:hough.m2n4.c_ang_rh].
- Free surface and Lamb's parameter, 8.8044 [L:hough.eps_earth]: Hough modes are slower.
- Size of the slowing at Earth's ε: 0.98% [L:hough.slowing_min_pct] to 40.4% [L:hough.slowing_max_pct] over m = 1–6, n = m–12.
- Sectoral modes slowed least: 2.34% [L:hough.m4n4.slowing_pct] at (4, 4) against 6.10% [L:hough.m4n6.slowing_pct] at (4, 6).
- Textbook closed form overstates the slowing: 30.6% [L:eps.m2n4.equiv_barotropic_slowing_pct_earth] against 15.8% [L:hough.m2n4.slowing_pct].
- Doppler shift: c_ground = ū + c_intrinsic; stationary wave when the two cancel.
- Instability: Rayleigh–Kuo (necessary), Ripa (sufficient); jet curvature against beta.
- Rayleigh–Kuo threshold for the Galewsky family: S = 0.0688 [L:stab.rk_S]; Ripa coincides, S = 0.0688 [L:stab.ripa_S].

## 3. Method (A, B) — 550

- Spectral shallow-water solver on the sphere; why spectral (`docs/ee/JUSTIFICATION.md`).
- Solver trust: same mode at L0 and L1, slowing 15.72% [L:run.P-17.slowing_pct] and 15.72% [L:run.P-10.slowing_pct].
- Single-harmonic runs at 1 m s⁻¹; Nyquist cadence floor enforced on the run path.
- Gate: simulated vs Hough slowing within 0.1 pp [L:run.gate_pp], fixed before the runs.
- Stability: nondivergent EVP at truncation 240/480; shear ladder of 32 [L:stab.ladder_points] values of S.
- Growth-rate fit on eddy enstrophy, I-00, days 2.50 [L:run.I-00.fit_window_start_d] to 5.00 [L:run.I-00.fit_window_end_d].
- Reanalysis: ERA5 and NCEP/NCAR, DJF 2013/14 and 2015/16, 500 hPa (250 hPa NCEP only).
- Hayashi decomposition in the frame of the zonal-mean wind; declared criterion, null false-positive rate at most 5% [L:obs.false_positive_rate_null_pct].
- Sensitivities declared in advance: latitude 40/50/60° N; zonal-mean vs band-mean correction wind.

## 4. Results I — wave propagation (B, C) — 650

- Westward, and slowed by the free surface: P-10 measured 15.72% [L:run.P-10.slowing_pct] slower than Rossby–Haurwitz.
- Hough predicts 15.77% [L:run.P-10.hough_slowing_pct]; agreement 0.051 pp [L:run.P-10.agreement_pp].
- Speed: −6.146e-06 rad s⁻¹ [L:run.P-10.c_ang], fit standard error 1.4e-09 rad s⁻¹ [L:run.P-10.c_ang#unc].
- Linear regime: amplitude change over the fit window −1.7% [L:run.P-10.amplitude_change_pct] (no breakdown).
- Degree dependence: n = 5 started from the Hough eigenvector (P-04-H) agrees to 0.00017 pp [L:run.P-04-H.agreement_pp], and in all six 15-day windows (6 [L:run.P-04-H.window_gate_passes] of 6; largest 0.00023 pp [L:run.P-04-H.window_agreement_max_pp]). Its Legendre start (P-04, diagnostic only) gave 0.045 pp [L:run.P-04.agreement_pp] over the full window but passed in no 15-day window.
- Gate failure and its cause: started from a Legendre harmonic, n = 3 disagrees by 0.165 pp [L:run.P-02.agreement_pp] and twice-Earth rotation by 0.40 pp [L:run.P-11.agreement_pp]. A Legendre harmonic is not a Hough mode: 2.0% [L:proj.P-02.energy_outside_pct] (P-02) and 14.8% [L:proj.P-11.energy_outside_pct] (P-11) of its energy sits mainly in the Rossby mode two degrees up, predicting beats of 6.66 d [L:proj.P-02.beat_period_pred_d] and 9.92 d [L:proj.P-11.beat_period_pred_d], observed at 6.67 d [L:proj.P-02.beat_period_obs_d] and 10.0 d [L:proj.P-11.beat_period_obs_d]. Restarted from the Hough eigenvector, both pass, at 0.0002 pp [L:run.P-02-H.agreement_pp] and 0.0029 pp [L:run.P-11-H.agreement_pp], in all six 15-day windows (LIMITATIONS L9, L16).
- Rotation: from the three Hough-start runs (all gate-passing) the speed scales as Ω to the power 0.655 [L:omega.loglog_slope_hough_start], matching the Hough eigenvalues' 0.655 [L:omega.loglog_slope_hough_start_eig]: not linear. The Legendre-start family gave 0.659 [L:omega.loglog_slope] (with failed P-11); its two passing members alone gave 0.819 [L:omega.loglog_slope_gated], a local slope over half to once Earth's rotation.
- Beta ∝ Ω gives c ∝ Ω only for a rigid lid; ε ∝ Ω² adds slowing: speed falls from 0.956 [L:omega.c_over_rh_max] to 0.596 [L:omega.c_over_rh_min] of Rossby–Haurwitz.
- Gate (Legendre start): P-09 passes at 0.089 pp [L:run.P-09.agreement_pp]; P-11 fails at 0.40 pp [L:run.P-11.agreement_pp]. Hough start: P-04-H 0.00017 pp [L:run.P-04-H.agreement_pp], P-09-H 0.0007 pp [L:run.P-09-H.agreement_pp], P-10-H 0.0004 pp [L:run.P-10-H.agreement_pp], P-11-H 0.0029 pp [L:run.P-11-H.agreement_pp].
- Figures 1–3; `docs/ee/tables/table_waves.csv`, `table_hough.csv`.

## 5. Results II — the reanalysis test (B, C) — 550

- Headline: no westward branch separable at 500 hPa near 50° N, m = 4–6: m = 5 separable: no [L:obs.500.50N.zonal.m5.separable].
- Robust to latitude (40° N: no [L:obs.500.40N.zonal.any_separable]; 60° N: no [L:obs.500.60N.zonal.any_separable]).
- Robust to correction wind (band-mean: no [L:obs.500.50N.band.any_separable]) and level (250 hPa: no [L:obs.250.50N.zonal.any_separable]).
- 0 [L:obs.member_tests_above_threshold] of 78 [L:obs.member_tests] single tests pass once the ground-frame mean is removed first (the nine of the first analysis were all ground-stationary).
- Correction wind at 50° N: 13.8 m s⁻¹ [L:obs.ubar.500.50N.zonal.2013-14.era5] (ERA5, 2013/14); dataset spread at most 0.47 m s⁻¹ [L:obs.ubar.max_dataset_spread].
- Prediction for comparison: Hough (5, 6) at 50° N, −13.7 m s⁻¹ [L:pred.50N.m5n6.c_hough]; Rossby–Haurwitz −14.2 m s⁻¹ [L:pred.50N.m5n6.c_rh].
- Interpretation: a free m = 5 wave (−13.7 m s⁻¹ [L:pred.50N.m5n6.c_hough]) would itself be near-stationary in this wind (13.8 m s⁻¹ [L:obs.ubar.500.50N.zonal.2013-14.era5]), so stationarity cannot discriminate free from forced.
- Speed resolution 0.66 m s⁻¹ [L:obs.speed_resolution_50N_m5]; Figure 6; `table_reanalysis.csv`.

## 6. Results III — jet instability, compressed (B, C) — 400

- Instability permitted from S = 0.0688 [L:stab.rk_S]; growth begins only at S = 0.159 [L:stab.onset_S] (± 0.010 [L:stab.onset_S#unc]).
- Permitted-but-quiet band of width 0.091 [L:stab.permitted_band_width]: necessary is not sufficient.
- Galewsky jet: fastest m = 6 in the EVP [L:stab.galewsky.m_star_evp] and in the integration [L:run.I-00.m_star_fit].
- EVP rate 2.07e-05 s⁻¹ [L:stab.galewsky.sigma_m6_evp]; e-folding 0.56 d [L:stab.galewsky.efold_days_m6_evp].
- Integrated rate 1.44e-05 s⁻¹ [L:run.I-00.sigma_m6] ± 1.3e-06 s⁻¹ [L:run.I-00.sigma_m6#unc]; EVP higher by 43.8% [L:stab.galewsky.nd_excess_pct_m6].
- m = 6 vs m = 7 separated by 0.070% [L:stab.galewsky.m6_m7_gap_pct] in the EVP: not distinguishable.
- Figures 4–5; `table_stability.csv`.

## 7. Evaluation (C) — 400

- Uncertainty budget: `docs/ee/uncertainty_budget.csv`; the largest terms are unquantified (no resolution ladder).
- Limitations with effect sizes: `docs/ee/LIMITATIONS.md` (L1–L16; L16 is the S6 fit-window analysis).
- Alternatives for the reanalysis result: `docs/ee/ALTERNATIVES.md`.
- Most fragile result: named in `docs/ee/READY_S4.md`.
- Growth rates are nondivergent modal rates; H7 is a nondivergent-modal prohibition only.
- Methodological choices and their costs: `docs/ee/JUSTIFICATION.md`.
- [OPERATOR: reflection] (what you would do differently)

## 8. Conclusion (A, C) — 200

- Waves: the beta effect, with the free-surface correction, accounts for the simulated propagation of a Hough mode to within 0.003 pp [L:run.P-11-H.agreement_pp] at every rotation rate tried and in every fit window; a released Legendre harmonic agrees to a few tenths of a percentage point, the remainder being a beat with a second Rossby mode that the theory itself predicts (L16).
- Instability: beta sets the threshold S = 0.0688 [L:stab.rk_S]; growth needs more shear, S = 0.159 [L:stab.onset_S].
- Observation: no separable westward branch [L:obs.any_separable]; the test is answered in the negative at the levels tried.
- [OPERATOR: reflection] (final evaluation of the question)
