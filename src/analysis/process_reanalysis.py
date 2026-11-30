"""Pipeline stage 9: is a westward Rossby branch separable in reanalysis, after Doppler correction?

Physics first. The beta effect makes a Rossby wave travel **west relative to the
air** it lives in. The observed 500 hPa pattern also rides an eastward jet, so on
a fixed longitude grid it moves at

    c_ground = u_bar + c_intrinsic                  (docs/CONVENTIONS.md)

and its ground-relative motion is mostly eastward. The model predicts
``c_intrinsic`` in a resting fluid. The comparison this module makes is therefore
not "how fast does the pattern move", but: **in the frame that moves with the
zonal-mean wind, is there a westward-propagating branch at zonal wavenumbers
4-6, and if so, how fast does it go compared with Rossby-Haurwitz and Hough?**

**How the frame change is done.** A height field on one latitude circle,
``Z(lambda, t) = sum_m C_m(t) exp(i m lambda)``, seen from a frame rotating
eastward at angular rate ``alpha = u_bar / (a cos phi)`` has coefficients
``C_m(t) exp(i m alpha t)``. That is a pure frequency shift of ``m alpha`` at each
wavenumber: exactly the Doppler correction, applied to the field before the
space-time decomposition rather than to a phase speed afterwards. Then the
Hayashi decomposition (``src/analysis/spectral_decompose.py``, validated in
Session L6) splits the moving-frame field into eastward and westward branches.
A time high-pass filter is deliberately **not** used: it would keep eastward
baroclinic eddies, a different mechanism, mixed with any westward signal.

**What "separable" means, declared before any real data was decomposed.** At a
given (dataset, season, level, latitude, m), the westward branch is *separable*
when the peak of the westward moving-frame power at a nonzero frequency
(above two frequency-resolution bins) exceeds a running-median background by
more than the largest of ``K`` independent noise bins would with probability
0.05 (:func:`peak_threshold`; about 6.6 for a 90-day daily record). The
threshold is set on the maximum because the peak is searched for: a per-bin
95% point would flag pure noise most of the time. A (level, latitude, m) is reported as
having a separable branch only if that holds in **both** winters **and** both
reanalyses where both exist, and the peak frequencies agree within
``AGREEMENT_BINS`` frequency-resolution bins. Otherwise the finding is "not
separable", and per docs/CONVENTIONS.md that is reported as the result, not
worked around.

**Ground-stationary peaks.** A pattern fixed to the ground has moving-frame
speed exactly ``-u_bar``, so it lands on the westward branch after the
correction. Each peak is therefore also tagged ``ground_stationary`` when its
ground-relative frequency is within one resolution bin of zero. This tag was
added after the first decomposition of real data showed that every
above-threshold peak was of this kind; it does not change the declared
criterion, and it is reported as post hoc.

**Revision (second analysis).** Two changes were made after the first
decomposition, and both are recorded here so the first result can be told apart
from the second:

1. The time mean at each longitude is removed **in the ground frame, before the
   frame shift** (:func:`remove_ground_mean`). In the first analysis the mean was
   removed after the shift, so the winter-mean stationary pattern (forced and
   free alike) stayed in the spectrum at ``-u_bar`` and supplied every
   above-threshold peak. Removing it first means a peak can only come from a
   pattern that moves relative to the ground. The cost is stated plainly: a free
   wave that is exactly ground-stationary for the whole winter is removed too,
   and no single-level spectral method can separate it from a forced wave.
2. A **targeted test** of the prediction is added beside the search for the
   largest peak. At each m the westward moving-frame power is examined only in
   the bins within ``TARGET_HALF_WIDTH_BINS`` of the frequency the Hough
   eigenvalue predicts for the gravest mid-latitude mode ``(m, m + 1)``, and the
   threshold is set on the maximum over that small window with the same 95 %
   rule (:func:`peak_threshold`). Its false-positive rate on white and red noise
   is measured in ``tests/test_process_reanalysis.py``.

**What is still reported when a branch is not separable.** The power-weighted
mean westward moving-frame frequency in the band where Rossby-Haurwitz predicts
the wave, and the west/east power ratio, so the reader can see how close the
data came.

Units. ERA5 ``z`` is geopotential in m^2 s^-2 and is divided by ``g`` exactly once
(:data:`G0`, the WMO value ECMWF uses); NCEP ``hgt`` is already geopotential
height in metres and is not touched.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.analysis.spectral_decompose import hayashi_decompose

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "external"

A_EARTH = 6371220.0
OMEGA = 7.292e-05
G0 = 9.80665
DAY = 86400.0

SEASONS = {"2013-14": (2013, 2014), "2015-16": (2015, 2016)}
WAVENUMBERS = (4, 5, 6)
CONFIDENCE = 0.95
AGREEMENT_BINS = 2
MIN_FREQUENCY_BINS = 2
BAND_HALF_WIDTH_DEG = 10.0
TARGET_HALF_WIDTH_BINS = 2


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #


def _open(path):
    import xarray as xr

    return xr.open_dataset(path)


def load_height(dataset: str, season: str, level: int, latitude: float):
    """``(time_s, longitude_rad, Z)`` with ``Z`` in metres, ``(n_time, n_lon)``, DJF only."""
    y0, y1 = SEASONS[season]
    if dataset == "era5":
        if level != 500:
            raise FileNotFoundError("ERA5 daily height is held at 500 hPa only")
        ds = _open(DATA / f"era5_daily_z500_djf_{y0}-{y1}.nc")
        da = ds["z"].sel(pressure_level=float(level), latitude=float(latitude))
        z = np.asarray(da.values, dtype=float) / G0  # geopotential -> metres, once
        times = da["valid_time"].values
        lon = np.asarray(ds["longitude"].values, dtype=float)
    elif dataset == "ncep":
        parts, times = [], []
        for year, months in ((y0, (12,)), (y1, (1, 2))):
            ds = _open(DATA / f"hgt.{year}.nc")
            da = ds["hgt"].sel(level=float(level), lat=float(latitude))
            sel = da.where(da["time"].dt.month.isin(months), drop=True)
            parts.append(np.asarray(sel.values, dtype=float))  # already metres
            times.append(sel["time"].values)
            lon = np.asarray(ds["lon"].values, dtype=float)
        z = np.concatenate(parts, axis=0)
        times = np.concatenate(times)
    else:
        raise ValueError(f"unknown dataset {dataset!r}")
    time_s = (times - times[0]).astype("timedelta64[s]").astype(float)
    return time_s, np.deg2rad(lon), z


def zonal_mean_wind(
    dataset: str, season: str, level: int, latitude: float, mode: str = "zonal"
) -> float:
    """DJF-mean zonal wind, m/s, from the same dataset as the height field.

    ``mode="zonal"``: the zonal mean on the analysis latitude circle.
    ``mode="band"``: the cos-weighted mean over ``latitude +/- 10 deg``.
    ERA5 daily wind is not held, so the ERA5 value is the day-weighted mean of
    the three monthly means; NCEP's is the mean of the daily fields.
    """
    y0, y1 = SEASONS[season]
    if mode == "zonal":
        lats = np.array([latitude])
    elif mode == "band":
        lats = None
    else:
        raise ValueError(mode)

    def reduce(u2d, latvals):
        # u2d: (lat, lon) time-mean
        zonal = np.nanmean(u2d, axis=-1)
        w = np.cos(np.deg2rad(latvals))
        return float(np.sum(zonal * w) / np.sum(w))

    if dataset == "era5":
        ds = _open(DATA / "era5_monthly_djf_1991-2020_uvz_250-300-500.nc")
        u = ds["u"].sel(pressure_level=float(level))
        stamps = [f"{y0}-12-01", f"{y1}-01-01", f"{y1}-02-01"]
        days = np.array([31, 31, 29 if y1 % 4 == 0 else 28], dtype=float)
        if lats is None:
            u = u.sel(
                latitude=slice(latitude + BAND_HALF_WIDTH_DEG, latitude - BAND_HALF_WIDTH_DEG)
            )
        else:
            u = u.sel(latitude=lats)
        fields = np.stack([np.asarray(u.sel(valid_time=s).values, dtype=float) for s in stamps])
        mean = np.tensordot(days / days.sum(), fields, axes=1)
        return reduce(mean, np.asarray(u["latitude"].values, dtype=float))
    if dataset == "ncep":
        chunks, latvals = [], None
        for year, months in ((y0, (12,)), (y1, (1, 2))):
            ds = _open(DATA / f"uwnd.{year}.nc")
            u = ds["uwnd"].sel(level=float(level))
            if lats is None:
                u = u.sel(lat=slice(latitude + BAND_HALF_WIDTH_DEG, latitude - BAND_HALF_WIDTH_DEG))
            else:
                u = u.sel(lat=lats)
            u = u.where(u["time"].dt.month.isin(months), drop=True)
            chunks.append(np.asarray(u.values, dtype=float))
            latvals = np.asarray(u["lat"].values, dtype=float)
        mean = np.concatenate(chunks, axis=0).mean(axis=0)
        return reduce(mean, latvals)
    raise ValueError(dataset)


# --------------------------------------------------------------------------- #
# The physics: frame change and branch detection
# --------------------------------------------------------------------------- #


def remove_ground_mean(field: np.ndarray) -> np.ndarray:
    """Subtract the time mean at each longitude, in the ground frame.

    This removes the winter-mean stationary pattern before the frame shift, so
    that it cannot reappear in the moving frame at ``-u_bar``.
    """
    data = np.asarray(field, dtype=float)
    return data - data.mean(axis=0, keepdims=True)


def doppler_to_moving_frame(field: np.ndarray, time_s: np.ndarray, ubar: float, latitude: float):
    """Re-express ``Z(lambda, t)`` in the frame drifting east at ``u_bar``.

    ``C_m(t) -> C_m(t) exp(i m alpha t)``, ``alpha = u_bar / (a cos phi)``. A
    pattern moving at ground angular speed ``alpha + c`` moves at ``c`` in the new
    frame, which is the convention ``c_ground = u_bar + c_intrinsic``.
    """
    alpha = ubar / (A_EARTH * np.cos(np.deg2rad(latitude)))
    data = np.asarray(field, dtype=float)
    coef = np.fft.rfft(data, axis=1)
    m = np.arange(coef.shape[1])
    coef = coef * np.exp(1j * m[None, :] * alpha * time_s[:, None])
    return np.fft.irfft(coef, n=data.shape[1], axis=1)


def _background(power: np.ndarray, width: int = 9, passes: int = 5) -> np.ndarray:
    """Running median, then 1-2-1 smoothing: a red background a narrow peak cannot inflate."""
    half = width // 2
    padded = np.concatenate([np.repeat(power[:1], half), power, np.repeat(power[-1:], half)])
    # The median of an exponential variable is ln 2 times its mean; without this
    # correction the background is biased low by 31% and noise passes as signal.
    out = np.array([np.median(padded[i : i + width]) for i in range(power.size)]) / np.log(2.0)
    for _ in range(passes):
        p = np.concatenate([out[:1], out, out[-1:]])
        out = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
    return out


def peak_threshold(n_bins: int, confidence: float = CONFIDENCE) -> float:
    """Peak-to-background factor that the largest of ``n_bins`` noise bins rarely exceeds.

    "Rarely" means with probability ``1 - confidence``.

    A single periodogram bin of a red-noise process is ``background * X`` with
    ``X ~ chi2(2)/2``, i.e. exponential with unit mean, so ``P(X > x) = exp(-x)``.
    The search takes the maximum over every usable bin, so the threshold is set on
    that maximum: ``1 - (1 - exp(-x))^K = 1 - confidence``. Treating Hann-windowed
    bins as independent overcounts ``K`` and makes the test conservative.
    """
    return float(-np.log(1.0 - confidence ** (1.0 / max(n_bins, 1))))


def rh_angular_speed(m: int, n: int, omega: float = OMEGA) -> float:
    return -2.0 * omega / (n * (n + 1.0))


@dataclass
class BranchResult:
    m: int
    peak_frequency_rad_s: float
    peak_to_background: float
    separable: bool
    c_angular_rad_s: float
    c_m_s: float
    band_mean_c_angular_rad_s: float
    west_east_power_ratio: float
    frequency_resolution_rad_s: float
    ubar_m_s: float
    c_ground_m_s: float
    ground_stationary: bool
    target_frequency_rad_s: float = float("nan")
    target_peak_to_background: float = float("nan")
    target_threshold: float = float("nan")
    target_detected: bool = False
    target_bins: int = 0

    def as_dict(self) -> dict:
        return dict(self.__dict__)


def westward_branch(
    decomposition: dict,
    m: int,
    latitude: float,
    ubar: float = 0.0,
    predicted_c_ang: float | None = None,
) -> BranchResult:
    """Detect the westward branch at one wavenumber, per the declared criterion."""
    west = decomposition["westward"][m]
    # With an even record the Nyquist bin is counted on the eastward side only;
    # compare the two branches over the frequencies they share.
    k_max = min(west.size, decomposition["eastward"].shape[1])
    west = west[:k_max]
    east = decomposition["eastward"][m][:k_max]
    freqs = decomposition["frequencies_rad_s"][:k_max]
    dw = decomposition["frequency_resolution_rad_s"]
    usable = freqs > MIN_FREQUENCY_BINS * dw
    background = _background(west)
    ratio = np.where(usable, west / np.maximum(background, 1e-300), 0.0)
    k = int(np.argmax(np.where(usable, west, -np.inf)))
    peak_ratio = float(ratio[k])
    omega = float(freqs[k])
    if 0 < k < west.size - 1 and west[k] > 0:
        lo_, c, hi_ = (float(np.log(max(west[i], 1e-300))) for i in (k - 1, k, k + 1))
        den = lo_ - 2 * c + hi_
        if den < 0:
            off = 0.5 * (lo_ - hi_) / den
            if abs(off) <= 1:
                omega += off * float(freqs[k + 1] - freqs[k])
    c_ang = -omega / m
    # Band where Rossby-Haurwitz puts the wave for n = m .. m + 3.
    lo = m * abs(rh_angular_speed(m, m + 3))
    hi = m * abs(rh_angular_speed(m, m))
    band = usable & (freqs >= 0.5 * lo) & (freqs <= 1.5 * hi)
    if band.any() and west[band].sum() > 0:
        band_mean = -float(np.sum(freqs[band] * west[band]) / np.sum(west[band])) / m
    else:
        band_mean = float("nan")
    alpha = ubar / (A_EARTH * np.cos(np.deg2rad(latitude)))
    # Post hoc diagnostic (added after the first real-data decomposition, and
    # reported as such): a peak whose ground-relative frequency is within one
    # resolution bin of zero is a pattern fixed to the ground. Its moving-frame
    # speed is then -u_bar by construction, and it cannot be told apart from a
    # forced stationary wave by this analysis.
    ground_stationary = bool(abs(m * (alpha + c_ang)) <= dw)
    # Targeted test of the prediction: the largest ratio within a few bins of the
    # predicted moving-frame frequency, against the threshold for that window.
    t_freq, t_ratio, t_thr, t_det, t_bins = float("nan"), float("nan"), float("nan"), False, 0
    if predicted_c_ang is not None:
        t_freq = m * abs(predicted_c_ang)
        window = usable & (np.abs(freqs - t_freq) <= TARGET_HALF_WIDTH_BINS * dw + 1e-12 * dw)
        t_bins = int(window.sum())
        if t_bins:
            t_ratio = float(np.max(ratio[window]))
            t_thr = peak_threshold(t_bins)
            t_det = bool(t_ratio >= t_thr)
    return BranchResult(
        m=m,
        peak_frequency_rad_s=omega,
        peak_to_background=peak_ratio,
        separable=bool(peak_ratio >= peak_threshold(int(usable.sum()))),
        c_angular_rad_s=c_ang,
        c_m_s=c_ang * A_EARTH * np.cos(np.deg2rad(latitude)),
        band_mean_c_angular_rad_s=band_mean,
        west_east_power_ratio=float(west[usable].sum() / max(east[usable].sum(), 1e-300)),
        frequency_resolution_rad_s=float(dw),
        ubar_m_s=float(ubar),
        c_ground_m_s=float(ubar + c_ang * A_EARTH * np.cos(np.deg2rad(latitude))),
        ground_stationary=ground_stationary,
        target_frequency_rad_s=t_freq,
        target_peak_to_background=t_ratio,
        target_threshold=t_thr,
        target_detected=t_det,
        target_bins=t_bins,
    )


def analyse(
    field,
    time_s,
    ubar: float,
    latitude: float,
    wavenumbers=WAVENUMBERS,
    predicted: dict | None = None,
    ground_mean_removed: bool = True,
) -> dict:
    """Remove the ground-frame mean, Doppler-shift, decompose and test each wavenumber.

    ``predicted`` maps ``m`` to the predicted intrinsic angular phase speed (rad/s)
    for the targeted test. Pure function of arrays.
    """
    data = remove_ground_mean(field) if ground_mean_removed else np.asarray(field, dtype=float)
    moving = doppler_to_moving_frame(data, time_s, ubar, latitude)
    dec = hayashi_decompose(moving, time_s)
    predicted = predicted or {}
    return {m: westward_branch(dec, m, latitude, ubar, predicted.get(m)) for m in wavenumbers}


def synthetic_advected_field(
    m: int,
    c_intrinsic_ang: float,
    ubar: float,
    latitude: float,
    n_days: int = 90,
    n_lon: int = 144,
    baroclinic: tuple[int, float, float] | None = (6, 12.0, 2.0),
    amplitude: float = 1.0,
    noise: float = 0.0,
    seed: int = 0,
):
    """A daily-sampled latitude-circle field with one westward branch of known speed.

    The wave moves at ``c_intrinsic_ang`` relative to air advected at ``ubar``; an
    optional eastward "baroclinic" wave ``(m_b, ground speed m/s, amplitude)``
    rides along as the contaminant the Hayashi split must reject.
    """
    rng = np.random.default_rng(seed)
    lon = np.linspace(0, 2 * np.pi, n_lon, endpoint=False)
    t = np.arange(n_days) * DAY
    alpha = ubar / (A_EARTH * np.cos(np.deg2rad(latitude)))
    f = amplitude * np.cos(m * (lon[None, :] - (alpha + c_intrinsic_ang) * t[:, None]))
    if baroclinic:
        mb, cb, ab = baroclinic
        cb_ang = cb / (A_EARTH * np.cos(np.deg2rad(latitude)))
        f = f + ab * np.cos(mb * (lon[None, :] - cb_ang * t[:, None]) + 0.7)
    if noise:
        f = f + rng.normal(0, noise, f.shape)
    return t, lon, f


def separable_across(results: list[BranchResult]) -> dict:
    """The declared verdict for one (level, latitude, m) across winters and reanalyses.

    Separable only if every member is separable on its own **and** their peak
    frequencies agree to within ``AGREEMENT_BINS`` resolution bins. The returned
    speed is the mean over members and its uncertainty the half-range, combined
    in quadrature with half a frequency bin converted to a speed.
    """
    if not results:
        raise ValueError("no results to combine")
    freqs = np.array([r.peak_frequency_rad_s for r in results])
    dw = max(r.frequency_resolution_rad_s for r in results)
    agree = bool(np.ptp(freqs) <= AGREEMENT_BINS * dw)
    each = all(r.separable for r in results)
    speeds = np.array([r.c_m_s for r in results])
    m = results[0].m
    to_speed = (
        abs(results[0].c_m_s / results[0].c_angular_rad_s) if results[0].c_angular_rad_s else 0.0
    )
    resolution_term = 0.5 * dw / m * to_speed
    return {
        "m": m,
        "n_members": len(results),
        "each_separable": [bool(r.separable) for r in results],
        "frequencies_agree": agree,
        "separable": bool(each and agree),
        "c_intrinsic_m_s": float(speeds.mean()),
        "c_intrinsic_unc_m_s": float(np.hypot(0.5 * np.ptp(speeds), resolution_term)),
        "all_ground_stationary": all(r.ground_stationary for r in results),
    }
