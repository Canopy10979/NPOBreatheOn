"""Stage 2b: raw -> structured features for Dataset B (sleep bioradiolocation).

Each EDF holds 16 bioradar channels @ 50 Hz. Annotations (.atr) give a sleep stage
every 1500 samples (= 30 s epoch). For every epoch and channel we compute
time-domain and spectral features, with emphasis on the respiratory band, then
aggregate across the 16 channels (mean / max / std / best-SNR channel).

Respiration-band amplitude and frequency variability are the physiologically
motivated markers of apnoea/hypopnoea, so they are computed explicitly.

Outputs:
  structured/radar_epoch_features.csv    one row per subject-epoch
  structured/radar_subject_features.csv  one row per subject (night aggregates + AHI)
"""
from pathlib import Path
import numpy as np, pandas as pd, wfdb, time, json, openpyxl

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "raw" / "sleep-bioradiolocation-database-1.0.0"
OUT = ROOT / "structured"; OUT.mkdir(exist_ok=True)

FS = 50.0
EPOCH_N = 1500          # 30 s
NCH = 16

# frequency bands (Hz)
BANDS = {
    "vlf":   (0.02, 0.10),   # very slow drift / posture
    "resp":  (0.10, 0.50),   # respiration  (6-30 breaths/min)
    "respx": (0.50, 0.80),   # harmonics / fast breathing
    "card":  (0.80, 2.00),   # cardiac-driven body motion
    "mov":   (2.00, 10.0),   # gross body movement
    "hi":    (10.0, 24.0),   # noise floor
}


def read_edf(path):
    """Minimal EDF reader -> (signals (nch, nsamp) float32, fs, labels)."""
    with open(path, "rb") as f:
        hdr = f.read(256)
        nbytes_hdr = int(hdr[184:192])
        n_records = int(hdr[236:244])
        dur_record = float(hdr[244:252])
        ns = int(hdr[252:256])
        labels = [f.read(16).decode("ascii", "replace").strip() for _ in range(ns)]
        f.read(80 * ns)                       # transducer
        f.read(8 * ns)                        # units
        phys_min = np.array([float(f.read(8)) for _ in range(ns)])
        phys_max = np.array([float(f.read(8)) for _ in range(ns)])
        dig_min = np.array([float(f.read(8)) for _ in range(ns)])
        dig_max = np.array([float(f.read(8)) for _ in range(ns)])
        f.read(80 * ns)                       # prefilter
        nsamp = np.array([int(f.read(8)) for _ in range(ns)])
        f.seek(nbytes_hdr)
        raw = np.fromfile(f, dtype="<i2")

    per_rec = int(nsamp.sum())
    n_records = min(n_records, len(raw) // per_rec)
    raw = raw[: n_records * per_rec].reshape(n_records, per_rec)
    assert len(set(nsamp.tolist())) == 1, "unequal per-signal rates not handled"
    k = int(nsamp[0])
    raw = raw.reshape(n_records, ns, k).transpose(1, 0, 2).reshape(ns, -1)

    gain = (phys_max - phys_min) / (dig_max - dig_min)
    sig = (raw.astype(np.float32) - dig_min[:, None].astype(np.float32)) \
        * gain[:, None].astype(np.float32) + phys_min[:, None].astype(np.float32)
    return sig, nsamp[0] / dur_record, labels


def spectral_features(ep):
    """ep: (n_ep, NCH, EPOCH_N) float32, already mean-removed.
    Returns dict of (n_ep, NCH) arrays."""
    n_ep = ep.shape[0]
    win = np.hanning(EPOCH_N).astype(np.float32)
    X = np.fft.rfft(ep * win, axis=-1)
    psd = (np.abs(X) ** 2).astype(np.float32)
    freqs = np.fft.rfftfreq(EPOCH_N, 1.0 / FS)
    total = psd[..., 1:].sum(-1) + 1e-20

    out = {}
    for name, (lo, hi) in BANDS.items():
        m = (freqs >= lo) & (freqs < hi)
        bp = psd[..., m].sum(-1)
        out[f"bp_{name}"] = np.log10(bp + 1e-12)
        out[f"rel_{name}"] = bp / total

    # dominant respiratory frequency + peak sharpness (breathing regularity)
    mr = (freqs >= BANDS["resp"][0]) & (freqs < BANDS["resp"][1])
    pr = psd[..., mr]
    fr = freqs[mr]
    ix = pr.argmax(-1)
    out["resp_peak_hz"] = fr[ix]
    peak = np.take_along_axis(pr, ix[..., None], -1)[..., 0]
    out["resp_peak_ratio"] = peak / (pr.sum(-1) + 1e-20)      # spectral purity
    # spectral centroid & entropy over resp band
    prn = pr / (pr.sum(-1, keepdims=True) + 1e-20)
    out["resp_centroid"] = (prn * fr).sum(-1)
    out["resp_entropy"] = -(prn * np.log(prn + 1e-20)).sum(-1) / np.log(len(fr))

    # full-band spectral entropy
    pn = psd[..., 1:] / total[..., None]
    out["spec_entropy"] = -(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1])
    out["spec_centroid"] = (pn * freqs[1:]).sum(-1)

    # respiration envelope variability -> apnoea/hypopnoea marker
    Xf = X.copy()
    band = (freqs >= 0.10) & (freqs <= 0.60)
    Xf[..., ~band] = 0
    resp_sig = np.fft.irfft(Xf, n=EPOCH_N, axis=-1)
    analytic_env = np.abs(resp_sig)
    env_m = analytic_env.mean(-1) + 1e-12
    out["resp_env_cv"] = analytic_env.std(-1) / env_m        # amplitude modulation
    out["resp_amp"] = np.log10(env_m + 1e-12)
    # within-epoch amplitude drop: min 5-s sub-window vs epoch mean
    sub = analytic_env.reshape(n_ep, NCH, 6, 250).mean(-1)
    out["resp_amp_drop"] = sub.min(-1) / env_m
    out["resp_amp_range"] = (sub.max(-1) - sub.min(-1)) / env_m
    return out


def process(rec):
    sig, fs, _ = read_edf(B / f"{rec}.edf")
    assert abs(fs - FS) < 1e-6, f"unexpected fs {fs}"
    ann = wfdb.rdann(str(B / f"{rec}.edf"), "atr")
    starts = ann.sample.astype(np.int64)
    stages = np.array(ann.aux_note)

    keep = (starts + EPOCH_N) <= sig.shape[1]
    starts, stages = starts[keep], stages[keep]
    n_ep = len(starts)

    idx = starts[:, None] + np.arange(EPOCH_N)[None, :]
    ep = sig[:, idx].transpose(1, 0, 2).astype(np.float32)     # (n_ep, NCH, N)
    ep = ep - ep.mean(-1, keepdims=True)

    feats = {}
    # time domain
    feats["td_std"] = np.log10(ep.std(-1) + 1e-12)
    d = np.abs(np.diff(ep, axis=-1))
    feats["td_act"] = np.log10(d.sum(-1) + 1e-12)
    feats["td_act_max"] = np.log10(d.max(-1) + 1e-12)
    feats["td_range"] = np.log10(np.ptp(ep, axis=-1) + 1e-12)
    feats["td_kurt"] = ((ep - ep.mean(-1, keepdims=True)) ** 4).mean(-1) / \
        (ep.var(-1) ** 2 + 1e-20)
    zc = (np.diff(np.sign(ep), axis=-1) != 0).sum(-1).astype(np.float32)
    feats["td_zcr"] = zc / EPOCH_N
    feats.update(spectral_features(ep))

    # ---- aggregate across the 16 channels ----
    # best channel = highest respiratory-band relative power (best SNR view)
    best = feats["rel_resp"].argmax(1)
    row = {}
    for k, v in feats.items():
        v = np.asarray(v, dtype=np.float64)
        row[f"{k}_mean"] = v.mean(1)
        row[f"{k}_max"] = v.max(1)
        row[f"{k}_std"] = v.std(1)
        row[f"{k}_best"] = np.take_along_axis(v, best[:, None], 1)[:, 0]

    df = pd.DataFrame(row)
    df["best_ch"] = best
    df["subject"] = rec
    df["epoch"] = np.arange(n_ep)
    df["t_hours"] = np.arange(n_ep) * 30.0 / 3600.0
    df["stage_raw"] = stages
    return df


def ctx(a, k):
    return pd.Series(a).rolling(2 * k + 1, center=True, min_periods=1).mean().to_numpy()


def main():
    recs = sorted(p.stem for p in B.glob("sbj*.edf"))
    frames = []
    for i, r in enumerate(recs, 1):
        t = time.time()
        d = process(r)
        frames.append(d)
        print(f"[{i:2d}/{len(recs)}] {r}: {len(d)} epochs ({time.time()-t:.1f}s)",
              flush=True)
    df = pd.concat(frames, ignore_index=True)

    # per-subject normalisation + context windows (computed within subject)
    key_cols = ["rel_resp_best", "resp_env_cv_best", "td_act_mean",
                "resp_peak_hz_best", "resp_amp_best", "spec_entropy_mean",
                "bp_mov_mean", "rel_card_mean"]
    parts = []
    for s, g in df.groupby("subject", sort=False):
        g = g.sort_values("epoch").copy()
        for c in key_cols:
            v = g[c].to_numpy(float)
            sd = v.std()
            g[f"{c}_z"] = (v - np.median(v)) / (sd if sd > 1e-9 else 1.0)
            for k in (2, 10):
                g[f"{c}_ctx{k}"] = ctx(v, k)
            g[f"{c}_delta"] = v - ctx(v, 20)
        g["t_frac"] = g["t_hours"] / max(g["t_hours"].max(), 1e-6)
        parts.append(g)
    df = pd.concat(parts, ignore_index=True)

    # targets
    name = {"W": "Wake", "1": "N1", "2": "N2", "3": "N3", "R": "REM"}
    df["stage5"] = df["stage_raw"].map(name)
    df = df[df["stage5"].notna()].copy()
    df["sleep"] = (df["stage_raw"] != "W").astype(int)
    df["stage3"] = np.where(df["stage_raw"] == "W", "Wake",
                    np.where(df["stage_raw"] == "R", "REM", "NREM"))

    # ---- subject metadata (AHI etc.) ----
    wb = openpyxl.load_workbook(B / "subjects.xlsx")
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    meta = pd.DataFrame(rows[1:], columns=[str(c).strip() for c in rows[0]])
    meta = meta.rename(columns={"Subject": "subject", "Sleep Efficiency (%)": "sleep_eff",
                                "Limb Movement Index (episodes/hour)": "lmi",
                                "Insomniac": "insomniac"})
    meta["subject"] = meta["subject"].astype(str).str.strip()
    for c in ["Age", "AHI", "BMI", "sleep_eff", "lmi", "insomniac"]:
        meta[c] = pd.to_numeric(meta[c], errors="coerce")
    meta["sex_M"] = (meta["Sex"].astype(str).str.upper().str[0] == "M").astype(int)

    df.to_csv(OUT / "radar_epoch_features.csv", index=False)
    print("\nsaved radar_epoch_features.csv", df.shape)
    print(df["stage5"].value_counts())

    # ---- subject-level night aggregates for the OSA/AHI task ----
    fcols = [c for c in df.columns if df[c].dtype.kind == "f"
             and c not in ("t_hours", "t_frac")]
    agg = df.groupby("subject")[fcols].agg(["mean", "std",
                                            lambda x: x.quantile(.10),
                                            lambda x: x.quantile(.90)])
    agg.columns = ["_".join([a, {"<lambda_0>": "p10",
                                 "<lambda_1>": "p90"}.get(b, b)])
                   for a, b in agg.columns]
    agg = agg.reset_index()

    # observed sleep architecture per subject (from PSG staging)
    arch = df.pivot_table(index="subject", columns="stage5", values="epoch",
                          aggfunc="count").fillna(0)
    arch = arch.div(arch.sum(1), axis=0).add_prefix("frac_").reset_index()
    trans = df.sort_values(["subject", "epoch"]).groupby("subject")["stage5"] \
        .apply(lambda s: (s != s.shift()).sum() / len(s)).rename("stage_trans_rate") \
        .reset_index()
    nep = df.groupby("subject").size().rename("n_epochs").reset_index()

    sub = meta.merge(agg, on="subject", how="inner") \
              .merge(arch, on="subject", how="left") \
              .merge(trans, on="subject", how="left") \
              .merge(nep, on="subject", how="left")
    sub["osa"] = (sub["AHI"] >= 5).astype(int)
    sub["osa_mod"] = (sub["AHI"] >= 15).astype(int)
    sub.to_csv(OUT / "radar_subject_features.csv", index=False)
    print("saved radar_subject_features.csv", sub.shape)
    print(sub[["subject", "Age", "AHI", "BMI", "osa"]].head(10))
    print("OSA(AHI>=5) prevalence:", sub["osa"].mean(), sub["osa"].sum(), "/", len(sub))
    print("AHI describe:\n", sub["AHI"].describe())

    (OUT / "radar_meta.json").write_text(json.dumps(
        {"n_subjects": int(df.subject.nunique()), "n_epochs": int(len(df)),
         "n_epoch_features": int(sum(df[c].dtype.kind == 'f' for c in df.columns)),
         "n_subject_features": int(sub.shape[1])}, indent=2))


if __name__ == "__main__":
    main()
