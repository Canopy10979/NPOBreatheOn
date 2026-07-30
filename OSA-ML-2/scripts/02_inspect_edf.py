"""Stage 1b: resolve EDF reading + label encodings for both datasets."""
from pathlib import Path
import numpy as np, wfdb, collections, struct

RAW = Path(__file__).resolve().parents[1] / "raw"
A = RAW / "motion-and-heart-rate-from-a-wrist-worn-wearable-and-labeled-sleep-from-polysomnography-1.0.0"
B = RAW / "sleep-bioradiolocation-database-1.0.0"

print("### Dataset A label values across all subjects")
cnt = collections.Counter()
durs = []
for p in sorted((A / "labels").glob("*")):
    arr = np.loadtxt(p)
    cnt.update(arr[:, 1].astype(int).tolist())
    durs.append((p.name.split("_")[0], len(arr), arr[-1, 0] / 3600))
print("stage counts:", dict(sorted(cnt.items())))
print("epochs/subject: min %d max %d" % (min(d[1] for d in durs), max(d[1] for d in durs)))
print("hours: min %.1f max %.1f" % (min(d[2] for d in durs), max(d[2] for d in durs)))
print("epoch spacing check (first subj):",
      np.unique(np.diff(np.loadtxt(sorted((A / 'labels').glob('*'))[0])[:, 0]))[:5])

print("\n### Dataset B: EDF header, raw parse")
edf = B / "sbj01.edf"
with open(edf, "rb") as f:
    hdr = f.read(256)
    ver = hdr[0:8].decode('ascii', 'replace')
    patient = hdr[8:88].decode('ascii', 'replace').strip()
    recid = hdr[88:168].decode('ascii', 'replace').strip()
    startdate = hdr[168:176].decode(); starttime = hdr[176:184].decode()
    nbytes_hdr = int(hdr[184:192])
    n_records = int(hdr[236:244])
    dur_record = float(hdr[244:252])
    ns = int(hdr[252:256])
    print(f"ver={ver!r} patient={patient!r} recid={recid!r}")
    print(f"start={startdate} {starttime} hdr_bytes={nbytes_hdr} "
          f"n_records={n_records} dur_record={dur_record} n_signals={ns}")
    labels = [f.read(16).decode('ascii', 'replace').strip() for _ in range(ns)]
    transducer = [f.read(80).decode('ascii', 'replace').strip() for _ in range(ns)]
    dims = [f.read(8).decode('ascii', 'replace').strip() for _ in range(ns)]
    phys_min = [float(f.read(8)) for _ in range(ns)]
    phys_max = [float(f.read(8)) for _ in range(ns)]
    dig_min = [float(f.read(8)) for _ in range(ns)]
    dig_max = [float(f.read(8)) for _ in range(ns)]
    prefilt = [f.read(80).decode('ascii', 'replace').strip() for _ in range(ns)]
    nsamp = [int(f.read(8)) for _ in range(ns)]
    print("labels:", labels)
    print("units:", dims)
    print("samples/record:", nsamp, "-> fs:", [n / dur_record for n in nsamp])
    print("phys range:", list(zip(phys_min, phys_max)))
    print("prefilter:", prefilt)
    print("total duration (h):", n_records * dur_record / 3600)

print("\n### Dataset B: annotation symbols across all subjects")
c2 = collections.Counter()
info = []
for r in sorted(B.glob("sbj*.edf")):
    try:
        ann = wfdb.rdann(str(r), "atr")
        c2.update(ann.aux_note)
        d = np.diff(ann.sample)
        info.append((r.stem, len(ann.sample), np.unique(d)[:3].tolist()))
    except Exception as e:
        info.append((r.stem, "ERR", str(e)))
print("aux_note counts:", dict(sorted(c2.items(), key=lambda x: -x[1])))
for i in info[:6]:
    print("  ", i)
print("n_epochs: min %d max %d" % (min(i[1] for i in info if i[1] != 'ERR'),
                                   max(i[1] for i in info if i[1] != 'ERR')))
