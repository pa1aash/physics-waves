# Viva notes — likely questions, by outline section

Questions only. No answers are scripted here; each question lists the ledger
keys (`results/ledger.json`) and files the operator should be ready to speak
from. Section numbers follow `docs/ee/EE_OUTLINE.md`.

## 1. Introduction and research question

1. Why the beta effect, and why treat waves and instability as one topic? — `docs/EE_SCOPE.md`
2. What exactly does "to what extent" mean in your question, and how would you know the extent was small? — [L:obs.any_separable], [L:run.P-10.agreement_pp]
3. Why a rotating sphere rather than a beta-plane? — [L:hough.slowing_max_pct]
4. What is new in this essay, and what is not? — `docs/EE_SCOPE.md`
5. Why is a negative reanalysis result still an answer to your question? — [L:obs.any_separable]
6. Who first derived the dispersion relation you test? — `docs/literature/GAP_STATEMENT.md`
7. Why not include baroclinic instability? — `docs/EE_SCOPE.md`
8. What would have made you change the research question? — [L:run.P-02.gate]
9. Which part of the question is answered most firmly, and which least? — [L:run.P-10.agreement_pp], [L:stab.onset_S]
10. Why 500 hPa specifically? — `docs/ee/JUSTIFICATION.md`

## 2. Theory

1. Derive the Rossby–Haurwitz phase speed from the barotropic vorticity equation. — [L:hough.m2n4.c_ang_rh]
2. Why is the wave westward, physically, in terms of potential vorticity? — [L:run.P-10.c_ang]
3. What is Lamb's parameter and why does it slow the wave? — [L:hough.eps_earth], [L:hough.m2n4.slowing_pct]
4. Why are sectoral modes slowed less than their neighbours? — [L:hough.m4n4.slowing_pct], [L:hough.m4n6.slowing_pct]
5. Why does the closed-form equivalent-barotropic estimate disagree with the Hough value? — [L:eps.m2n4.equiv_barotropic_slowing_pct_earth], [L:hough.m2n4.slowing_pct]
6. State the Rayleigh–Kuo criterion and explain why it is only necessary. — [L:stab.rk_S]
7. What does Ripa's theorem add, and why does it coincide with Rayleigh–Kuo here? — [L:stab.ripa_S], [L:stab.ripa_margin]
8. How is the jet's curvature competing with beta in the PV gradient? — [L:stab.rk_S]
9. What is a Doppler shift for a Rossby wave in a mean flow? — `docs/CONVENTIONS.md`
10. What is a stationary Rossby wave, and what would its intrinsic speed be? — [L:pred.50N.m5n6.c_rh], [L:obs.ubar.500.50N.zonal.2013-14.era5]

## 3. Method

1. Why a spectral method, and what does hyperdiffusion do to your phase speeds? — `docs/ee/JUSTIFICATION.md`
2. How do you know the solver is right? — [L:run.P-10.agreement_pp], `docs/SOLVER_CORE_RESULTS.md`
3. What is the Nyquist cadence floor and why did you enforce it on the run path? — [L:run.P-02.c_ang]
4. How was the phase speed fitted, and over what window? — [L:run.P-10.c_ang]
5. How was the growth rate fitted, and why that window? — [L:run.I-00.sigma_m6], [L:run.I-00.window_spread_pct_m6]
6. What does "resolved" mean in the eigenvalue problem? — [L:stab.galewsky.sigma_m9_evp]
7. Why did you choose that gate tolerance? — [L:run.gate_pp]
8. How does the Hayashi decomposition separate east from west? — `src/analysis/spectral_decompose.py`
9. How did you choose the separability threshold, and what is its false-positive rate? — [L:obs.false_positive_rate_null_pct]
10. Why two reanalyses and two winters? — [L:obs.ubar.max_dataset_spread]

## 4. Results I: wave propagation

1. How close is the simulated slowing to the Hough prediction at Earth's rotation? — [L:run.P-10.slowing_pct], [L:run.P-10.hough_slowing_pct]
2. Why did P-02 fail the gate, and why did you stop that family? — [L:run.P-02.agreement_pp], [L:run.P-02.agreement_pp_30N]
3. Is P-04 evidence or not? — [L:run.P-04.agreement_pp]
4. Is the phase speed linear in rotation rate? — [L:omega.loglog_slope], [L:omega.loglog_slope_hough]
5. Why should the Ω dependence not be exactly linear in a shallow-water model? — [L:omega.c_over_rh_min], [L:omega.c_over_rh_max]
6. What is the uncertainty on a simulated phase speed, and what is missing from it? — [L:run.P-10.c_ang]
7. Did the wave break down during the fit window? — [L:run.P-10.amplitude_change_pct]
8. How does the slowing change across degree and order? — [L:hough.slowing_min_pct], [L:hough.slowing_max_pct]
9. How do L0 and L1 compare for the same mode? — [L:run.P-17.slowing_pct], [L:run.P-10.slowing_pct]
10. What would a convergence study have added? — `docs/EE_SCOPE.md`

## 5. Results II: reanalysis

1. What did you find at 500 hPa near 50° N? — [L:obs.500.50N.zonal.m5.separable]
2. How many individual tests passed the threshold, and what were they? — [L:obs.member_tests_above_threshold], [L:obs.above_threshold_ground_stationary]
3. Why are ground-stationary peaks not evidence of a free westward branch? — [L:obs.above_threshold_ground_stationary]
4. Does the result depend on latitude? — [L:obs.500.40N.zonal.any_separable], [L:obs.500.60N.zonal.any_separable]
5. Does it depend on the correction wind? — [L:obs.500.50N.band.any_separable]
6. What happened at 250 hPa? — [L:obs.250.50N.zonal.any_separable]
7. How large is the observational uncertainty in the correction wind? — [L:obs.ubar.max_dataset_spread]
8. What does Rossby–Haurwitz predict for m = 5 at 50° N, and how does it compare with the mean wind? — [L:pred.50N.m5n6.c_rh], [L:pred.50N.m5n6.c_hough]
9. Could a slow eastward baroclinic wave appear westward after your correction? — `tests/test_process_reanalysis.py`
10. What data would make the test more powerful? — `docs/ee/LIMITATIONS.md`

## 6. Results III: jet instability

1. At what shear does instability first become permitted? — [L:stab.rk_S]
2. At what shear does a mode actually grow, and how certain is that? — [L:stab.onset_S], [L:stab.onset_first_growing_S], [L:stab.onset_last_quiet_S]
3. What happens in between, and does it mean the flow is stable? — [L:stab.permitted_band_width]
4. Which wavenumber grows fastest on the Galewsky jet? — [L:stab.galewsky.m_star_evp], [L:run.I-00.m_star_fit]
5. How much faster is the nondivergent modal rate than the simulated one, and why? — [L:stab.galewsky.nd_excess_pct_m6]
6. Can you distinguish m = 6 from m = 7? — [L:stab.galewsky.m6_m7_gap_pct]
7. How sensitive is the fitted growth rate to the window? — [L:run.I-00.window_spread_pct_m6]
8. What is the e-folding time, and is it physically reasonable for the atmosphere? — [L:stab.galewsky.efold_days_m6_evp]
9. Why does the growth onset flicker with S? — [L:stab.onset_S]
10. Where is the beta effect in the instability, concretely? — [L:stab.rk_S]

## 7. Evaluation

1. What is the single most fragile result in this essay? — `docs/ee/READY_S4.md`
2. What is the largest uncertainty in each headline number? — `docs/ee/uncertainty_budget.csv`
3. Which limitations could change your conclusion, and which could not? — `docs/ee/LIMITATIONS.md`
4. What alternative explanations did you consider for the reanalysis result? — `docs/ee/ALTERNATIVES.md`
5. Why should a reader trust numbers from a single resolution? — [L:run.P-17.slowing_pct], [L:run.P-10.slowing_pct]
6. What did the cut pod campaigns cost you? — `docs/EE_SCOPE.md`
7. Which sources did you not read in full, and does it matter? — `docs/EE_SCOPE.md`
8. Is the nondivergent bias in your growth rates a measurement? — [L:stab.galewsky.nd_excess_pct_m6]
9. What would falsify your thesis? — [L:obs.any_separable]
10. If you did it again, what would you change first? — [OPERATOR: reflection]

## 8. Conclusion

1. In one sentence, to what extent does the beta effect account for both phenomena?
2. Which result best supports the "single mechanism" claim? — [L:run.P-10.agreement_pp], [L:stab.rk_S]
3. What does the reanalysis result tell you about the choice of level? — [L:obs.250.50N.zonal.any_separable]
4. What is the next experiment? — `docs/EE_SCOPE.md`
5. How do your numbers compare with the published Galewsky results? — [L:run.I-00.sigma_m6]
6. What did you learn about verification versus validation? — [OPERATOR: reflection]
7. Why is the permitted-but-quiet band important? — [L:stab.permitted_band_width]
8. Is the Ω scaling a test of the beta effect or of the code? — [L:omega.loglog_slope]
9. What does "nondivergent modal prohibition" mean for H7? — `docs/EE_SCOPE.md`
10. What would you tell a reader who only reads the conclusion? — [OPERATOR: reflection]
