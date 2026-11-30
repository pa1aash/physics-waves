# EE scope contract

> **Erratum, 2026-11-30.** The first version of this file (commit 16d8f8a)
> quoted the I-00 m = 6 growth rate as 1.41 × 10⁻⁵ s⁻¹ and the nondivergent
> excess as +47%. Those were pre-ledger values from `docs/SOLVER_CORE_RESULTS.md`
> (which still carries 1.41 × 10⁻⁵ s⁻¹, from a different fit window). The
> ledger values, which govern, are 1.44 × 10⁻⁵ s⁻¹ (`run.I-00.sigma_m6`, fit
> days 2.50–5.00, `run.I-00.fit_window_start_d`, `run.I-00.fit_window_end_d`)
> and 43.8% (`stab.galewsky.nd_excess_pct_m6`). Row L1 below was already
> updated to these values in commit 0491f27; the essay quotes the ledger, not
> this file.

This file fixes what the Extended Essay may claim. It is drawn from the
repository as it stands on 2026-11-30, with no pod and no convergence campaign.
Where it and an older planning document disagree, this file governs the essay.

## Research question (default; the operator may overwrite)

> To what extent does the beta effect, through Rossby-wave propagation and the
> shear-instability threshold, account for the westward motion and instability
> of barotropic flow on a rotating sphere, as tested by spectral shallow-water
> computation and 500 hPa reanalysis?

The earlier default ("How does the beta effect govern both the westward
propagation of barotropic Rossby waves and the onset of barotropic instability
of a zonal jet on a rotating sphere, and does the computed propagation match
observed 500 hPa wave phase speeds?") is superseded by the amendment of
2026-11-30 and is kept here only so the change is traceable.

## The thesis

One mechanism, the beta effect (the poleward increase of the Coriolis
parameter, which gives the fluid a background potential-vorticity gradient), is
behind both phenomena:

- **Core.** Westward Rossby-wave propagation. Rossby–Haurwitz dispersion on the
  sphere, the Hough (free-surface) correction to it, the linear scaling of phase
  speed with rotation rate, and a test of the propagation against reanalysis
  after Doppler correction.
- **Secondary, compressed.** Barotropic instability of a zonal jet, which needs
  the jet's curvature to overturn beta so that the potential-vorticity gradient
  changes sign (Rayleigh–Kuo), and which in this jet family does not actually
  grow until well past that threshold (the shear ladder).

## What is claimed

1. A single mechanism carried from linear wave propagation to nonlinear shear
   instability in one solver (Dedalus v3, spectral on the sphere), one set of
   conventions, and one uncertainty budget (`results/ledger.json`).
2. One falsifiable reanalysis question: **after Doppler correction, is a
   westward barotropic branch separable at 500 hPa** at zonal wavenumbers 4–6
   near 50° N, in ERA5 and NCEP/NCAR, in the winters 2013/14 and 2015/16? The
   answer is reported either way; "not separable" is a finding
   (`docs/CONVENTIONS.md`, "Observational comparison: Doppler correction").

## What is not claimed

- **No new theory.** Every relation used is classical (Rossby 1939; Haurwitz
  1940; Longuet-Higgins 1968; Kuo 1949; Ripa 1983).
- **No verification campaign.** The blueprint's verification gate (V-01 … V-09
  across a resolution ladder) has not been run. The solver's credibility rests on
  the checks in `docs/SOLVER_CORE_RESULTS.md` (Williamson case 2 steady to
  round-off; P-17 against the independent Hough eigenvalue) and on the runs this
  pack adds, each compared with its own eigenvalue prediction.
- **No convergence study.** Every simulated number is at one resolution (L0 or
  L1). No Richardson extrapolation, no discretisation error bar from a ladder.
- **No baroclinic dynamics.** The model has one layer. Baroclinic conversion,
  which drives most observed mid-latitude eddies, is absent from it by
  construction; this matters for the reanalysis comparison (see
  `docs/ee/ALTERNATIVES.md`).
- **Stability growth rates are nondivergent modal rates.** They come from the
  nondivergent barotropic eigenvalue problem, not from the divergent
  shallow-water system the time integrations solve. They are an upper
  indication (see L1 below), not a prediction of the integrated growth rate.
- **H7 is a nondivergent-modal prohibition only.** Hayashi & Young (1987), the
  divergent-stability reference that would extend it, is treated as
  **unverified** for this essay: the repository holds its publisher abstract
  (`docs/literature/GAP_STATEMENT.md`, L5) but no full text, and no equation of
  it has been checked. So the stability statement is: "no normal mode of the
  nondivergent operator grows", and nothing about divergent or non-modal
  growth.

## Cut pod campaigns (limitations of this pack)

The pod (remote CPU) campaigns were cut. The repository does not hold a list
labelled "R1–R8"; it names one pod session, **Session R1** (`docs/COMPUTE.md`),
and the blueprint's risks R1–R8. The cut work, by what it would have produced:

| Label | Cut campaign | What it would have given | Consequence for the essay |
|-------|--------------|--------------------------|---------------------------|
| R1 | Pod timing calibration at L2/L3 (Session R1) | Measured cost of the resolution ladder | No L2/L3 numbers exist |
| R2 | Verification gate V-01, V-03 … V-09 | Error norms vs analytic and L3 reference solutions | Solver trust rests on V-02 and P-17 only |
| R3 | Convergence ladder L0/L1/L2 (V-07, P-17 at L1/L2) | Discretisation error bars and order of convergence | Simulated numbers carry no ladder-derived error bar |
| R4 | Full wavenumber sweep P-01 … P-07 at L1 | Dispersion curve from simulation at every n | Only the runs in `docs/COMPUTE.md` (EE section) exist |
| R5 | Full rotation sweep P-08 and P-12 (0.25 and 4 Ω₀) | Sixteen-fold Ω range | Ω range is 0.5–2 Ω₀ (four-fold) |
| R6 | Linearity and hyperdiffusion sensitivity (P-13 … P-16, P-18) | Amplitude and dissipation brackets | No dissipation-sensitivity bracket on phase speeds |
| R7 | Shear-ladder time integrations I-01 … I-09 | Nonlinear growth rates along the ladder | Ladder rests on the nondivergent EVP alone, plus I-00 |
| R8 | Reanalysis-profile jet I-10 and I-11/I-12 | Instability of an observed jet | Not attempted |

The labels R1–R8 in this table are this file's own, assigned to the cut work
so that the essay can refer to it; they are not the blueprint's risk register.

## Limitations carried from `docs/literature/GAP_STATEMENT.md`, with bounds

Each limitation is the gap statement's, in substance. The bound is what this
repository can say about its effect on the headline numbers; where it can say
nothing, that is written.

| # | Limitation (substance of GAP_STATEMENT) | Bounded effect on the headline results |
|---|------------------------------------------|----------------------------------------|
| L1 | The stability analysis is nondivergent; the jet it describes is not. Paldor, Shamir & Garfinkel (2020, abstract only) find nondivergent growth rates exceed shallow-water ones by more than 50% at 5–10 km depth. | Growth rates are biased high. In this repository the nondivergent modal rate for m = 6 is 2.07 × 10⁻⁵ s⁻¹ against 1.44 × 10⁻⁵ s⁻¹ fitted from the divergent nonlinear run I-00 over days 2.50–5.00: +44% (ledger keys `stab.galewsky.sigma_m6_evp`, `run.I-00.sigma_m6`, `stab.galewsky.nd_excess_pct_m6`). That is consistent with the published bias but is not a measurement of it (different perturbation, nonlinear, dissipative). The wave-side analogue, the free-surface slowing, is computed directly: 1.0–40.4% across m = 1–6, n = m–12 (`hough.slowing_min_pct`, `hough.slowing_max_pct`). |
| L2 | A normal-mode spectrum is not a stability proof; the linearised operator is non-normal, so transient growth is not excluded. H7 is a prohibition on modal growth. | Not bounded. No singular-vector or non-modal calculation was done. The permitted-but-quiet band S ∈ [0.073, 0.159 ± 0.010] (`stab.rk_S`, `stab.onset_S`) is "no growing normal mode", not "stable". |
| L3 | Initialised Rossby–Haurwitz waves may be unstable (Thuburn & Li 2000: wavenumber-4 wave breaks down with an e-folding time of order 1.3 days at large amplitude); phase speeds must be measured in a stated window before breakdown. | The runs here use 1 m s⁻¹ amplitude, far below the Williamson case-6 amplitude, and P-17's mode amplitude fell only 6.2% over 20 days (decay, not breakdown). Every fitted phase speed is quoted with its fit window and its amplitude change over that window (`run.*.amplitude_change_pct`). |
| L4 | The ε → 0 convergence rate is fitted over ε ∈ [10⁻⁶, 10⁻²], outside the range of the headline numbers (ε ≈ 8.80). | No effect on the headline slowings: they are computed directly at ε = 8.8044 by the eigenvalue solver, and the ε sweep (0.05–20) is a direct computation at each ε, not an extrapolation. The limitation bears only on any claim about the convergence rate itself, which this essay does not make. |
| L5 | Several sources are cited without full text read: Longuet-Higgins (1968) and Swarztrauber & Kasahara (1985) from bibliographic records; Ripa (1983), Hayashi & Young (1987) and Paldor et al. (2020) from abstracts. | Five sources. The Hough numbers do not depend on Longuet-Higgins' tables (they are recomputed and checked in the ε → 0 limit). The >50% bias figure (L1) and the H7 extension (Hayashi & Young) are the two places where an unread text carries weight; both are reported as indications, not calibrations. |
| L6 | The Rhines scale is an arrest scale, not a jet-spacing law. | No bearing: the Rhines scale is not used in this essay. |
| L7 | The sectoral-mode (n = m) departure is demonstrated but not claimed as new; no prior-art search could be completed. | Sectoral modes are slowed far less than their neighbours (e.g. 2.34% at (4,4) against 6.10% at (4,6); `hough.m4n4.slowing_pct`, `hough.m4n6.slowing_pct`). Reported as an observation of this calculation, not as a result. |

## Further limitations specific to this pack

- Single resolution per run (see "Not claimed").
- Reanalysis: daily sampling (Nyquist period 2 days), one 90-day winter per
  season, two seasons. The Doppler correction uses a single zonal-mean wind at
  one level; real Rossby waves feel a sheared, latitude-varying flow. The
  sensitivity of the result to analysis latitude and to the correction wind is
  in the ledger (`obs.500.40N.*`, `obs.500.60N.*`, `obs.500.50N.band.*`).
- ERA5 daily wind is not held locally; the ERA5 correction wind is the
  day-weighted mean of the three DJF monthly means.
