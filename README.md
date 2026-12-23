# MAGICC greenhouse gas poster: resources

Working folder for a poster on the CCGG flask analysis system MAGICC
(Measurement of Atmospheric Gases that Influence Climate Change; versions
MAGICC-1, -2, -3)
and its CO2, CH4, N2O and SF6 measurements. Scope modeled on the posters in
https://github.com/duttong/GML_means (`docs/poster`, `docs/abo_poster`).
Repo: https://github.com/duttong/magicc_poster (private). Kept out of git: the original JPGs, node_modules, data/raw and the per-site flask files.

## Layout

| Path | What |
|---|---|
| `scripts/fetch_published.sh` | Copies the public release files into `data/` (from /aftp inside GML, else gml.noaa.gov/aftp). `FULL=1` also gets the all-site tarballs into `data/raw/`. Writes `data/SHA256SUMS`. |
| `poster/build_poster.py` | Writes `poster/poster.html` (24 x 36 in, 2304 x 3456 px) with every chart computed from `data/`. |
| `poster/make_pdf.js` | Renders `MAGICC_poster_24x36.pdf` and a 2x PNG, and reports anything spilling off the page. Needs `npm install` (Playwright) and `npx playwright install chromium`. |
| `poster/build_landscape.py` | Writes `poster/poster_landscape.html` (36 x 24 in, three panels: overview, Picarro cavity ring-down, SF6 by GC-ECD). Imports data loading and styles from `build_poster.py`. Render with `node poster/make_pdf.js landscape`. |
| `scripts/extract_chromatogram.py` | Writes `data/chromatograms/sf6_example.csv`, the example chromatogram for the landscape poster (needs `/hats/gc` and the itxbin repo). |
| `poster/photos/` | Print copies (2000 px) of the original `magicc_0*.JPG`; used on the poster: 01 (H6/H11 GCs), 02 (standards), 03 (rack). 04 is not used. |
| `scripts/network_stats.py` | From the full surface-flask, surface-PFP and aircraft-PFP releases (`FULL=1 scripts/fetch_published.sh`): `data/summary/sites.csv` and `magicc_counts.csv`. Counts valid (not rejected, not preliminary) MAGICC analyses: 1,203,153 in all (592,466 surface flasks, 33,956 ship flasks, 230,664 surface PFPs, 346,067 aircraft PFPs). In 2025: 52 flask sites, 21 PFP sites, 16 aircraft routes. |
| `data/basemap/` | Natural Earth 1:110m land (public domain) for the site map. |
| `scripts/summarize.py` | Poster numbers from the published files -> `data/summary/gas_summary.csv`, `flask_instruments.csv`. |
| `data/trends/` | Global annual means, growth rates, monthly means (products/trends), plus MLO CO2. |
| `data/flask/event`, `month` | Not in git (`scripts/fetch_published.sh` fetches them). Surface-flask files for ALT BRW NWR MLO KUM SMO CGO SPO, 4 gases. Release version 2026-07-17, samples through 2025-12-30. The `instrument` column ties each sample to an analyzer. |
| `data/flask/readme/` | Official READMEs: methods, scales, uncertainties, DOIs. |
| `data/aggi/` | AGGI table (radiative forcing by gas, 1979-2025) and its mole fractions. |
| GML_means posters | Not copied here: see https://github.com/duttong/GML_means `docs/poster` and `docs/abo_poster`, which this layout follows. |
| `reference/web/` | Saved gml.noaa.gov pages: CCGG about, flask, trends (CO2/CH4/N2O/SF6), global means, CCL, AGGI, Behind the Scenes lab and analyzer pages; `README_*_surface-flask_ccgg.txt` are text extracts. |

## MAGICC history (CCGG database metadata, matches the published `instrument` column)

| System | Years | CO2 | CH4 | N2O | SF6 |
|---|---|---|---|---|---|
| pre-MAGICC | 1967-1997 | NDIR (LR, U, S1) | GC-FID (Carle C2-C7) | GC-ECD D1 (1995) | GC-ECD D1 (1995) |
| MAGICC-1 | 1997-2019 | NDIR L3, L8 | GC-FID H4, H11 | GC-ECD H4 | GC-ECD H4 |
| MAGICC-2 | 1998-2017 | NDIR S2, L8, L10 | GC-FID H6 | GC-ECD H6 | GC-ECD H6 |
| MAGICC-3 | 2019- | CRDS Picarro G2301 (PC2) | same CRDS | QC-TILDAS Aerodyne (AR2) | GC-ECD H6 |

Methods switch Aug 2019 (flask READMEs). Only counts and analyzer names came
from the DB; every value comes from the public files.

## Headline numbers (published, 2025 global annual means)

- CO2 425.63 ppm, +2.02 ppm/yr in 2025, 2.5 ppm/yr last decade; RF 2.37 W/m2
- CH4 1935.92 ppb, 4.11 ppb/yr in 2025 (`ch4_gr_gl.txt`), peak 17.7 in 2021; RF 0.57 W/m2
- N2O 338.86 ppb, 1.23 ppb/yr; RF 0.23 W/m2
- SF6 12.24 ppt, 0.49 ppt/yr (record high growth)
- AGGI 2025 = 1.56 (56% more forcing than 1990; 81% of the increase from CO2)

## Rebuild

    scripts/fetch_published.sh && FULL=1 scripts/fetch_published.sh
    python3 scripts/network_stats.py
    python3 poster/build_poster.py
    node poster/make_pdf.js          # --png-only for a quick look

## Decisions (2026-12-18)

- Numbers come from the trends files (gml.noaa.gov/ccgg/trends); the AGGI is used only
  for the index and radiative forcing. The AGGI page's CH4 2025 growth (4.77) is believed
  wrong; the poster uses ch4_gr_gl.txt (4.11).
- SF6 is ppt (the official README's "ppb" is a typo).
- Poster 24 wide x 36 tall. No schematic yet.
- All four gas trends are drawn in one blue: a four-color set failed the colorblind
  checks for side-by-side panels, so each panel is named instead.

- The global means use only glass flask pairs (ccgg strategy 1, surface project) at the
  background marine sites in `/ccg/dei/ext/<gas>/work/init.<gas>.flask.trends.txt`, read by
  `/ccg/dei/ext/src/python/ccg_data.py` with flag `'..%'`. PFPs are not used; the poster says so.
- The measurement count includes PFPs. PFP releases have their own versions (N2O and SF6
  surface PFPs: 2023-08-23) and DOIs (aircraft 10.15138/39HR-9N34; surface CO2 gr3w-qm07,
  CH4 35JE-6D55, N2O C11N-KD82, SF6 5R14-K382). 1992-98 PFPs ran on AFAS (L0, H1), not MAGICC.

## To check before printing

1. IPCC AR6 values written from memory: lifetimes (CH4 ~12 yr, N2O ~110 yr, SF6 ~3,000 yr),
   GWP-100 (CH4 27-30, N2O 273, SF6 24,300) and 1750 values (CO2 278.3 ppm, CH4 729.2 ppb,
   N2O 270.1 ppb). Check against AR6 WG1 Table 7.15 and Ch. 2.
2. Timeline years 1983 (CH4) and 2002 (MAGICC-2) come from the first dates in ccgg.flask_data;
   1997/2019 match the published instrument codes. "MAGICC-3: laser spectrometers" and the
   step text (drying, CO as a by-product) should be read by CCGG.
3. Logos: NOAA and CIRES, as on the GML_means posters. Confirm CIRES belongs here.
4. A schematic of MAGICC-3 would fit in place of photo 02 or under the step list.

## Landscape poster: to check before printing (2026-12-23)

1. The chromatogram is IE3 at SMO (HATS), not MAGICC: air 261223.1246.7, reference tank
   261223.1254.5, preliminary. To swap in an H6 chromatogram, replace the CSV, `AIR_HT`, `REF_HT`
   and `REF_PPT` in `build_landscape.py`, and the caption. Check the order of the peaks: on IE3
   SF6 comes out before N2O; with other columns it can be the reverse, and the column drawing
   ("race") shows the IE3 order.
2. The example uses a simple height ratio x 10.2 ppt (tank CC736483, from the IE3 calibration)
   = 12.7 ppt. The DB value for that injection, from the full calibration, is 12.79 ppt.
3. Checked 2026-12-23: the CO2 and CH4 lines are at 1603 and 1651 nm (Chen et al. 2010, amt-3-375,
   for the G1301; Nara et al. 2012, amt-5-2689). Picarro's site and G2301 manual describe the method
   and the three-mirror cavity but do not give the wavelengths. The 15-20 km path is from Rella et al.
   (2013), the two lasers from Yver Kwok et al. (2015), and the SF6 GWP-100 (24,300) from the GHG
   Protocol's AR6 table.
4. The ECD runs at constant current with variable pulse rate: Geoff confirmed this 2026-12-23.
   The carrier gas is not named.
5. The ring-down and spectrum plots are computed illustrations and are labeled that way.
