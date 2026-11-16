import pandas as pd
import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import lsim, TransferFunction
from scipy.optimize import curve_fit
import io

def create_plots(xplane_logs: str):
    df = pd.read_csv(io.StringIO(xplane_logs), sep=r"\s*\|\s*", skipinitialspace=True, engine='python')
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]   # lege laatste kolom weg

    # 3d plot van vliegtraject
    trajectplot(df)
    
    # plot the pitch
    pitchrate_plot(df)

    # todo: add more plots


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

def pulse(t, peak=0.5, dur=0.3, t_start=0.0):
    x = (t - t_start) / dur
    return np.where((x >= 0) & (x <= 1), peak * 0.5 * (1 - np.cos(2*np.pi*x)), 0.0)

def sp_model(u, dt=0.005):
    def model(x, K, a, zeta, wn, c0, c1):
        xg = np.arange(0.0, x[-1] + dt, dt)              # vast, gelijkmatig raster voor lsim
        sys = TransferFunction([K, K*a], [1.0, 2*zeta*wn, wn**2])
        _, yg, _ = lsim(sys, U=u(xg), T=xg)
        return np.interp(x, xg, yg) + c0 + c1 * x        # terug naar de echte meettijden
    return model

def fit_sp(tw, qw, u, p0=(3, 1.5, 0.7, 5.0, 0, 0)):
    lo = [-200, 0.05, 0.05, 0.5, -0.1, -0.1]
    hi = [ 200, 20.0, 3.0, 40.0,  0.1,  0.1]
    p, _ = curve_fit(sp_model(u), tw, qw, p0=p0, bounds=(lo, hi), maxfev=40000)
    K, a, zeta, wn, c0, c1 = p
    sigma = zeta * wn
    wd = wn * np.sqrt(max(1 - zeta**2, 0))
    return dict(p=p, zeta=zeta, wn=wn, sigma=sigma, wd=wd, a=a,
                Td=2*np.pi/wd if wd > 0 else np.inf,
                tau=1/sigma, t_half=np.log(2)/sigma, ts=4/sigma)

def pitchrate_plot(df, window_s=6.0, band=0.05, start_thresh=0.05,
                   peak=0.5, dur=0.3, windows=(2, 3, 4, 6)):
    t = df["_real,_time"].to_numpy()
    q = df["____Q,rad/s"].to_numpy()

    qd = q - np.median(q[:10])                       # baseline vóór de verstoring
    qp = qd[int(np.argmax(np.abs(qd)))]
    i_hit = int(np.argmax(np.abs(qd) > start_thresh * abs(qp)))
    t0 = t[max(i_hit - 1, 0)]                        # start verstoring

    m = (t >= t0) & (t <= t0 + window_s)
    tw, qw = t[m] - t0, qd[m]
    u = lambda x: pulse(x, peak, dur)

    r = fit_sp(tw, qw, u)
    model = sp_model(u)

    # gemeten uitdempingstijd (drift eruit): laatste moment buiten ±band*piek
    qc = qw - (r["p"][4] + r["p"][5] * tw)
    out = np.where(np.abs(qc) > band * abs(qp))[0]
    t_settle = tw[out[-1] + 1] if len(out) and out[-1] + 1 < len(tw) else np.nan

    # stabiliteit van de pool over verschillende fitvensters
    print("venster  ζ      ωn     a     ts=4/(ζωn)")
    for W in windows:
        mm = tw <= W
        try:
            rr = fit_sp(tw[mm], qw[mm], u)
            print(f"{W:>5} s  {rr['zeta']:.3f}  {rr['wn']:.2f}  {rr['a']:.2f}  {rr['ts']:.2f} s")
        except Exception as e:
            print(f"{W:>5} s  fit mislukt: {e}")

    print(f"\nζ = {r['zeta']:.3f}, ωn = {r['wn']:.2f} rad/s, periode = {r['Td']:.2f} s")
    print(f"σ = {r['sigma']:.2f} 1/s, τ = {r['tau']:.2f} s, t½ = {r['t_half']:.2f} s")
    print(f"ts ≈ 4/(ζωn) = {r['ts']:.2f} s (omhullende), gemeten: {t_settle:.2f} s")

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(t - t0, qd, "o-", ms=3, label="Q (baseline afgetrokken)")
    ax.plot(tw, model(tw, *r["p"]), "--",
            label=f"fit: ζ = {r['zeta']:.2f}, ωn = {r['wn']:.1f} rad/s")
    ax.axhspan(-band*abs(qp), band*abs(qp), color="gray", alpha=0.2, label=f"±{band*100:.0f}% band")
    ax.axvspan(0.5, 2.0, color="green", alpha=0.08, label="doel: uitgedempt in 0,5–2 s")
    ax.axvline(0, color="k", lw=0.8)
    ax.set_xlabel("tijd sinds start verstoring [s]")
    ax.set_ylabel("Q [rad/s]")
    ax.set_xlim(-1, window_s)
    ax.legend(); ax.grid(alpha=0.3)
    plt.show()
    return r, t_settle