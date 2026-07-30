"""Stage 0: extract both source archives into OSA-ML-2/raw/."""
import zipfile, time, os, hashlib
from pathlib import Path

DOWNLOADS = Path(r"C:\Users\rishi\Downloads")
RAW = Path(__file__).resolve().parents[1] / "raw"
RAW.mkdir(parents=True, exist_ok=True)

ZIPS = [
    "motion-and-heart-rate-from-a-wrist-worn-wearable-and-labeled-sleep-from-polysomnography-1.0.0.zip",
    "sleep-bioradiolocation-database-1.0.0.zip",
]

for z in ZIPS:
    src = DOWNLOADS / z
    target = RAW / z.replace(".zip", "")
    if target.exists() and any(target.iterdir()):
        print(f"[skip] {target.name} already extracted")
        continue
    t = time.time()
    print(f"[extract] {z} ({src.stat().st_size/1e6:.0f} MB) ...", flush=True)
    with zipfile.ZipFile(src) as f:
        f.extractall(RAW)
    print(f"   done in {time.time()-t:.1f}s", flush=True)

for d in sorted(RAW.iterdir()):
    if d.is_dir():
        n = sum(1 for _ in d.rglob("*") if _.is_file())
        sz = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
        print(f"{d.name}: {n} files, {sz/1e6:.0f} MB")
