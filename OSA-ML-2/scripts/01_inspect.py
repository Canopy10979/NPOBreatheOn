"""Stage 1: inspect raw formats of both datasets before writing parsers."""
from pathlib import Path
import wfdb, numpy as np

RAW = Path(__file__).resolve().parents[1] / "raw"
A = RAW / "motion-and-heart-rate-from-a-wrist-worn-wearable-and-labeled-sleep-from-polysomnography-1.0.0"
B = RAW / "sleep-bioradiolocation-database-1.0.0"

print("=" * 70)
print("DATASET A: Apple Watch motion + HR + PSG labels")
print("=" * 70)
for sub in ["heart_rate", "motion", "steps", "labels"]:
    files = sorted((A / sub).glob("*"))
    print(f"\n--- {sub}: {len(files)} files, e.g. {files[0].name} "
          f"({files[0].stat().st_size/1e6:.1f} MB)")
    with open(files[0]) as f:
        for i, line in enumerate(f):
            if i >= 4:
                break
            print("   ", line.rstrip())
    n = sum(1 for _ in open(files[0]))
    print(f"    total lines: {n}")

sids = sorted(p.name.split("_")[0] for p in (A / "labels").glob("*"))
print(f"\nSubject IDs ({len(sids)}): {sids}")
for sub in ["heart_rate", "motion", "steps"]:
    s2 = sorted(p.name.split("_")[0] for p in (A / sub).glob("*"))
    print(f"  {sub} matches labels: {s2 == sids}")

print("\n" + "=" * 70)
print("DATASET B: Sleep bioradiolocation")
print("=" * 70)
print("RECORDS:", (B / "RECORDS").read_text().split())

rec = wfdb.rdrecord(str(B / "sbj01.edf").replace(".edf", ""), sampto=10) \
    if (B / "sbj01.hea").exists() else None
print("\n-- EDF header via wfdb.rdedfann/edf2mit --")
try:
    r = wfdb.io.convert.edf.read_edf(str(B / "sbj01.edf"), verbose=False)
    print("sig_name:", r.sig_name)
    print("fs:", r.fs, "sig_len:", r.sig_len, "n_sig:", r.n_sig)
    print("units:", r.units)
    print("duration(h):", r.sig_len / r.fs / 3600)
    print("signal shape:", r.p_signal.shape, "dtype", r.p_signal.dtype)
    print("first rows:\n", r.p_signal[:5])
except Exception as e:
    print("read_edf failed:", type(e).__name__, e)

print("\n-- annotations .atr --")
try:
    ann = wfdb.rdann(str(B / "sbj01.edf"), "atr")
    print("n_ann:", len(ann.sample), "fs:", ann.fs)
    print("symbols set:", sorted(set(ann.symbol))[:20])
    print("aux_note sample:", ann.aux_note[:15])
    print("sample[:10]:", ann.sample[:10])
except Exception as e:
    print("rdann failed:", type(e).__name__, e)

print("\n-- subjects.xlsx --")
import openpyxl
wb = openpyxl.load_workbook(B / "subjects.xlsx")
for ws in wb.worksheets:
    print("sheet:", ws.title, ws.dimensions)
    for row in ws.iter_rows(max_row=8, values_only=True):
        print("   ", row)
