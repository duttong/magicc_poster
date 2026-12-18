#!/usr/bin/env python3
"""Build poster.html: a 24 x 36 in (2304 x 3456 px at 96 px/in) poster on MAGICC,
the NOAA GML flask analysis system, and its CO2, CH4, N2O and SF6 measurements.

Every number comes from published NOAA GML files in ../data:
  data/trends/*_mm_gl.txt, *_annmean_gl.txt, *_gr_gl.txt   gml.noaa.gov/ccgg/trends
  data/aggi/AGGI_Table.csv                                gml.noaa.gov/aggi
  data/summary/sites.csv, magicc_counts.csv               scripts/network_stats.py,
                                                          from the flask releases
Facts not in those files (lifetimes, GWP-100, pre-industrial values) are cited
on the poster to IPCC AR6 WG1 (2021).

    python3 poster/build_poster.py && node poster/make_pdf.js
"""
import csv
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"

W, H = 2304, 3456
PAD = 96
INK = "#0F1B2D"        # text primary
INK2 = "#44526A"       # text secondary
GRID = "#DCE2EA"
SURF = "#F4F6F9"
CARD = "#FFFFFF"
NAVY = "#0E1F3A"
BLUE = "#2257A8"       # the one data series color
BLUE_LT = "#A9BEDD"    # monthly values behind the trend
ORANGE = "#D9622B"     # highlight: latest value
ORANGE_DK = "#B9481A"
GRAY = "#B4BECC"       # context marks (not MAGICC gases)
HEAD = "'Space Grotesk', Inter, sans-serif"
BODY = "Inter, system-ui, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, monospace"

X0, X1 = 1979, 2026
END = 2026.0          # plot only through Dec 2025: later months are preliminary
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()    # shared time axis for the four gas panels


# ---------------------------------------------------------------- data
def rows(path):
    out = []
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        out.append([float(x) for x in line.split()])
    return out


def gas_data(g):
    mm = rows(DATA / "trends" / f"{g}_mm_gl.txt")       # yr mon dec avg unc trend unc
    ann = rows(DATA / "trends" / f"{g}_annmean_gl.txt")  # yr mean unc
    gr = rows(DATA / "trends" / f"{g}_gr_gl.txt")        # yr growth unc
    return {"mm": [(r[2], r[3], r[5]) for r in mm if r[2] < END],
            "ann": [(int(r[0]), r[1]) for r in ann],
            "gr": [(int(r[0]), r[1]) for r in gr]}


def aggi():
    out = []
    with open(DATA / "aggi" / "AGGI_Table.csv") as f:
        rdr = csv.reader(f)
        next(rdr)
        for r in rdr:
            if r and r[0].strip().isdigit():
                out.append({"year": int(r[0]), "CO2": float(r[1]), "CH4": float(r[2]),
                            "N2O": float(r[3]), "CFCs": float(r[4]), "HCFCs": float(r[5]),
                            "HFCs": float(r[6]), "total": float(r[7]), "aggi": float(r[9])})
    return out


def sites():
    with open(DATA / "summary" / "sites.csv") as f:
        return list(csv.DictReader(f))


def magicc_counts():
    """Valid MAGICC measurements of the four gases by sample type."""
    n = {}
    with open(DATA / "summary" / "magicc_counts.csv") as f:
        for r in csv.DictReader(f):
            n[r["type"]] = n.get(r["type"], 0) + int(r["valid_magicc_measurements"])
    return n


# ---------------------------------------------------------------- svg helpers
def t(x, y, s, size=20, weight=400, fill=INK2, anchor="start", family=BODY, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')


def nice_ticks(lo, hi, n=4):
    span = hi - lo
    raw = span / n
    mag = 10 ** __import__("math").floor(__import__("math").log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=10 * mag)
    first = __import__("math").ceil(lo / step) * step
    ticks = []
    v = first
    while v <= hi + 1e-9:
        ticks.append(round(v, 6))
        v += step
    return ticks, step


def fmt(v, step):
    if step >= 1:
        return f"{v:,.0f}"
    if step >= 0.1:
        return f"{v:.1f}"
    return f"{v:.2f}"


def line_chart(d, unit, w, h, ymin, ymax, label_fmt):
    """Monthly global means (light) with the deseasonalized trend (blue),
    shared 1979-2027 axis, latest annual mean marked in orange."""
    ml, mr, mt, mb = 70, 16, 18, 36
    pw, ph = w - ml - mr, h - mt - mb
    sx = lambda x: ml + (x - X0) / (X1 - X0) * pw
    sy = lambda y: mt + (1 - (y - ymin) / (ymax - ymin)) * ph
    ticks, step = nice_ticks(ymin, ymax, 4)
    s = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" style="display:block">']
    for v in ticks:
        y = sy(v)
        s.append(f'<line x1="{ml}" x2="{w - mr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1.5"/>')
        s.append(t(ml - 10, y + 7, fmt(v, step), 19, anchor="end"))
    for yr in range(1980, 2030, 10):
        x = sx(yr)
        s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{mt + ph}" y2="{mt + ph + 7}" stroke="{INK2}" stroke-width="1.5"/>')
        s.append(t(x, h - 6, str(yr), 19, anchor="middle"))
    s.append(f'<line x1="{ml}" x2="{w - mr}" y1="{mt + ph}" y2="{mt + ph}" stroke="{INK}" stroke-width="2"/>')
    s.append(t(ml - 10, mt - 2 + 0, "", 1))
    avg = " ".join(f"{sx(x):.1f},{sy(a):.1f}" for x, a, tr in d["mm"])
    trd = " ".join(f"{sx(x):.1f},{sy(tr):.1f}" for x, a, tr in d["mm"])
    s.append(f'<polyline points="{avg}" fill="none" stroke="{BLUE_LT}" stroke-width="1.6" stroke-linejoin="round"/>')
    s.append(f'<polyline points="{trd}" fill="none" stroke="{BLUE}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
    yr, v = d["ann"][-1]
    cx, cy = sx(yr + 0.5), sy(v)
    s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8" fill="{ORANGE}" stroke="{CARD}" stroke-width="3"/>')
    # first value, so the start of each record is readable
    yr0, v0 = d["ann"][0]
    s.append(f'<circle cx="{sx(yr0 + 0.5):.1f}" cy="{sy(v0):.1f}" r="6" fill="{INK}" stroke="{CARD}" stroke-width="2.5"/>')
    lx = sx(yr0 + 0.5) + 14
    ly = sy(v0) + (30 if sy(v0) < mt + ph - 40 else -14)
    if sy(v0) > mt + ph - 60:
        ly = sy(v0) - 16
    s.append(t(lx, ly, f"{yr0}: {label_fmt(v0)}", 19, 600, INK))
    s.append("</svg>")
    return "".join(s)


def growth_bars(d, unit, w, h, label_fmt):
    ml, mr, mt, mb = 70, 16, 32, 34
    pw, ph = w - ml - mr, h - mt - mb
    gr = [(y, v) for y, v in d["gr"] if y >= X0]
    gmax = max(max(v for _, v in gr), 0)
    gmin = min(min(v for _, v in gr), 0)
    ticks, step = nice_ticks(gmin, gmax, 3)
    top = max(ticks[-1], gmax)
    bot = min(ticks[0], gmin)
    sx = lambda x: ml + (x - X0) / (X1 - X0) * pw
    sy = lambda y: mt + (1 - (y - bot) / (top - bot)) * ph
    bw = pw / (X1 - X0) - 2
    s = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" style="display:block">']
    for v in ticks:
        y = sy(v)
        s.append(f'<line x1="{ml}" x2="{w - mr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1.5"/>')
        s.append(t(ml - 10, y + 7, fmt(v, step), 19, anchor="end"))
    for yr in range(1980, 2030, 10):
        s.append(t(sx(yr), h - 6, str(yr), 19, anchor="middle"))
    for i, (yr, v) in enumerate(gr):
        x = sx(yr) + 1
        y0, y1 = sy(max(v, 0)), sy(min(v, 0))
        col = ORANGE if i == len(gr) - 1 else BLUE
        r = min(3, bw / 2)
        s.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{max(y1 - y0, 1):.1f}" rx="{r:.1f}" fill="{col}"/>')
    s.append(f'<line x1="{ml}" x2="{w - mr}" y1="{sy(0):.1f}" y2="{sy(0):.1f}" stroke="{INK}" stroke-width="2"/>')
    yr, v = gr[-1]
    s.append(t(w - mr, 20, f"{yr}: +{label_fmt(v)}", 20, 700, ORANGE_DK, "end"))
    s.append("</svg>")
    return "".join(s)


def aggi_chart(a, w, h):
    ml, mr, mt, mb = 64, 120, 20, 40
    pw, ph = w - ml - mr, h - mt - mb
    ymin, ymax = 0.7, 1.65
    sx = lambda x: ml + (x - 1979) / (2026 - 1979) * pw
    sy = lambda y: mt + (1 - (y - ymin) / (ymax - ymin)) * ph
    s = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
         f'aria-label="NOAA Annual Greenhouse Gas Index 1979 to 2025, normalized to 1 in 1990" style="display:block">']
    for v in (0.8, 1.0, 1.2, 1.4, 1.6):
        y = sy(v)
        dash = ' stroke-dasharray="8 8"' if v == 1.0 else ""
        col = INK2 if v == 1.0 else GRID
        s.append(f'<line x1="{ml}" x2="{ml + pw}" y1="{y:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="{2 if v == 1 else 1.5}"{dash}/>')
        s.append(t(ml - 10, y + 7, f"{v:.1f}", 19, anchor="end"))
    for yr in range(1980, 2030, 10):
        s.append(t(sx(yr), h - 8, str(yr), 19, anchor="middle"))
    s.append(f'<line x1="{ml}" x2="{ml + pw}" y1="{mt + ph}" y2="{mt + ph}" stroke="{INK}" stroke-width="2"/>')
    pts = " ".join(f"{sx(r['year']):.1f},{sy(r['aggi']):.1f}" for r in a)
    s.append(f'<polyline points="{pts}" fill="none" stroke="{BLUE}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>')
    x90 = sx(1990)
    s.append(f'<circle cx="{x90:.1f}" cy="{sy(1.0):.1f}" r="7" fill="{INK}" stroke="{CARD}" stroke-width="2.5"/>')
    s.append(t(x90 + 12, sy(1.0) + 30, "1990 = 1.00", 20, 700, INK))
    last = a[-1]
    cx, cy = sx(last["year"]), sy(last["aggi"])
    s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="{ORANGE}" stroke="{CARD}" stroke-width="3"/>')
    s.append(t(cx + 16, cy + 2, f"{last['aggi']:.2f}", 34, 700, INK, family=HEAD))
    s.append(t(cx + 16, cy + 28, str(last["year"]), 19, 500))
    s.append("</svg>")
    return "".join(s)


def forcing_bars(a, w):
    last = a[-1]
    items = [("CO₂", last["CO2"], True), ("CH₄", last["CH4"], True), ("N₂O", last["N2O"], True),
             ("CFCs", last["CFCs"], False), ("HCFCs", last["HCFCs"], False),
             ("HFCs + SF₆", last["HFCs"], False)]
    tot = last["total"]
    lw, vw = 150, 230
    bw = w - lw - vw
    rowh, gap = 42, 10
    h = len(items) * (rowh + gap)
    s = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" style="display:block">']
    vmax = items[0][1]
    for i, (name, v, mag) in enumerate(items):
        y = i * (rowh + gap)
        s.append(t(0, y + 32, name, 26, 700 if mag else 500, INK if mag else INK2, family=BODY))
        s.append(f'<rect x="{lw}" y="{y + 4}" width="{bw}" height="{rowh - 8}" rx="4" fill="{SURF}"/>')
        s.append(f'<rect x="{lw}" y="{y + 4}" width="{max(bw * v / vmax, 6):.1f}" height="{rowh - 8}" rx="4" fill="{BLUE if mag else GRAY}"/>')
        s.append(t(w, y + 32, f"{v:.2f} W/m²  <tspan fill='{INK2}' font-weight='500'>{100 * v / tot:.0f}%</tspan>",
                   24, 700, INK, "end"))
    s.append("</svg>")
    return "".join(s), h


def world_map(st, w, h):
    """Equirectangular map of the network: Natural Earth 1:110m land."""
    lat_top, lat_bot = 84, -90
    sx = lambda lon: (lon + 180) / 360 * w
    sy = lambda lat: (lat_top - lat) / (lat_top - lat_bot) * h
    land = json.load(open(DATA / "basemap" / "ne_110m_land.geojson"))
    paths = []
    for f in land["features"]:
        geo = f["geometry"]
        polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        for poly in polys:
            for ring in poly:
                d = "M" + " L".join(f"{sx(x):.1f},{sy(max(min(y, lat_top), lat_bot)):.1f}" for x, y in ring) + "Z"
                paths.append(d)
    last = max(int(s["last_year"]) for s in st)
    s = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
         f'aria-label="Map of NOAA flask sampling sites" style="display:block">',
         f'<rect width="{w}" height="{h}" fill="#E8EEF6"/>',
         f'<path d="{" ".join(paths)}" fill="#FFFFFF" stroke="#C3CDDB" stroke-width="1"/>']
    for lat in (-60, -30, 0, 30, 60):
        y = sy(lat)
        s.append(f'<line x1="0" x2="{w}" y1="{y:.1f}" y2="{y:.1f}" stroke="#C9D4E3" stroke-width="1" stroke-dasharray="3 7"/>')
        s.append(t(8, y - 6, ("EQ" if lat == 0 else f"{abs(lat)}°{'N' if lat > 0 else 'S'}"), 16, 500, "#7A879B"))
    st = [x for x in st if x["type"] != "shipboard-flask"]   # ship tracks are not fixed sites
    active = [x for x in st if int(x["last_year"]) == last]
    live = {x["site"] for x in active}
    inactive = [x for x in st if int(x["last_year"]) < last and x["site"] not in live]
    for x in inactive:
        s.append(marker("old", sx(float(x["lon"])), sy(float(x["lat"]))))
    for kind in ("aircraft-pfp", "surface-pfp", "surface-flask"):   # flasks drawn on top
        for x in active:
            if x["type"] == kind:
                s.append(marker(kind, sx(float(x["lon"])), sy(float(x["lat"]))))
    # legend in the empty South Pacific corner
    lx, ly = 44, sy(-38)
    s.append(f'<rect x="{lx}" y="{ly:.1f}" width="236" height="150" rx="6" fill="#FFFFFF" fill-opacity="0.92" stroke="#C3CDDB"/>')
    for i, (kind, lab) in enumerate((("surface-flask", "Flask pairs"), ("surface-pfp", "PFPs: towers, sites"),
                                     ("aircraft-pfp", "PFPs: aircraft"), ("old", "Earlier sites"))):
        yy = ly + 26 + i * 33
        s.append(marker(kind, lx + 24, yy))
        s.append(t(lx + 46, yy + 7, lab, 19, 600, INK))
    counts = {k: sum(1 for x in active if x["type"] == k) for k in ("surface-flask", "surface-pfp", "aircraft-pfp")}
    # NOAA baseline observatories and the Boulder lab
    labels = {"BRW": ("Utqiaġvik", 14, -14, "start"), "MLO": ("Mauna Loa", 16, 26, "start"),
              "SMO": ("Am. Samoa", 16, 26, "start"), "SPO": ("South Pole", 0, -16, "middle")}
    byc = {x["site"]: x for x in st}
    for code, (name, dx, dy, anc) in labels.items():
        if code in byc:
            x, y = sx(float(byc[code]["lon"])), sy(float(byc[code]["lat"]))
            if code == "SPO":
                y = min(y, h - 14)
            s.append(t(x + dx, y + dy, name, 20, 700, INK, anc,
                       extra='paint-order="stroke" stroke="#FFFFFF" stroke-width="5"'))
    bx, by = sx(-105.27), sy(40.0)
    star = " ".join(f"{bx + r * __import__('math').cos(a):.1f},{by + r * __import__('math').sin(a):.1f}"
                    for i in range(10) for a in [(-90 + 36 * i) * 3.14159265 / 180]
                    for r in [17 if i % 2 == 0 else 7.5])
    s.append(f'<polygon points="{star}" fill="{ORANGE}" stroke="#FFFFFF" stroke-width="2.5"/>')
    s.append(t(bx - 2, by + 40, "Boulder lab · MAGICC", 20, 700, ORANGE_DK, "middle",
               extra='paint-order="stroke" stroke="#FFFFFF" stroke-width="5"'))
    s.append("</svg>")
    return "".join(s), counts, last


def marker(kind, x, y):
    if kind == "surface-flask":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{BLUE}" stroke="#FFFFFF" stroke-width="2.5"/>'
    if kind == "surface-pfp":
        d = 11
        return (f'<polygon points="{x:.1f},{y - d:.1f} {x + d:.1f},{y:.1f} {x:.1f},{y + d:.1f} {x - d:.1f},{y:.1f}" '
                f'fill="{INK}" stroke="#FFFFFF" stroke-width="2.5"/>')
    if kind == "aircraft-pfp":
        d = 12
        return (f'<polygon points="{x:.1f},{y - d:.1f} {x + d:.1f},{y + d * 0.8:.1f} {x - d:.1f},{y + d * 0.8:.1f}" '
                f'fill="{INK}" stroke="#FFFFFF" stroke-width="2.5"/>')
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="none" stroke="#7A879B" stroke-width="2.5"/>'


def qr(url, name):
    import segno
    path = HERE / "qr" / f"{name}.svg"
    segno.make(url, error="m").save(str(path), scale=1, border=0, dark=INK)
    return f"qr/{name}.svg"


# ---------------------------------------------------------------- content
GASES = [
    {"key": "co2", "name": "Carbon dioxide", "f": "CO<sub>2</sub>", "unit": "ppm",
     "fmt": lambda v: f"{v:.1f}", "gfmt": lambda v: f"{v:.2f}", "big": lambda v: f"{v:.2f}", "ylim": (330, 435),
     "unit_long": "parts per million",
     "sources": "Burning coal, oil and gas; cement; clearing forests",
     "life": "centuries+",
     "gwp": "1",
     "how": "Cavity ring-down laser (since 2019); infrared analyzers before"},
    {"key": "ch4", "name": "Methane", "f": "CH<sub>4</sub>", "unit": "ppb",
     "fmt": lambda v: f"{v:,.0f}", "gfmt": lambda v: f"{v:.1f}", "big": lambda v: f"{v:,.1f}", "ylim": (1600, 1960),
     "unit_long": "parts per billion",
     "sources": "Wetlands, livestock, rice, landfills, oil and gas",
     "life": "~12 years",
     "gwp": "27–30×",
     "how": "Cavity ring-down laser (since 2019); GC with flame ionization before"},
    {"key": "n2o", "name": "Nitrous oxide", "f": "N<sub>2</sub>O", "unit": "ppb",
     "fmt": lambda v: f"{v:.1f}", "gfmt": lambda v: f"{v:.2f}", "big": lambda v: f"{v:.2f}", "ylim": (300, 345),
     "unit_long": "parts per billion",
     "sources": "Fertilizer and manure, soils, oceans, industry",
     "life": "~110 years",
     "gwp": "273×",
     "how": "Quantum-cascade laser (since 2019); GC with electron capture before"},
    {"key": "sf6", "name": "Sulfur hexafluoride", "f": "SF<sub>6</sub>", "unit": "ppt",
     "fmt": lambda v: f"{v:.2f}", "big": lambda v: f"{v:.2f}", "ylim": (0, 13.5),
     "unit_long": "parts per trillion",
     "sources": "Entirely man-made: insulating gas in electrical switchgear",
     "life": "~3,000 years",
     "gwp": "24,300×",
     "how": "Gas chromatograph with electron capture detector"},
]

PRE = {"co2": 278.3, "ch4": 729.2, "n2o": 270.1}   # IPCC AR6 WG1, year 1750


def gas_panel(g, w):
    d = gas_data(g["key"])
    yr, v = d["ann"][-1]
    gr_y, gr_v = d["gr"][-1]
    lc = line_chart(d, g["unit"], w, 236, *g["ylim"], g["fmt"])
    gb = growth_bars(d, g["unit"], w, 126, g.get("gfmt", g["fmt"]))
    facts = "".join(
        f'<div style="display:flex;flex-direction:column;gap:2px"><div style="font-size:18px;font-weight:800;letter-spacing:0.12em;color:{INK2}">{k}</div>'
        f'<div style="font-size:23px;line-height:1.35">{html.escape(val)}</div></div>'
        for k, val in (("MAIN SOURCES", g["sources"]),))
    return f'''
<article style="display:flex;flex-direction:column;gap:14px;min-width:0">
  <div style="display:flex;align-items:baseline;justify-content:space-between;border-top:6px solid {INK};padding-top:14px">
    <h3 style="margin:0;font-family:{HEAD};font-size:40px;line-height:1.05;letter-spacing:-0.02em">{g["name"]}</h3>
    <div style="font-family:{MONO};font-weight:700;font-size:40px">{g["f"]}</div>
  </div>
  <div style="display:flex;align-items:baseline;gap:12px">
    <div style="font-family:{HEAD};font-weight:700;font-size:76px;line-height:0.95;letter-spacing:-0.03em;color:{INK}">{g["big"](v)}</div>
    <div style="font-size:28px;font-weight:700;color:{INK}">{g["unit"]}</div>
  </div>
  <div style="font-size:21px;color:{INK2};margin-top:-8px">{yr} global mean, {g["unit_long"]}</div>
  {lc}
  <div style="font-size:21px;font-weight:700;color:{INK}">Rise each year <span style="font-weight:500;color:{INK2}">({g["unit"]} per year)</span></div>
  {gb}
  <div style="display:flex;flex-direction:column;gap:12px;margin-top:6px">{facts}</div>
</article>'''


def then_now():
    hdr = "".join(f'<div style="font-size:17px;font-weight:800;letter-spacing:0.1em;color:{INK2};{a}">{h}</div>'
                  for h, a in (("GAS", ""), ("1750 → NOW", ""), ("CHANGE", "text-align:right"),
                               ("STAYS IN AIR", ""), ("WARMING PER KG", "text-align:right")))
    cells = []
    for g in GASES:
        d = gas_data(g["key"])
        v = d["ann"][-1][1]
        if g["key"] in PRE:
            p = PRE[g["key"]]
            ratio = v / p
            chg = f"×{ratio:.1f}" if ratio >= 2 else f"+{100 * (ratio - 1):.0f}%"
            pre = f"{p:,.0f}"
        else:
            chg, pre = "new", "0"
        b = f"border-top:2px solid {GRID};padding:10px 0"
        cells.append(
            f'<div style="{b};font-family:{MONO};font-weight:700;font-size:28px">{g["f"]}</div>'
            f'<div style="{b};font-size:23px"><span style="color:{INK2}">{pre} →</span> <strong>{g["big"](v)}</strong> <span style="color:{INK2};font-size:19px">{g["unit"]}</span></div>'
            f'<div style="{b};font-family:{HEAD};font-weight:700;font-size:34px;line-height:1;text-align:right;color:{ORANGE_DK}">{chg}</div>'
            f'<div style="{b};font-size:23px">{g["life"]}</div>'
            f'<div style="{b};font-size:23px;font-weight:700;text-align:right">{g["gwp"]}</div>')
    return (f'<div style="display:grid;grid-template-columns:auto auto auto 1fr auto;column-gap:22px;align-items:center">'
            f'{hdr}{"".join(cells)}</div>')


def build():
    a = aggi()
    st = sites()
    nc = magicc_counts()
    ntot = sum(nc.values())
    colw = (W - 2 * PAD - 3 * 56) // 4
    panels = "".join(gas_panel(g, colw) for g in GASES)
    mapw, maph = 1000, 492
    mapsvg, act, last_year = world_map(st, mapw, maph)
    n_active = act["surface-flask"]
    aggichart = aggi_chart(a, 560, 300)
    fbars, fbh = forcing_bars(a, 600)
    q_trends = qr("https://gml.noaa.gov/ccgg/trends/", "trends")
    q_aggi = qr("https://gml.noaa.gov/aggi/", "aggi")
    co2 = gas_data("co2")
    aggi_last = a[-1]
    pct = round(100 * (aggi_last["aggi"] - 1))
    n_flask = nc["surface-flask"] + nc["shipboard-flask"]
    n_pfp = nc["surface-pfp"] + nc["aircraft-pfp"]
    n_rounded = f"{ntot / 1e6:.1f} million"

    def section(label, color=ORANGE_DK):
        return (f'<div style="display:flex;align-items:center;gap:24px"><div style="font-size:24px;font-weight:800;'
                f'letter-spacing:0.16em;color:{color};flex:none">{label}</div>'
                f'<div style="height:3px;background:{INK};flex:1"></div></div>')

    steps = [
        ("Fill.", f"Volunteers and NOAA staff fill pairs of glass flasks about weekly at {n_active} sites and on ships. Programmable Flask Packages (PFPs) fill their own glass flasks at {act['surface-pfp']} towers and sites and on {act['aircraft-pfp']} aircraft routes."),
        ("Ship.", "The flasks travel back to NOAA’s Global Monitoring Laboratory in Boulder, Colorado."),
        ("Measure.", "MAGICC connects to each flask, dries the air and sends it through its analyzers: each sample gives CO₂, CH₄, N₂O and SF₆ (and carbon monoxide)."),
        ("Calibrate.", "Between samples MAGICC measures standard tanks tied to the World Meteorological Organization scales, which NOAA maintains for the world."),
    ]
    step_html = "".join(
        f'<li style="display:flex;gap:22px;align-items:flex-start">'
        f'<div style="flex:none;width:52px;height:52px;border-radius:26px;background:{INK};color:#fff;display:flex;align-items:center;justify-content:center;font-family:{HEAD};font-weight:700;font-size:28px">{i + 1}</div>'
        f'<div style="font-size:25px;line-height:1.36"><strong>{a_}</strong> {b_}</div></li>'
        for i, (a_, b_) in enumerate(steps))

    analyzers = [("CO<sub>2</sub>", "Picarro cavity ring-down", "± 0.02 ppm"),
                 ("CH<sub>4</sub>", "Picarro cavity ring-down", "± 0.2 ppb"),
                 ("N<sub>2</sub>O", "Aerodyne QC-TILDAS laser", "± 0.02 ppb"),
                 ("SF<sub>6</sub>", "GC, electron capture", "± 0.04 ppt")]
    an_html = "".join(
        f'<div style="display:contents"><div style="font-family:{MONO};font-weight:700;font-size:25px;padding:4px 0;border-top:2px solid {GRID}">{f}</div>'
        f'<div style="font-size:23px;padding:4px 0;border-top:2px solid {GRID}">{m}</div>'
        f'<div style="font-size:23px;border-top:2px solid {GRID};text-align:right;font-weight:600;padding-top:4px">{p}</div></div>'
        for f, m, p in analyzers)

    timeline = [("1967", "First NOAA flask samples (CO₂)"),
                ("1983", "Methane added"),
                ("1997", "MAGICC-1: CO₂, CH₄, N₂O, SF₆ in one system"),
                ("2002", "MAGICC-2, a second system, joins"),
                ("2019", "MAGICC-3: laser spectrometers"),
                ("Today", f"{n_active} flask sites, {act['surface-pfp']} PFP sites, {act['aircraft-pfp']} aircraft routes")]
    tl_html = "".join(
        f'<li style="display:grid;grid-template-columns:110px 1fr;gap:18px;align-items:baseline">'
        f'<div style="font-family:{HEAD};font-weight:700;font-size:32px;color:{ORANGE_DK if y in ("1997", "2019") else INK}">{y}</div>'
        f'<div style="font-size:24px;line-height:1.35">{txt}</div></li>'
        for y, txt in timeline)

    def photo(src, w, h, cap, pos="center"):
        return (f'<figure style="margin:0;display:flex;flex-direction:column;gap:10px">'
                f'<img src="photos/{src}" style="width:{w}px;height:{h}px;object-fit:cover;object-position:{pos};display:block">'
                f'<figcaption style="font-size:20px;line-height:1.35;color:{INK2}">{cap}</figcaption></figure>')

    page = f'''<!doctype html><html><head><meta charset="utf-8">
<title>MAGICC: measuring the gases that warm the planet</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&amp;family=JetBrains+Mono:wght@500;700&amp;family=Space+Grotesk:wght@500;700&amp;display=swap" rel="stylesheet">
<style>body{{margin:0;background:{SURF}}} sub{{font-size:0.6em}} p{{text-wrap:pretty}}</style>
</head><body>
<div style="width:{W}px;height:{H}px;box-sizing:border-box;position:relative;overflow:hidden;background:{SURF};color:{INK};font-family:{BODY};display:flex;flex-direction:column">

<header style="position:relative;height:500px;flex:none;background:{NAVY};color:#fff;overflow:hidden">
<svg width="{W}" height="500" viewBox="0 0 {W} 500" aria-hidden="true" style="position:absolute;left:0;top:0">
<circle cx="2000" cy="1560" r="1100" fill="#16305A"/>
<circle cx="2000" cy="1560" r="1140" fill="none" stroke="#3F7BD6" stroke-width="24"/>
<circle cx="2000" cy="1560" r="1190" fill="none" stroke="#2A4A7A" stroke-width="2" stroke-dasharray="4 14"/>
</svg>
<div style="position:relative;height:500px;box-sizing:border-box;padding:48px {PAD}px 0;display:flex;flex-direction:column;gap:24px">
<div style="font-size:26px;font-weight:700;letter-spacing:0.16em;color:{BLUE_LT}">NOAA GLOBAL MONITORING LABORATORY · GLOBAL GREENHOUSE GAS REFERENCE NETWORK</div>
<h1 style="margin:0;display:flex;flex-direction:column;gap:14px;font-family:{HEAD};font-weight:700">
<span style="font-size:156px;line-height:0.88;letter-spacing:-0.04em">MAGICC</span>
<span style="font-size:48px;line-height:1.1;color:#F2894E;letter-spacing:-0.01em">Measurement of Atmospheric Gases<br>that Influence Climate Change</span></h1>
<p style="margin:0;max-width:1400px;font-size:34px;line-height:1.38;color:#D5DEEA">One instrument in Boulder measures air from flasks collected around the globe, and builds the world’s reference record of the four greenhouse gases below.</p>
</div>
<div style="position:absolute;top:104px;right:{PAD}px;display:flex;flex-direction:column;align-items:flex-end;gap:10px">
<div style="font-family:{HEAD};font-weight:700;font-size:200px;line-height:0.85;letter-spacing:-0.04em;color:#F2894E">+{pct}%</div>
<div style="font-size:30px;line-height:1.3;text-align:right;font-weight:500">more heating from long-lived<br>greenhouse gases than in 1990</div>
<div style="font-size:21px;color:{BLUE_LT}">NOAA Annual Greenhouse Gas Index, {aggi_last["year"]}</div>
</div>
</header>

<main style="flex:1;box-sizing:border-box;padding:36px {PAD}px 0;display:flex;flex-direction:column;gap:24px">

<section style="display:flex;flex-direction:column;gap:26px">
{section("PART 1 · THE INSTRUMENT")}
<div style="display:grid;grid-template-columns:560px 1fr 600px;gap:56px">
  {photo("magicc_03.jpg", 560, 616, "MAGICC-3’s rack: valve controllers, the Picarro CO₂/CH₄ analyzer (PC2) and the Aerodyne N₂O analyzer (AR2).", "center 40%")}
  <div style="display:flex;flex-direction:column;gap:24px">
    <h3 style="margin:0;font-family:{HEAD};font-size:44px;line-height:1.05;letter-spacing:-0.02em">From a flask of air to a number</h3>
    <ol style="margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:6px">{step_html}</ol>
    <div style="display:grid;grid-template-columns:110px 1fr auto;column-gap:18px;margin-top:4px">
      <div style="font-size:18px;font-weight:800;letter-spacing:0.12em;color:{INK2}">GAS</div>
      <div style="font-size:18px;font-weight:800;letter-spacing:0.12em;color:{INK2}">ANALYZER</div>
      <div style="font-size:18px;font-weight:800;letter-spacing:0.12em;color:{INK2};text-align:right">REPEATABILITY</div>
      {an_html}
    </div>
  </div>
  <div style="display:flex;flex-direction:column;gap:24px">
    {photo("magicc_01.jpg", 600, 240, "Gas chromatograph H6, whose electron capture detector measures SF₆.", "center 55%")}
    {photo("magicc_02.jpg", 600, 240, "Standard and target tanks. MAGICC checks itself against them all day.", "center 45%")}
  </div>
</div>
<div style="display:grid;grid-template-columns:{mapw}px 1fr;gap:56px;align-items:start">
  <figure style="margin:0;display:flex;flex-direction:column;gap:12px">
    <div style="display:flex;align-items:baseline;justify-content:space-between">
      <h3 style="margin:0;font-family:{HEAD};font-size:40px;letter-spacing:-0.02em">Where the air comes from</h3>
      <div style="font-size:21px;color:{INK2}">Filled symbols: sampled in {last_year}</div>
    </div>
    {mapsvg}
  </figure>
  <div style="display:flex;flex-direction:column;gap:26px">
    <div style="padding:24px 30px;background:#DCE7F5;display:flex;flex-direction:column;gap:6px">
      <div style="font-family:{HEAD};font-weight:700;font-size:84px;line-height:1;letter-spacing:-0.03em">{n_rounded}</div>
      <div style="font-size:25px;line-height:1.4">measurements of these four gases by MAGICC since 1997: {n_flask / 1000:,.0f}k from flask pairs, {n_pfp / 1000:,.0f}k from PFPs. All published, preliminary results left out.</div>
    </div>
    <ul style="margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:14px">{tl_html}</ul>
  </div>
</div>
</section>

<section style="display:flex;flex-direction:column;gap:24px">
<div style="display:flex;align-items:center;gap:24px">
<div style="font-size:24px;font-weight:800;letter-spacing:0.16em;color:{BLUE};flex:none">PART 2 · THE TRENDS: ALL FOUR KEEP CLIMBING</div>
<div style="height:3px;background:{INK};flex:1"></div>
<div style="font-size:22px;color:{INK2};display:flex;gap:28px;align-items:center">
<span><svg width="40" height="12"><line x1="0" x2="40" y1="6" y2="6" stroke="{BLUE}" stroke-width="4"/></svg> global trend</span>
<span><svg width="40" height="12"><line x1="0" x2="40" y1="6" y2="6" stroke="{BLUE_LT}" stroke-width="2.5"/></svg> monthly global mean</span>
<span><svg width="18" height="18" style="vertical-align:-3px"><circle cx="9" cy="9" r="7" fill="{ORANGE}"/></svg> latest year</span>
</div>
</div>
<div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:56px">{panels}</div>
</section>

<section style="display:flex;flex-direction:column;gap:24px">
{section("PART 3 · THE IMPACT")}
<div style="display:grid;grid-template-columns:560px 600px 1fr;gap:56px">
  <article style="display:flex;flex-direction:column;gap:12px">
    <h3 style="margin:0;font-family:{HEAD};font-size:40px;letter-spacing:-0.02em">Heating keeps growing</h3>
    <p style="margin:0;font-size:23px;line-height:1.4;color:{INK2}">NOAA’s Annual Greenhouse Gas Index (1990 = 1).</p>
    {aggichart}
  </article>
  <article style="display:flex;flex-direction:column;gap:12px">
    <h3 style="margin:0;font-family:{HEAD};font-size:40px;letter-spacing:-0.02em">Who adds the heat, {aggi_last["year"]}</h3>
    <p style="margin:0;font-size:23px;line-height:1.4;color:{INK2}">Radiative forcing since 1750. <strong style="color:{INK}">Blue:</strong> measured by MAGICC.</p>
    {fbars}
  </article>
  <article style="display:flex;flex-direction:column;gap:6px">
    <h3 style="margin:0;font-family:{HEAD};font-size:40px;letter-spacing:-0.02em">Then and now</h3>
    <p style="margin:0 0 6px;font-size:23px;line-height:1.4;color:{INK2}">Before industry (1750) vs {co2["ann"][-1][0]}; warming per kg vs CO₂ over 100 yr.</p>
    {then_now()}
  </article>
</div>
</section>
</main>

<footer style="height:196px;flex:none;margin-top:16px;background:{NAVY};color:#fff;box-sizing:border-box;padding:24px {PAD}px;display:grid;grid-template-columns:1fr auto auto;gap:56px;align-items:center">
  <div style="font-size:19px;line-height:1.5;color:#D5DEEA">
    <strong style="color:#fff">Data:</strong> NOAA GML global trends (gml.noaa.gov/ccgg/trends, monthly values through Dec {int(co2["mm"][-1][0])}; NOAA may still revise the latest year slightly) and Annual Greenhouse Gas Index (gml.noaa.gov/aggi).
    Global means use only background glass flask pairs from remote marine sites. Sites and counts: NOAA GML surface-flask (version 2026-07-17), surface-PFP and aircraft-PFP releases (versions 2023-08 to 2026-12)
    (DOIs 10.15138/ flasks: wkgj-f215, VNCZ-M766, 53g1-x417, p646-pa37 for CO₂, CH₄, N₂O, SF₆; surface PFPs: gr3w-qm07, 35JE-6D55, C11N-KD82, 5R14-K382; aircraft PFPs: 39HR-9N34).
    Repeatability from those releases. Lifetimes, warming per kg (GWP-100) and 1750 values: IPCC AR6 WG1 (2021). Map: Natural Earth.
  </div>
  <div style="display:flex;gap:28px">
    <div style="display:flex;flex-direction:column;align-items:center;gap:8px"><div style="background:#fff;padding:10px"><img src="{q_trends}" width="110" height="110" style="display:block"></div><div style="font-size:17px">Trends</div></div>
    <div style="display:flex;flex-direction:column;align-items:center;gap:8px"><div style="background:#fff;padding:10px"><img src="{q_aggi}" width="110" height="110" style="display:block"></div><div style="font-size:17px">AGGI</div></div>
  </div>
  <div style="display:flex;gap:28px;align-items:center">
    <img src="logos/noaa_logo.svg" width="140" height="140" style="display:block">
    <div style="background:#fff;padding:18px 22px"><img src="logos/cires_logo.svg" height="96" style="display:block"></div>
  </div>
</footer>
</div>
</body></html>'''
    (HERE / "poster.html").write_text(page)
    print(f"wrote {HERE / 'poster.html'}: {n_active} active sites, {ntot:,} MAGICC measurements")


if __name__ == "__main__":
    build()
