# Jet onset with beta varied, and the wave answer against depth

Evidence note for two analyses added on 2026-12-01. Citation convention as in
the rest of `docs/ee/`: `value [L:key]`; `scripts/ledger_trace.py` checks every
number here against `results/ledger.json`.

## 1. Jet onset at half and twice Earth's rotation rate (`scripts/ee_jet_beta.py`)

The Galewsky profile is held fixed in physical units and the rotation rate is
halved or doubled, so beta halves or doubles. Same eigenvalue problem and
acceptance rule as `scripts/ee_jet_gap.py` (m = 1-12; a growth rate is resolved
when it changes by less than one part in a thousand between degrees 480 and 640).

| Rotation | Rayleigh-Kuo S | last S, no resolved growth | first S, resolved growth | mode m | threshold / first resolved |
|---|---|---|---|---|---|
| half | 0.0344 [L:stab.beta.half.rk_S] | 0.055 [L:stab.beta.half.last_unresolved_S] | 0.0575 [L:stab.beta.half.first_resolved_S] | 1 | 59.8 % [L:stab.beta.half.rk_over_first_resolved_pct] |
| Earth | 0.0688 [L:stab.rk_S] | 0.11 [L:stab.gap.last_unresolved_S] | 0.115 [L:stab.gap.first_resolved_S] | 1 | (Earth scan) |
| twice | 0.138 [L:stab.beta.double.rk_S] | 0.22 [L:stab.beta.double.last_unresolved_S] | 0.225 [L:stab.beta.double.first_resolved_S] | 1 | 61.1 % [L:stab.beta.double.rk_over_first_resolved_pct] |

Grid steps at the onset: 0.0025 [L:stab.beta.half.grid_step] and 0.005
[L:stab.beta.double.grid_step]. At twice the rotation rate a uniform grid at the
onset step, from just above the threshold, exceeded the ten-minute limit per run,
so well below the onset the step is four times coarser (`GRIDS` in the script).

Result. The Rayleigh-Kuo threshold is exactly proportional to the rotation rate,
and every growth rate in both scans equals the factor times the Earth rate at
S / factor: the largest relative difference is 0 [L:stab.beta.half.scaling_max_rel_diff]
and 0 [L:stab.beta.double.scaling_max_rel_diff] (factors of 2 are exact in
floating point). The nondivergent problem is homogeneous of degree one in
(Omega, S), so this is required, and the scans confirm it. The onset therefore
moves with beta exactly as the Rayleigh-Kuo threshold does, and the ratio of the
two is a property of the jet shape. Because the twice-rate grid falls between
the Earth grid points, it narrows the Earth-equivalent onset to S between
0.11 [L:stab.beta.double.last_unresolved_S_over_factor] and 0.1125
[L:stab.beta.double.first_resolved_S_over_factor], so the threshold is at least 61.1 % [L:stab.beta.double.rk_over_first_resolved_pct]
of the onset shear at every rotation rate.

## 2. The (2,4) wave answer over a range of depth (`scripts/ee_depth_range.py`)

Kasahara (1976, Mon. Wea. Rev. 104, Table 1, p. 672) gives the equivalent height
of the external mode as 9525, 9717 and 9973 m for model tops at 18, 36 and 54 km,
and quotes 10.6 km [L:depth.H10600.H_km] from the Krakatoa pressure wave.

| H (km) | eps | Hough slowing | Rossby-Haurwitz / Hough |
|---|---|---|---|
| 8 [L:depth.H8000.H_km] | 11.01 [L:depth.H8000.eps] | 18.87 % [L:depth.H8000.hough_slowing_pct] | 123.3 % [L:depth.H8000.rh_over_hough_pct] |
| 9.525 [L:depth.H9525.H_km] | 9.243 [L:depth.H9525.eps] | 16.41 % [L:depth.H9525.hough_slowing_pct] | 119.6 % [L:depth.H9525.rh_over_hough_pct] |
| 10 [L:depth.H10000.H_km] | 8.804 [L:depth.H10000.eps] | 15.77 % [L:depth.H10000.hough_slowing_pct] | 118.7 % [L:depth.H10000.rh_over_hough_pct] |
| 10.6 [L:depth.H10600.H_km] | 8.306 [L:depth.H10600.eps] | 15.03 % [L:depth.H10600.hough_slowing_pct] | 117.7 % [L:depth.H10600.rh_over_hough_pct] |
| 12 [L:depth.H12000.H_km] | 7.337 [L:depth.H12000.eps] | 13.54 % [L:depth.H12000.hough_slowing_pct] | 115.7 % [L:depth.H12000.rh_over_hough_pct] |

Slowing values are magnitudes; the ledger stores them as negative percentages
(slower than Rossby-Haurwitz).
