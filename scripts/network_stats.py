#!/usr/bin/env python3
"""Network and MAGICC sample counts from the full published flask releases.

Needs scripts/fetch_published.sh run with FULL=1, then the tarballs extracted
to data/raw/x/<gas>/ (done by this script if missing). Writes
data/summary/sites.csv (site, lat, lon, first/last year, gases) and
data/summary/magicc_counts.csv. Counts include only rows whose first QC flag
column is '.' (not rejected) and whose third column is not 'P' (preliminary).
A site counts as sampled in a year only if it has such a sample that year.
"""
import csv, glob, tarfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "summary"
GASES = ["co2", "ch4", "n2o", "sf6"]
MAGICC = {"L6", "L3", "L8", "S2", "L10", "H4", "H6", "H11", "PC2", "PIC-032",
          "AR2", "AR-005", "AR-006"}

for g in GASES:
    d = RAW / "x" / g
    if not d.exists():
        d.mkdir(parents=True)
        with tarfile.open(RAW / f"{g}_surface-flask_ccgg_text.tar.gz") as t:
            t.extractall(d, filter="data")

sites = {}
counts = defaultdict(int)          # (gas, era) -> valid samples
years = defaultdict(int)           # year -> valid MAGICC analyses (all 4 gases)
for g in GASES:
    for f in glob.glob(str(RAW / "x" / g / "*" / "*surface-flask_1_ccgg_event.txt")):
        for line in open(f):
            if line[0] == "#" or line.startswith("site_code"):
                continue
            p = line.split()
            code, yr, lat, lon, inst, flag = p[0], int(p[1]), float(p[12]), float(p[13]), p[19], p[21]
            if flag[0] != "." or flag[2] == "P":
                continue
            s = sites.setdefault(code, {"site": code, "lat": lat, "lon": lon,
                                        "first": yr, "last": yr, "gases": set()})
            s["first"], s["last"] = min(s["first"], yr), max(s["last"], yr)
            s["gases"].add(g.upper())
            era = "MAGICC" if inst in MAGICC else "pre-MAGICC"
            counts[(g.upper(), era)] += 1
            if era == "MAGICC":
                years[yr] += 1

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "sites.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["site", "lat", "lon", "first_year", "last_year", "gases"])
    for s in sorted(sites.values(), key=lambda s: -s["lat"]):
        w.writerow([s["site"], s["lat"], s["lon"], s["first"], s["last"], " ".join(sorted(s["gases"]))])
with open(OUT / "magicc_counts.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["gas", "era", "valid_flask_measurements"])
    for k in sorted(counts):
        w.writerow([*k, counts[k]])
    for y in sorted(years):
        w.writerow(["ALL4", y, years[y]])
last = max(s["last"] for s in sites.values())
print(f"{len(sites)} sites; {sum(1 for s in sites.values() if s['last'] == last)} sampled in {last}")
print({k: v for k, v in sorted(counts.items())})
print("MAGICC total valid measurements:", sum(v for (g, e), v in counts.items() if e == "MAGICC"))
