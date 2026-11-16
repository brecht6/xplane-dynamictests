import pandas as pd
import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt
import numpy as np
import io

# plots were implemented with help from AI

def trajectplot(df: pd.DataFrame):
    lat = np.radians(df["__lat,__deg"].to_numpy())
    lon = np.radians(df["__lon,__deg"].to_numpy())
    z   = df["__alt,ftmsl"].to_numpy() * 0.3048        # ft -> m

    R = 6371000.0                                      # aardstraal (m)
    x = R * (lon - lon[0]) * np.cos(lat[0])            # oost (m)
    y = R * (lat - lat[0])                             # noord (m)

    fig = plt.figure(figsize=(9, 7))
    ax = fig.add_subplot(111, projection="3d")
    ax.plot(x, y, z, lw=1.2)
    ax.scatter(x[0],  y[0],  z[0],  c="green", s=60, label="start")
    ax.scatter(x[-1], y[-1], z[-1], c="red",   s=60, label="einde")
    ax.set_xlabel("Oost [m]")
    ax.set_ylabel("Noord [m]")
    ax.set_zlabel("Hoogte MSL [m]")
    ax.legend()
    plt.show()

def pitchrate_plot(df, window_s=6.0, band=0.05, start_thresh=0.05):
    t = df["_real,_time"].to_numpy()
    q = df["____Q,rad/s"].to_numpy()

    qd = q - np.median(q[:10])                       # baseline vóór de verstoring
    ipk = int(np.argmax(np.abs(qd)))
    i_hit = int(np.argmax(np.abs(qd) > start_thresh * abs(qd[ipk])))
    t0 = t[max(i_hit - 1, 0)]                        # start verstoring

    t_full = t - t0
    m_full = (t_full >= -1) & (t_full <= window_s)

    qp = qd[ipk]
    
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(t_full[m_full], qd[m_full], "o-", ms=3, label="Q (baseline afgetrokken)")
    
    ax.axhspan(-band*abs(qp), band*abs(qp), color="gray", alpha=0.2, label=f"±{band*100:.0f}% band")
    ax.axvspan(0.5, 2.0, color="green", alpha=0.08, label="doel: uitgedempt in 0,5–2 s")
    ax.axvline(0, color="k", lw=0.8)
    
    ax.set_xlabel("tijd sinds start verstoring [s]")
    ax.set_ylabel("Q [rad/s]")
    ax.set_xlim(-1, window_s)
    ax.legend()
    ax.grid(alpha=0.3)
    plt.show()


def dutchroll_plot(df, t_skip=1.5, window_s=20.0, start_thresh=0.05,
                   zeta_min=0.1, period_range=(1.0, 3.0)):
    t = df["_real,_time"].to_numpy()
    r = df["____R,rad/s"].to_numpy()          # yaw rate
    p = df["____P,rad/s"].to_numpy()          # roll rate

    # Remove baseline using the median of the first 10 samples
    r_detrended = r - np.median(r[:10])
    p_detrended = p - np.median(p[:10])
    
    # Detect disturbance start
    peak_idx = int(np.argmax(np.abs(r_detrended)))
    start_idx = int(np.argmax(np.abs(r_detrended) > start_thresh * abs(r_detrended[peak_idx])))
    t_a = t[max(start_idx - 1, 0)]      # start of free decay

    # Create figure and subplots
    fig, axs = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    
    # Plot yaw rate R
    axs[0].plot(t - t_a, r_detrended, "o-", ms=3, label="Yaw rate (R)")
    
    # Plot roll rate P
    axs[1].plot(t - t_a, p_detrended, "o-", ms=3, color="tab:green", label="Roll rate (P)")
    
    # Format axes
    for ax, name in zip(axs, ("R [rad/s]", "P [rad/s]")):
        ax.axvline(0, color="k", lw=0.8, ls="--")
        ax.set_ylabel(name)
        ax.grid(True, alpha=0.3)
        ax.legend()
        
    axs[1].set_xlabel("Time since disturbance start [s]")
    axs[1].set_xlim(-t_skip, window_s)
    
    plt.tight_layout()
    plt.show()

def plot_roll_rate(df: pd.DataFrame, window_s: float = 6.0, start_thresh: float = 0.05):
    t = df["_real,_time"].to_numpy()
    p = df["____P,rad/s"].to_numpy()

    # Remove baseline using the median of the first 10 samples
    p_detrended = p - np.median(p[:10])
    
    # Detect disturbance start and peak
    peak_idx = int(np.argmax(np.abs(p_detrended)))
    start_idx = int(np.argmax(np.abs(p_detrended) > start_thresh * abs(p_detrended[peak_idx])))
    t0 = t[max(start_idx - 1, 0)]  # Disturbance start time

    # Time relative to disturbance start and filtering mask
    t_rel = t - t0
    mask = (t_rel >= -1) & (t_rel <= window_s)

    # Create plot
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(t_rel[mask], p_detrended[mask], "o-", color="tab:green", ms=3, label="P (baseline corrected)")
    
    # Reference lines
    ax.axvline(0, color="black", lw=0.8, ls="--")
    
    # Axis labels and formatting
    ax.set_xlabel("Time since disturbance start [s]")
    ax.set_ylabel("Roll Rate P [rad/s]")
    ax.set_xlim(-1, window_s)
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()

# todo: add more plots
TEST_PLOTS = {
    "Short-Period": [trajectplot, pitchrate_plot],
    "Phugoid": [trajectplot],
    "Dutch-Roll": [trajectplot, dutchroll_plot],
    "Roll-Subsidence": [trajectplot, plot_roll_rate],
    "Spiral-Mode": [trajectplot],
}

def create_plots(test: str, xplane_logs: str):
    df = pd.read_csv(io.StringIO(xplane_logs), sep=r"\s*\|\s*", skipinitialspace=True, engine='python')
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]   # lege laatste kolom weg

    plots = TEST_PLOTS[test]

    # nodige plots uitvoeren
    for plot in plots:
        plot(df)