import pandas as pd
import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt
import numpy as np
import io

# Plots were implemented with help from AI.


def _column(df: pd.DataFrame, names: tuple[str, ...], description: str) -> np.ndarray:
    """Read a numeric column from an X-Plane log, trying several header spellings.

    X-Plane pads the Data Output headers to a fixed width, so the same field can
    appear as ``_Vind,_kias``, ``__Vind,_kias`` or ``Vind, kias`` depending on
    the log. Removing spaces and underscores makes the lookup case insensitive
    and independent of that padding.
    """
    normalized = {}
    for column in df.columns:
        key = "".join(ch for ch in str(column).lower() if ch not in " _")
        normalized.setdefault(key, column)

    for name in names:
        key = "".join(ch for ch in name.lower() if ch not in " _")
        if key in normalized:
            return df[normalized[key]].to_numpy(dtype=float)

    # Fall back to a partial match, for example when the header has an extra prefix.
    for name in names:
        key = "".join(ch for ch in name.lower() if ch not in " _")
        parts = [part for part in key.split(",") if part]
        for normalized_name, column in normalized.items():
            if all(part in normalized_name for part in parts):
                return df[column].to_numpy(dtype=float)

    raise KeyError(
        f"Could not find the {description} column. Tried {names}; "
        f"available columns: {list(df.columns)}"
    )


def _disturbance_start(t: np.ndarray, signal: np.ndarray, start_thresh: float = 0.05) -> float:
    """Return the time at which the disturbance begins."""
    detrended = signal - np.median(signal[:10])  # remove the pre-disturbance baseline
    peak_idx = int(np.argmax(np.abs(detrended)))
    start_idx = int(np.argmax(np.abs(detrended) > start_thresh * abs(detrended[peak_idx])))
    return t[max(start_idx - 1, 0)]


def trajectory_plot(df: pd.DataFrame):
    """Plot the 3D flight path from latitude, longitude and altitude."""
    lat = np.radians(_column(df, ("lat, deg",), "latitude"))
    lon = np.radians(_column(df, ("lon, deg",), "longitude"))
    z = _column(df, ("alt, ftmsl",), "altitude") * 0.3048  # ft -> m

    earth_radius = 6_371_000.0  # m
    x = earth_radius * (lon - lon[0]) * np.cos(lat[0])  # east (m)
    y = earth_radius * (lat - lat[0])                   # north (m)

    fig = plt.figure(figsize=(9, 7))
    ax = fig.add_subplot(111, projection="3d")
    ax.plot(x, y, z, lw=1.2)
    ax.scatter(x[0], y[0], z[0], c="green", s=60, label="Start")
    ax.scatter(x[-1], y[-1], z[-1], c="red", s=60, label="End")
    ax.set_xlabel("East [m]")
    ax.set_ylabel("North [m]")
    ax.set_zlabel("Altitude MSL [m]")
    ax.legend()
    plt.show()


def pitch_rate_plot(df: pd.DataFrame, window_s: float = 6.0,
                    band: float = 0.05, start_thresh: float = 0.05):
    """Pitch rate Q after a short elevator doublet.

    The oscillation must be heavily damped and settle within 0.5 to 2 seconds.
    """
    t = _column(df, ("real, time",), "time")
    q = _column(df, ("Q, rad/s",), "pitch rate")

    qd = q - np.median(q[:10])  # baseline before the disturbance
    t0 = _disturbance_start(t, q, start_thresh)
    peak = qd[int(np.argmax(np.abs(qd)))]

    t_rel = t - t0
    mask = (t_rel >= -1) & (t_rel <= window_s)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(t_rel[mask], qd[mask], "o-", ms=3, label="Q (baseline removed)")

    ax.axhspan(-band * abs(peak), band * abs(peak), color="gray", alpha=0.2,
               label=f"±{band * 100:.0f}% band")
    ax.axvspan(0.5, 2.0, color="green", alpha=0.08,
               label="Target: damped within 0.5-2 s")
    ax.axvline(0, color="k", lw=0.8)

    ax.set_xlabel("Time since disturbance start [s]")
    ax.set_ylabel("Q [rad/s]")
    ax.set_xlim(-1, window_s)
    ax.legend()
    ax.grid(alpha=0.3)
    plt.show()


def phugoid_plot(df: pd.DataFrame, window_s: float = 120.0,
                 start_thresh: float = 0.05):
    """Altitude and airspeed during the phugoid test.

    The aircraft trades height for speed and back over at least 60 to 120 s.
    The oscillations should flatten out slowly (light damping is sufficient).
    """
    t = _column(df, ("real, time",), "time")
    alt = _column(df, ("alt, ftmsl",), "altitude")
    airspeed = _column(
        df,
        ("Vind, kias", "Vind, keas", "Vtrue, ktas", "Vtrue, ktgs",
         "Vind, mph", "Vtrue, mphas", "Vtrue, mphgs", "ias, kt", "v_true, kt"),
        "airspeed",
    )

    t0 = _disturbance_start(t, airspeed, start_thresh)
    t_rel = t - t0
    mask = (t_rel >= -1) & (t_rel <= window_s)

    trim_alt = np.median(alt[:10])
    trim_speed = np.median(airspeed[:10])

    fig, axs = plt.subplots(2, 1, figsize=(10, 7), sharex=True)

    axs[0].plot(t_rel[mask], alt[mask], "o-", ms=3, color="tab:blue", label="Altitude")
    axs[0].axhline(trim_alt, color="k", lw=0.8, ls="--", label="Trim altitude")
    axs[0].axvline(0, color="k", lw=0.8, ls="--")
    axs[0].set_ylabel("Altitude [ft]")
    axs[0].legend()
    axs[0].grid(alpha=0.3)

    axs[1].plot(t_rel[mask], airspeed[mask], "o-", ms=3, color="tab:orange",
                label="Airspeed")
    axs[1].axhline(trim_speed, color="k", lw=0.8, ls="--", label="Trim airspeed")
    axs[1].axvline(0, color="k", lw=0.8, ls="--")
    axs[1].set_xlabel("Time since disturbance start [s]")
    axs[1].set_ylabel("Airspeed [kt]")
    axs[1].set_xlim(-1, window_s)
    axs[1].legend()
    axs[1].grid(alpha=0.3)

    plt.tight_layout()
    plt.show()


def dutch_roll_plot(df: pd.DataFrame, t_skip: float = 1.5, window_s: float = 20.0,
                    start_thresh: float = 0.05, zeta_min: float = 0.1,
                    period_range: tuple[float, float] = (1.0, 3.0)):
    """Yaw rate R and roll rate P after a rudder doublet.

    The oscillation (typically 1 to 3 s per cycle) must be positively damped.
    """
    t = _column(df, ("real, time",), "time")
    r = _column(df, ("R, rad/s",), "yaw rate")
    p = _column(df, ("P, rad/s",), "roll rate")

    # Remove the baseline using the median of the first 10 samples.
    r_detrended = r - np.median(r[:10])
    p_detrended = p - np.median(p[:10])

    t0 = _disturbance_start(t, r, start_thresh)  # start of the free decay

    fig, axs = plt.subplots(2, 1, figsize=(10, 7), sharex=True)

    axs[0].plot(t - t0, r_detrended, "o-", ms=3, label="Yaw rate (R)")
    axs[1].plot(t - t0, p_detrended, "o-", ms=3, color="tab:green",
                label="Roll rate (P)")

    for ax, name in zip(axs, ("R [rad/s]", "P [rad/s]")):
        ax.axvline(0, color="k", lw=0.8, ls="--")
        ax.set_ylabel(name)
        ax.grid(True, alpha=0.3)
        ax.legend()

    axs[1].set_xlabel("Time since disturbance start [s]")
    axs[1].set_xlim(-t_skip, window_s)

    plt.tight_layout()
    plt.show()


def roll_rate_plot(df: pd.DataFrame, window_s: float = 6.0,
                   start_thresh: float = 0.05):
    """Roll rate P after a 1 s aileron step input.

    The roll rate should fall back to almost zero immediately after release.
    """
    t = _column(df, ("real, time",), "time")
    p = _column(df, ("P, rad/s",), "roll rate")

    p_detrended = p - np.median(p[:10])  # remove the pre-disturbance baseline
    t0 = _disturbance_start(t, p, start_thresh)

    t_rel = t - t0
    mask = (t_rel >= -1) & (t_rel <= window_s)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(t_rel[mask], p_detrended[mask], "o-", ms=3, color="tab:green",
            label="P (baseline removed)")
    ax.axvline(0, color="k", lw=0.8, ls="--")

    ax.set_xlabel("Time since disturbance start [s]")
    ax.set_ylabel("Roll rate P [rad/s]")
    ax.set_xlim(-1, window_s)
    ax.legend()
    ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.show()


def spiral_mode_plot(df: pd.DataFrame, window_s: float = 30.0,
                     start_thresh: float = 0.05, fit_start_s: float = 5.0):
    """Roll angle during the spiral-mode test, with a doubling-time estimate.

    The aircraft is rolled to 10-15 deg and the controls are released. A slowly
    diverging spiral is allowed if the doubling time is at least 12 to 20 s.
    """
    t = _column(df, ("real, time",), "time")
    phi = _column(df, ("roll, deg", "Phi, deg"), "roll angle")

    phi_dev = phi - np.median(phi[:10])  # baseline before the disturbance
    t0 = _disturbance_start(t, phi, start_thresh)

    t_rel = t - t0
    mask = (t_rel >= -1) & (t_rel <= window_s)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(t_rel[mask], phi[mask], "o-", ms=3, color="tab:blue", label="Roll angle φ")
    ax.axhline(np.median(phi[:10]), color="k", lw=0.8, ls="--", label="Trim roll angle")
    ax.axvline(0, color="k", lw=0.8, ls="--")
    ax.set_xlabel("Time since disturbance start [s]")
    ax.set_ylabel("Roll angle φ [deg]")
    ax.set_xlim(-1, window_s)
    ax.legend()
    ax.grid(alpha=0.3)

    # Estimate the doubling time from the envelope of |roll angle| after the
    # initial roll input. Fit ln(amplitude) = ln(A0) + t * ln(2) / T2.
    fit = mask & (t_rel >= fit_start_s)
    t_fit = t_rel[fit]
    amplitude = np.abs(phi_dev[fit])
    doubling_time = np.nan

    if t_fit.size >= 10 and amplitude.max() > 1e-6:
        valid = amplitude > 0.05 * amplitude.max()
        if valid.sum() >= 10 and (t_fit[valid].max() - t_fit[valid].min()) > 1.0:
            envelope = np.maximum.accumulate(amplitude)[valid]
            slope, _ = np.polyfit(t_fit[valid], np.log(envelope), 1)
            if slope > 0:
                doubling_time = np.log(2) / slope

    if np.isfinite(doubling_time):
        status = f"Doubling time ≈ {doubling_time:.1f} s\n(requirement: ≥ 12-20 s)"
        color = "tab:green" if doubling_time >= 20 else (
            "tab:orange" if doubling_time >= 12 else "tab:red"
        )
    else:
        status = "No divergence observed\n(angle converges or stays constant)"
        color = "tab:green"

    ax.text(0.02, 0.95, status, transform=ax.transAxes, va="top", color=color,
            bbox=dict(boxstyle="round", facecolor="white", edgecolor=color, alpha=0.9))

    plt.tight_layout()
    plt.show()


TEST_PLOTS = {
    "Short-Period": [trajectory_plot, pitch_rate_plot],
    "Phugoid": [trajectory_plot, phugoid_plot],
    "Dutch-Roll": [trajectory_plot, dutch_roll_plot],
    "Roll-Subsidence": [trajectory_plot, roll_rate_plot],
    "Spiral-Mode": [trajectory_plot, spiral_mode_plot],
}


def create_plots(test: str, xplane_logs: str):
    df = pd.read_csv(io.StringIO(xplane_logs), sep=r"\s*\|\s*",
                     skipinitialspace=True, engine="python")
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]  # drop empty last column

    # Run the plots required for this test.
    for plot in TEST_PLOTS[test]:
        plot(df)
