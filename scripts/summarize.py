#!/usr/bin/env python3
"""Summarize the published NOAA GML data in data/ into poster-ready numbers.

Reads only public release files copied by scripts/fetch_published.sh:
  data/trends/{gas}_annmean_gl.txt, {gas}_gr_gl.txt   global annual means, growth rates
  data/flask/event/*_event.txt                         network flask records (instrument column)
  data/aggi/AGGI_Table.csv                             radiative forcing by gas
Writes data/summary/gas_summary.csv, data/summary/flask_instruments.csv and
prints a short report.
"""
import csv
import glob
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "summary"
GASES = {"co2": ("CO2", "ppm"), "ch4": ("CH4", "ppb"), "n2o": ("N2O", "ppb"), "sf6": ("SF6", "ppt")}

# Analyzer codes in the published files' "instrument" column, with the
# analysis system they belonged to (from ccgg.flask_data.system and
# ccgg.inst_description: metadata only, no data values).
INSTRUMENTS = {
    "LR1": ("pre-MAGICC (LIRA)", "NDIR"), "LR2": ("pre-MAGICC (LIRA)", "NDIR"),
    "U1": ("pre-MAGICC (SAFA)", "NDIR"), "U2": ("pre-MAGICC (SAFA)", "NDIR"),
    "U3": ("pre-MAGICC (SAFA)", "NDIR"), "S1": ("pre-MAGICC (SAFA/Siemens)", "NDIR"),
    "C2": ("pre-MAGICC (Carle)", "GC-FID"), "C3": ("pre-MAGICC (Carle)", "GC-FID"),
    "C4": ("pre-MAGICC (Carle)", "GC-FID"), "C7": ("pre-MAGICC (Carle)", "GC-FID"),
    "D1": ("pre-MAGICC (D1)", "GC-ECD"),
    "L6": ("MAGICC-1", "NDIR"), "L3": ("MAGICC-1", "NDIR (LI-COR 6251)"),
    "H4": ("MAGICC-1", "GC-FID / GC-ECD (HP 6890)"),
    "H11": ("MAGICC-1", "GC-FID (Agilent 7890)"),
    "L8": ("MAGICC-1/2", "NDIR (LI-COR 7000)"),
    "S2": ("MAGICC-2", "NDIR"), "L10": ("MAGICC-2", "NDIR (LI-COR 7000)"),
    "H6": ("MAGICC-2, then MAGICC-3", "GC-FID / GC-ECD (HP 6890)"),
    "PC2": ("MAGICC-3", "CRDS (Picarro G2301)"),
    "PIC-032": ("MAGICC-3", "CRDS (Picarro G2301, backup)"),
    "AR2": ("MAGICC-3", "QC-TILDAS (Aerodyne)"),
    "AR-006": ("MAGICC-3", "QC-TILDAS (Aerodyne)"),
    "AR-005": ("MAGICC-3", "QC-TILDAS (Aerodyne)"),
}


def read_cols(path):
    rows = []
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        rows.append([float(x) for x in line.split()])
    return rows


def gas_summary():
    aggi = {}
    with open(DATA / "aggi" / "AGGI_Table.csv") as f:
        rdr = csv.reader(f)
        hdr = next(rdr)
        for r in rdr:
            if r and r[0].strip().isdigit():
                aggi[int(r[0])] = dict(zip(hdr, r))
    out = []
    for g, (name, unit) in GASES.items():
        ann = read_cols(DATA / "trends" / f"{g}_annmean_gl.txt")
        gr = read_cols(DATA / "trends" / f"{g}_gr_gl.txt")
        y0, v0 = int(ann[0][0]), ann[0][1]
        y1, v1, u1 = int(ann[-1][0]), ann[-1][1], ann[-1][2]
        last10 = [r[1] for r in gr if y1 - 9 <= r[0] <= y1]
        row = {
            "gas": name, "unit": unit,
            "first_year": y0, "first_annual_mean": v0,
            "latest_year": y1, "latest_annual_mean": v1, "latest_unc": u1,
            "increase_since_first": round(v1 - v0, 3),
            "pct_increase_since_first": round(100 * (v1 - v0) / v0, 1),
            "latest_growth_rate": gr[-1][1],
            "mean_growth_rate_last10y": round(sum(last10) / len(last10), 3),
            "max_growth_rate": max(r[1] for r in gr),
            "max_growth_year": int(max(gr, key=lambda r: r[1])[0]),
        }
        if name in ("CO2", "CH4", "N2O") and y1 in aggi:
            row["radiative_forcing_Wm2"] = float(aggi[y1][name])
        out.append(row)
    return out


def instrument_summary():
    cov = defaultdict(lambda: [9999, 0, 0])
    for path in sorted(glob.glob(str(DATA / "flask" / "event" / "*_event.txt"))):
        gas = Path(path).name.split("_")[0]
        for line in open(path):
            if line.startswith("#") or line.startswith("site_code"):
                continue
            p = line.split()
            key = (GASES[gas][0], p[19])
            c = cov[key]
            c[0] = min(c[0], int(p[1]))
            c[1] = max(c[1], int(p[1]))
            c[2] += 1
    rows = []
    for (gas, inst), (a, b, n) in sorted(cov.items(), key=lambda kv: (kv[0][0], kv[1][0])):
        system, method = INSTRUMENTS.get(inst, ("?", "?"))
        rows.append({"gas": gas, "instrument": inst, "system": system, "method": method,
                     "first_sample_year": a, "last_sample_year": b, "n_samples_in_subset": n})
    return rows


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    gs = gas_summary()
    write("gas_summary.csv", gs)
    write("flask_instruments.csv", instrument_summary())
    for r in gs:
        print(f"{r['gas']:4} {r['latest_year']}: {r['latest_annual_mean']} {r['unit']} "
              f"(+{r['pct_increase_since_first']}% since {r['first_year']}), "
              f"growth {r['latest_growth_rate']} {r['unit']}/yr, "
              f"10-yr mean {r['mean_growth_rate_last10y']}, "
              f"max {r['max_growth_rate']} in {r['max_growth_year']}"
              + (f", RF {r['radiative_forcing_Wm2']} W/m2" if 'radiative_forcing_Wm2' in r else ""))
