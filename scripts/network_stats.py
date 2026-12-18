#!/usr/bin/env python3
"""Network and MAGICC sample counts from the full published releases.

Reads the surface-flask (glass flask pairs), surface-pfp and aircraft-pfp
(Programmable Flask Packages) text releases fetched by
`FULL=1 scripts/fetch_published.sh` into data/raw (extracted here if needed).

Counted: samples whose first QC flag column is '.' (not rejected) and whose
third column is not 'P' (preliminary), measured on a MAGICC analyzer (the
release's `instrument` column). A site counts as sampled in a year only if it
has such a sample that year (any analyzer).

Ship cruises in the surface-flask release are kept apart as shipboard-flask.

Writes data/summary/sites.csv (site, type, position, first/last year) and
data/summary/magicc_counts.csv (valid MAGICC measurements by gas and type).
"""
import csv
import glob
import statistics
import tarfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "summary"
GASES = ["co2", "ch4", "n2o", "sf6"]
TYPES = ["surface-flask", "surface-pfp", "aircraft-pfp"]   # releases
KINDS = ["surface-flask", "shipboard-flask", "surface-pfp", "aircraft-pfp"]  # as counted
MAGICC = {"L6", "L3", "L8", "S2", "L10", "H4", "H6", "H11", "PC2", "PIC-032",
          "AR2", "AR-005", "AR-006"}


def release_dir(gas, typ):
    d = RAW / "x" / f"{gas}_{typ}"
    if not d.exists():
        d.mkdir(parents=True)
        with tarfile.open(RAW / f"{gas}_{typ}_ccgg_text.tar.gz") as t:
            t.extractall(d, filter="data")
    return d


sites = {}                         # (site, type) -> info
counts = defaultdict(int)          # (gas, type) -> valid MAGICC measurements
pre = defaultdict(int)             # (gas, type) -> valid pre-MAGICC measurements
for g in GASES:
    for typ in TYPES:
        for f in glob.glob(str(release_dir(g, typ) / "*" / "*_event.txt")):
            # the surface-flask release also holds ship cruises (shipboard-flask files)
            kind = "shipboard-flask" if "shipboard-flask" in f else typ
            for line in open(f):
                if line[0] == "#" or line.startswith("site_code"):
                    continue
                p = line.split()
                # some PFP rows omit the empty value_unc column: index from the end
                yr, inst, flag = int(p[1]), p[-3], p[-1]
                lat, lon = float(p[-10]), float(p[-9])
                if flag[0] != "." or flag[2] == "P":
                    continue
                s = sites.setdefault((p[0], kind), {"first": yr, "last": yr, "pos": defaultdict(list)})
                s["first"], s["last"] = min(s["first"], yr), max(s["last"], yr)
                s["pos"][yr].append((lat, lon))
                if inst in MAGICC:
                    counts[(g.upper(), kind)] += 1
                else:
                    pre[(g.upper(), kind)] += 1

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "sites.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["site", "type", "lat", "lon", "first_year", "last_year"])
    rows = []
    for (code, typ), s in sites.items():
        pos = s["pos"][s["last"]]  # median position in the latest year (aircraft and ships move)
        rows.append([code, typ, round(statistics.median(x[0] for x in pos), 2),
                     round(statistics.median(x[1] for x in pos), 2), s["first"], s["last"]])
    w.writerows(sorted(rows, key=lambda r: (-r[2], r[1])))
with open(OUT / "magicc_counts.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["gas", "type", "valid_magicc_measurements", "valid_pre_magicc_measurements"])
    for g in GASES:
        for k in KINDS:
            w.writerow([g.upper(), k, counts[(g.upper(), k)], pre[(g.upper(), k)]])

last = max(s["last"] for s in sites.values())
for typ in KINDS:
    n = sum(v for (g, t), v in counts.items() if t == typ)
    act = sum(1 for (c, t), s in sites.items() if t == typ and s["last"] == last)
    print(f"{typ:15} {act:3d} sites sampled in {last}; {n:,} valid MAGICC measurements")
print(f"total valid MAGICC measurements: {sum(counts.values()):,}")
