#!/usr/bin/env python3
"""Copy the example SF6 chromatograms for the landscape poster out of GCwerks files.

Reads two back-to-back runs of the IE3 GC-ECD at American Samoa (SMO), channel 0:
outside air (port 7) and the reference tank (port 5), and writes
data/chromatograms/sf6_example.csv. IE3 is a HATS instrument, not MAGICC: to swap in
a MAGICC chromatogram, replace that CSV (and the caption constants in
poster/build_landscape.py). Needs /hats/gc and the itxbin repo.
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "/hats/gc/itxbin")
from logosdata.gcwerks_chromatogram import read_gcwerks_chromatogram  # noqa: E402

SRC = Path("/hats/gc/smo/26/chromatograms/channel0")
AIR, REF = "261223.1246.7", "261223.1254.5"
OUT = Path(__file__).resolve().parent.parent / "data" / "chromatograms" / "sf6_example.csv"


def load(name):
    c = read_gcwerks_chromatogram(SRC / name)
    t = c.elapsed_seconds if c.elapsed_seconds is not None else np.arange(len(c.signal)) / c.sample_rate
    return np.asarray(t, float), np.asarray(c.signal, float)


(ta, a), (tr, r) = load(AIR), load(REF)
t = np.arange(0, 440, 0.2)
with open(OUT, "w", newline="") as f:
    f.write(f"# IE3 GC-ECD, American Samoa (SMO) channel 0, counts. air={AIR} ref={REF}\n")
    w = csv.writer(f)
    w.writerow(["seconds", "air", "reference_tank"])
    for x, p, q in zip(t, np.interp(t, ta, a), np.interp(t, tr, r)):
        w.writerow([f"{x:.1f}", f"{p:.0f}", f"{q:.0f}"])
print("wrote", OUT)
