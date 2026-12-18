#!/bin/bash
# Copy NOAA GML published (public) data used by the MAGICC poster into data/.
# Inside GML the public FTP tree is mounted at /aftp; elsewhere it is served at
# https://gml.noaa.gov/aftp/ (same layout). Only public release files are used.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SRC=${AFTP:-/aftp}
WEB=https://gml.noaa.gov/aftp
GASES="co2 ch4 n2o sf6"
# NOAA baseline observatories + a few network sites spanning pole to pole
SITES="alt brw nwr mlo kum smo cgo spo"

get() {  # get <relative path under aftp> <dest dir>
    mkdir -p "$2"
    if [ -e "$SRC/$1" ]; then cp -p "$SRC/$1" "$2/"
    else curl -sfL -o "$2/$(basename "$1")" "$WEB/$1"; fi
}

# Global trends (products/trends) and Mauna Loa CO2
for g in $GASES; do
    for f in ${g}_annmean_gl.txt ${g}_gr_gl.txt ${g}_mm_gl.txt; do
        get products/trends/$g/$f "$ROOT/data/trends"
    done
done
for f in co2_annmean_mlo.txt co2_mm_mlo.txt co2_gr_mlo.txt co2_trend_gl.txt; do
    get products/trends/co2/$f "$ROOT/data/trends"
done

# Cooperative Global Air Sampling Network flask data (surface-flask, CCGG)
for g in $GASES; do
    d=data/trace_gases/$g/flask/surface
    get $d/README_${g}_surface-flask_ccgg.html "$ROOT/data/flask/readme"
    for s in $SITES; do
        get $d/txt/${g}_${s}_surface-flask_1_ccgg_event.txt "$ROOT/data/flask/event"
        get $d/txt/${g}_${s}_surface-flask_1_ccgg_month.txt "$ROOT/data/flask/month"
    done
done

# Full flask and PFP releases (all sites; large, not committed)
if [ "${FULL:-0}" = 1 ]; then
    for g in $GASES; do
        get data/trace_gases/$g/flask/surface/${g}_surface-flask_ccgg_text.tar.gz "$ROOT/data/raw"
        for p in surface aircraft; do
            get data/trace_gases/$g/pfp/$p/${g}_$p-pfp_ccgg_text.tar.gz "$ROOT/data/raw"
        done
    done
fi

# AGGI (https://gml.noaa.gov/aggi/)
for f in AGGI_Table.csv NOAA_MoleFractions_2026.csv NOAA_Source_Data_Web_Links_and_doi_Citations.txt; do
    mkdir -p "$ROOT/data/aggi"; curl -sfL -o "$ROOT/data/aggi/$f" https://gml.noaa.gov/aggi/$f
done

( cd "$ROOT/data" && find trends flask aggi -type f | sort | xargs sha256sum ) > "$ROOT/data/SHA256SUMS"
echo "fetched $(wc -l < "$ROOT/data/SHA256SUMS") files into $ROOT/data"
