"""Stage 2a: raw -> structured features for Dataset A (Apple Watch + PSG labels).

Per 30-s PSG epoch we build motion, heart-rate, step and circadian features.
All features are causal-ish summaries of the epoch plus symmetric context windows,
which is standard practice in wearable sleep-staging (cf. Walch et al. 2019).

Output: structured/apple_epoch_features.csv (one row per subject-epoch)
"""
from pathlib import Path
import numpy as np, pandas as pd, time, json

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "raw" / ("motion-and-heart-rate-from-a-wrist-worn-wearable-"
                    "and-labeled-sleep-from-polysomnography-1.0.0")
OUT = ROOT / "structured"; OUT.mkdir(exist_ok=True)
EPOCH = 30.0

STAGE_NAME = {0: "Wake", 1: "N1", 2: "N2", 3: "N3", 4: "N3", 5: "REM"}


def bin_stats(values, edges, funcs):
    """Aggregate `values` into bins defined by `edges` using np.add.reduceat-free
    approach via pandas groupby on the bin index (robust to empty bins)."""
    return None  # placeholder (unused; kept for clarity of intent)


def epoch_index(ts, t0, n_epochs):
    """Map timestamps -> epoch index, -1 if outside."""
    idx = np.floor((ts - t0) / EPOCH).astype(np.int64)
    idx[(idx < 0) | (idx >= n_epochs)] = -1
    return idx


def agg(idx, vals, n, how):
    """Aggregate vals by epoch idx (idx>=0) into length-n array, NaN where empty."""
    m = idx >= 0
    if not m.any():
        return np.full(n, np.nan)
    s = pd.Series(vals[m]).groupby(idx[m]).agg(how)
    out = np.full(n, np.nan)
    out[s.index.values] = s.values
    return out


def ctx(a, k):
    """Centred rolling mean over +/-k epochs, NaN-safe."""
    s = pd.Series(a)
    return s.rolling(2 * k + 1, center=True, min_periods=1).mean().to_numpy()


def process(sid):
    lab = np.loadtxt(A / "labels" / f"{sid}_labeled_sleep.txt")
    t_ep = lab[:, 0].astype(float)
    stage = lab[:, 1].astype(int)
    n = len(t_ep)
    t0 = t_ep[0]

    # ---- motion: 50 Hz triaxial accelerometer (g units) ----
    mo = pd.read_csv(A / "motion" / f"{sid}_acceleration.txt", sep=r"\s+",
                     header=None, names=["t", "x", "y", "z"],
                     dtype=np.float64, engine="c").to_numpy()
    mt, mx, my, mz = mo[:, 0], mo[:, 1], mo[:, 2], mo[:, 3]
    mag = np.sqrt(mx * mx + my * my + mz * mz)
    enmo = np.maximum(mag - 1.0, 0.0)                    # Euclidean-norm-minus-one
    dmag = np.abs(np.diff(mag, prepend=mag[0]))          # jerk proxy / activity count
    mi = epoch_index(mt, t0, n)

    f = {}
    f["mo_enmo_mean"] = agg(mi, enmo, n, "mean")
    f["mo_enmo_max"] = agg(mi, enmo, n, "max")
    f["mo_mag_std"] = agg(mi, mag, n, "std")
    f["mo_act_sum"] = agg(mi, dmag, n, "sum")
    f["mo_act_max"] = agg(mi, dmag, n, "max")
    f["mo_x_std"] = agg(mi, mx, n, "std")
    f["mo_y_std"] = agg(mi, my, n, "std")
    f["mo_z_std"] = agg(mi, mz, n, "std")
    f["mo_x_mean"] = agg(mi, mx, n, "mean")   # posture proxy
    f["mo_y_mean"] = agg(mi, my, n, "mean")
    f["mo_z_mean"] = agg(mi, mz, n, "mean")
    f["mo_n"] = agg(mi, np.ones_like(mag), n, "sum")
    # sampling-rate-independent "is there any movement at all"
    f["mo_still_frac"] = agg(mi, (dmag < 0.01).astype(float), n, "mean")

    # ---- heart rate (irregular samples, bpm) ----
    hr = np.loadtxt(A / "heart_rate" / f"{sid}_heartrate.txt", delimiter=",")
    ht, hv = hr[:, 0], hr[:, 1]
    hi = epoch_index(ht, t0, n)
    f["hr_mean"] = agg(hi, hv, n, "mean")
    f["hr_std"] = agg(hi, hv, n, "std")
    f["hr_min"] = agg(hi, hv, n, "min")
    f["hr_max"] = agg(hi, hv, n, "max")
    f["hr_n"] = agg(hi, np.ones_like(hv), n, "count")
    dhv = np.abs(np.diff(hv, prepend=hv[0]))
    f["hr_absdiff_mean"] = agg(hi, dhv, n, "mean")       # HRV proxy
    f["hr_absdiff_max"] = agg(hi, dhv, n, "max")

    # ---- steps (10-min cumulative bins) ----
    st = np.loadtxt(A / "steps" / f"{sid}_steps.txt", delimiter=",")
    if st.ndim == 1:
        st = st.reshape(1, -1)
    si = epoch_index(st[:, 0], t0, n)
    f["steps"] = agg(si, st[:, 1], n, "sum")

    df = pd.DataFrame(f)
    df["subject"] = str(sid)
    df["epoch"] = np.arange(n)
    df["t_sec"] = t_ep
    df["stage_raw"] = stage

    # forward/back fill within-subject for sparse channels, then context windows
    df = df.sort_values("epoch").reset_index(drop=True)
    for c in ["hr_mean", "hr_std", "hr_min", "hr_max",
              "hr_absdiff_mean", "hr_absdiff_max"]:
        df[c] = df[c].ffill().bfill()
    df["steps"] = df["steps"].fillna(0.0)
    df["hr_n"] = df["hr_n"].fillna(0.0)

    # subject-normalised HR: removes between-person offset (key for generalisation)
    med, iqr = df["hr_mean"].median(), (df["hr_mean"].quantile(.75)
                                        - df["hr_mean"].quantile(.25))
    df["hr_z"] = (df["hr_mean"] - med) / (iqr if iqr > 1e-6 else 1.0)
    df["hr_pct"] = df["hr_mean"].rank(pct=True)
    lm = np.log1p(df["mo_act_sum"].fillna(0))
    df["mo_act_log"] = lm
    df["mo_act_z"] = (lm - lm.median()) / (lm.std() if lm.std() > 1e-9 else 1.0)

    # context windows: sleep depth depends on recent history
    for k in (2, 10, 20):
        df[f"hr_z_ctx{k}"] = ctx(df["hr_z"].to_numpy(), k)
        df[f"mo_act_ctx{k}"] = ctx(df["mo_act_log"].to_numpy(), k)
        df[f"enmo_ctx{k}"] = ctx(df["mo_enmo_mean"].fillna(0).to_numpy(), k)
    df["hr_z_delta"] = df["hr_z"] - df["hr_z_ctx20"]
    df["mo_act_delta"] = df["mo_act_log"] - df["mo_act_ctx20"]

    # circadian / elapsed-time proxy
    df["t_hours"] = (df["t_sec"] - t0) / 3600.0
    df["t_frac"] = df["t_hours"] / max(df["t_hours"].max(), 1e-6)

    return df


def main():
    sids = sorted({p.name.split("_")[0] for p in (A / "labels").glob("*")})
    frames = []
    for i, sid in enumerate(sids, 1):
        t = time.time()
        d = process(sid)
        frames.append(d)
        print(f"[{i:2d}/{len(sids)}] {sid}: {len(d)} epochs  "
              f"({time.time()-t:.1f}s)", flush=True)
    df = pd.concat(frames, ignore_index=True)

    # targets
    df["stage5"] = df["stage_raw"].map(STAGE_NAME)
    df = df[df["stage_raw"] >= 0].copy()          # drop unscored (-1)
    df["sleep"] = (df["stage_raw"] > 0).astype(int)
    df["stage3"] = np.where(df["stage_raw"] == 0, "Wake",
                    np.where(df["stage_raw"] == 5, "REM", "NREM"))

    df.to_csv(OUT / "apple_epoch_features.csv", index=False)
    print("\nsaved", OUT / "apple_epoch_features.csv", df.shape)
    print(df["stage5"].value_counts())
    print(df["sleep"].value_counts(normalize=True))
    print("NaN counts (top):")
    print(df.isna().sum().sort_values(ascending=False).head(10))

    meta = {"n_subjects": int(df.subject.nunique()), "n_epochs": int(len(df)),
            "features": [c for c in df.columns if c not in
                         ("subject", "epoch", "t_sec", "stage_raw", "stage5",
                          "sleep", "stage3")]}
    (OUT / "apple_meta.json").write_text(json.dumps(meta, indent=2))
    print("n features:", len(meta["features"]))


if __name__ == "__main__":
    main()
