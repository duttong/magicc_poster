#!/usr/bin/env python3
"""Build poster_landscape.html: a 36 x 24 in (3456 x 2304 px) three-panel MAGICC poster.

Panel 1: overview (from the portrait poster, trends only). Panel 2: laser spectroscopy,
the Picarro cavity ring-down analyzer. Panel 3: gas chromatography and the electron
capture detector, for SF6. Reuses data loading and styles from build_poster.py.

Drawings are schematic. The ring-down and spectrum plots are computed illustrations and
say so; the chromatogram is real (data/chromatograms/sf6_example.csv).

    python3 poster/build_landscape.py && node poster/make_pdf.js landscape
"""
import csv
import math
import random
import re

from build_poster import (BLUE, BLUE_LT, BODY, DATA, GASES, GRID, HEAD, HERE, INK, INK2, MONO,
                          NAVY, ORANGE, ORANGE_DK, SURF, gas_data, magicc_counts, sites, t, world_map)

W, H = 3456, 2304
PW = W // 3            # one panel
PAD = 58
CW = PW - 2 * PAD      # 1036
O2C = "#8C98AA"        # oxygen in the GC drawings
PALE = "#DCE7F5"
WARM = "#FBE6DA"

# the example chromatogram: heights above baseline as integrated by GCwerks
AIR_HT, REF_HT, REF_PPT = 27208.68, 21777.63, 10.2


def svg(w, h, body, label):
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}" '
            f'style="display:block">{"".join(body)}</svg>')


def line(x1, y1, x2, y2, c=INK, w=3, extra=""):
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" '
            f'stroke-width="{w}" stroke-linecap="round" {extra}/>')


def arrow(x1, y1, x2, y2, c=INK, w=4, head=14):
    a = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - head * math.cos(a), y2 - head * math.sin(a)
    px, py = -math.sin(a) * head * 0.55, math.cos(a) * head * 0.55
    return (line(x1, y1, bx, by, c, w) +
            f'<polygon points="{x2:.1f},{y2:.1f} {bx + px:.1f},{by + py:.1f} {bx - px:.1f},{by - py:.1f}" fill="{c}"/>')


def dot(x, y, r, c, extra=""):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" {extra}/>'


def rect(x, y, w, h, fill, rx=0, stroke="none", sw=0):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def poly(pts, c, w=3.5, extra=""):
    return (f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" '
            f'stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {extra}/>')


def sub(s, n):
    """Formula subscript inside svg text."""
    return f'{s}<tspan dy="5" font-size="70%">{n}</tspan><tspan dy="-5">&#8203;</tspan>'


def co2(x, y, s=1.0):
    return (line(x - 26 * s, y - 4 * s, x + 26 * s, y - 4 * s, INK2, 3 * s) + line(x - 26 * s, y + 4 * s, x + 26 * s, y + 4 * s, INK2, 3 * s)
            + dot(x - 27 * s, y, 12 * s, BLUE) + dot(x + 27 * s, y, 12 * s, BLUE) + dot(x, y, 13 * s, INK))


def sf6(x, y, s=1.0):
    b = []
    for k in range(6):
        a = math.radians(30 + 60 * k)
        px, py = x + 17 * s * math.cos(a), y + 17 * s * math.sin(a)
        b.append(line(x, y, px, py, INK2, 2.5 * s) + dot(px, py, 7.5 * s, ORANGE, 'stroke="#fff" stroke-width="1"'))
    return "".join(b) + dot(x, y, 9 * s, INK)


# ---------------------------------------------------------------- panel 1
def trend_tile(g):
    d = gas_data(g["key"])
    w, h = 498, 150
    ml, mr, mt, mb = 6, 14, 14, 30
    x0, x1 = 1979, 2026
    lo, hi = min(v[2] for v in d["mm"]), max(v[2] for v in d["mm"])
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    sx = lambda x: ml + (x - x0) / (x1 - x0) * (w - ml - mr)
    sy = lambda v: mt + (hi - v) / (hi - lo) * (h - mt - mb)
    s = [line(ml, h - mb, w - mr, h - mb, INK, 2)]
    for yr in (1980, 1990, 2000, 2010, 2020):
        s.append(line(sx(yr), h - mb, sx(yr), h - mb + 6, INK, 2))
        s.append(t(sx(yr), h - 4, str(yr), 18, anchor="start" if yr == 1980 else "middle"))
    s.append(poly([(sx(a), sy(tr)) for a, _, tr in d["mm"]], BLUE, 5))
    y0, v0 = d["ann"][0]
    yl, vl = d["ann"][-1]
    s.append(dot(sx(y0 + 0.5), sy(v0), 7, INK, 'stroke="#fff" stroke-width="2.5"'))
    s.append(dot(sx(yl + 0.5), sy(vl), 9, ORANGE, 'stroke="#fff" stroke-width="3"'))
    under = [sy(tr) for a, _, tr in d["mm"] if sx(a) < sx(y0 + 0.5) + 135]
    s.append(t(sx(y0 + 0.5) + 2, min(under) - 14, f"{y0}: {g['fmt'](v0)}", 20, 600, INK))
    how = "GC" if g["key"] == "sf6" else "LASER"
    bg, fg = (WARM, ORANGE_DK) if how == "GC" else (PALE, BLUE)
    return f'''<article style="border-top:5px solid {INK};padding-top:10px;display:flex;flex-direction:column;gap:4px">
<div style="display:flex;justify-content:space-between;align-items:baseline"><div style="font-family:{HEAD};font-weight:700;font-size:30px;letter-spacing:-0.02em">{g["name"]} <span style="font-family:{MONO};font-size:27px;color:{INK2}">{g["f"]}</span></div>
<div style="font-size:17px;font-weight:800;letter-spacing:0.08em;padding:3px 10px;background:{bg};color:{fg}">{how}</div></div>
<div><span style="font-family:{HEAD};font-weight:700;font-size:48px;line-height:1;letter-spacing:-0.03em">{g["big"](vl)}</span> <span style="font-size:24px;font-weight:700">{g["unit"]}</span> <span style="font-size:20px;color:{INK2}">in {yl}</span></div>
{svg(w, h, s, g["name"] + " global trend")}</article>'''


# ---------------------------------------------------------------- panel 2
def vibration_svg():
    w, h = 400, 236
    s = [co2(118, 60, 1.5), arrow(60, 24, 94, 24, ORANGE, 4), arrow(142, 24, 176, 24, ORANGE, 4), arrow(134, 96, 100, 96, ORANGE, 4),
         t(118, 130, sub("CO", 2), 24, 700, INK, "middle"),
         ]
    x, y = 305, 66
    for a in (35, 145, 215, 325):
        px, py = x + 42 * math.cos(math.radians(a)), y + 34 * math.sin(math.radians(a))
        s.append(line(x, y, px, py, INK2, 4) + dot(px, py, 11, BLUE_LT, f'stroke="{INK2}" stroke-width="2"'))
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        near, far = (x + 58 * c, y + 48 * q), (x + 88 * c, y + 72 * q)
        s.append(arrow(*(near + far if c > 0 else far + near), ORANGE, 4, 12))   # two bonds stretch, two shrink
    s += [dot(x, y, 19, INK), t(x, 160, sub("CH", 4), 24, 700, INK, "middle"),
          t(118, 158, "absorbs at", 20, 400, INK2, "middle"), t(118, 184, "1.60 µm", 24, 700, ORANGE_DK, "middle"),
          t(x, 188, "absorbs at", 20, 400, INK2, "middle"), t(x, 214, "1.65 µm", 24, 700, ORANGE_DK, "middle")]
    return svg(w, h, s, "Carbon dioxide and methane molecules stretching as they absorb infrared light")


def cavity_svg():
    w, h = CW, 440
    m1, m2, m3 = (330, 150), (330, 300), (840, 225)
    s = [rect(258, 62, 636, 320, "#FFFFFF", 26, INK, 5)]
    # gas ports
    s += [rect(400, 26, 34, 38, "#FFFFFF", 0, INK, 4), rect(740, 380, 34, 38, "#FFFFFF", 0, INK, 4),
          arrow(417, 8, 417, 92, BLUE, 6, 18), arrow(757, 350, 757, 436, BLUE, 6, 18),
          t(448, 42, "dry sample air in", 22, 700, BLUE), t(730, 418, "air out to pump", 22, 700, BLUE, "end")]
    # molecules
    rnd = random.Random(4)
    for x, y, a in ((452, 128, 20), (560, 330, -30), (668, 122, 60), (470, 226, 0), (610, 236, 35), (690, 326, 10), (812, 130, -20), (408, 335, 45)):
        s.append(f'<g transform="rotate({a} {x} {y})">{co2(x, y, 0.62)}</g>')
    # beams: laser is collinear with M1->M3, detector with M3->M2
    sl1 = (m3[1] - m1[1]) / (m3[0] - m1[0])
    sl2 = (m3[1] - m2[1]) / (m3[0] - m2[0])
    lx, dx = 196, 176
    ly, dy = m1[1] - (m1[0] - lx) * sl1, m2[1] - (m2[0] - dx) * sl2
    s.append(line(lx, ly, *m1, ORANGE, 8))
    s.append(f'<polygon points="{m1[0]},{m1[1]} {m3[0]},{m3[1]} {m2[0]},{m2[1]}" fill="none" stroke="{ORANGE}" stroke-width="16" stroke-opacity="0.18" stroke-linejoin="round"/>')
    s.append(f'<polygon points="{m1[0]},{m1[1]} {m3[0]},{m3[1]} {m2[0]},{m2[1]}" fill="none" stroke="{ORANGE}" stroke-width="6" stroke-linejoin="round"/>')
    s.append(line(*m2, dx, dy, ORANGE, 4, 'stroke-dasharray="2 11"'))
    for (ax, ay), (bx, by) in ((m1, m3), (m3, m2)):
        mx, my = ax + (bx - ax) * 0.52, ay + (by - ay) * 0.52
        ex, ey = ax + (bx - ax) * 0.55, ay + (by - ay) * 0.55
        s.append(arrow(mx, my, ex, ey, ORANGE, 6, 24))
    # mirrors
    for (x, y), a in ((m1, -36), (m2, 36)):
        s.append(f'<g transform="rotate({a} {x} {y})">{rect(x - 9, y - 40, 12, 80, INK, 3)}</g>')
    s.append(f'<path d="M{m3[0] - 6},{m3[1] - 56} Q{m3[0] + 22},{m3[1]} {m3[0] - 6},{m3[1] + 56} L{m3[0] + 20},{m3[1] + 56} L{m3[0] + 20},{m3[1] - 56} Z" fill="{INK}"/>')
    s += [t(292, 98, "mirror", 20, 600, INK), t(292, 368, "mirror", 20, 600, INK), t(876, 312, "mirror", 20, 600, INK, "end")]
    # laser and detector
    s += [rect(6, ly - 42, 190, 76, NAVY, 10), t(101, ly + 5, "Tunable laser", 23, 700, "#fff", "middle"),
          rect(6, dy - 36, 170, 76, BLUE, 10), t(91, dy + 10, "Light detector", 22, 700, "#fff", "middle"),
          t(6, dy + 66, "sees the tiny leak", 20), t(6, dy + 90, "through one mirror", 20)]
    s += [t(910, 178, "15–20", 40, 700, ORANGE_DK, family=HEAD), t(910, 206, "km of light", 21), t(910, 230, "path inside", 21), t(910, 254, "one small", 21), t(910, 278, "cell", 21)]
    return svg(w, h, s, "Cavity ring-down: a laser beam circulates between three mirrors through the sample air and a detector watches the light leaking out")


TAU0, TAU1 = 60.0, 40.0     # illustration only


def ringdown_svg():
    w, h = 500, 350
    ml, mr, mt, mb = 48, 12, 20, 62
    sx = lambda x: ml + x / 240 * (w - ml - mr)
    sy = lambda y: h - mb - y * (h - mt - mb)
    s = [line(ml, mt, ml, h - mb, INK, 2), line(ml, h - mb, w - mr, h - mb, INK, 2)]
    for v in (0, 60, 120, 180, 240):
        s.append(t(sx(v), h - mb + 24, str(v), 19, anchor="end" if v == 240 else "middle"))
    s.append(t(sx(120), h - 8, "millionths of a second after laser off", 20, anchor="middle"))
    s.append(f'<text transform="translate(26 {(mt + h - mb) / 2:.0f}) rotate(-90)" text-anchor="middle" font-family="{BODY}" font-size="20" fill="{INK2}">light at detector</text>')
    for tau, c in ((TAU0, BLUE), (TAU1, ORANGE)):
        s.append(poly([(sx(x), sy(math.exp(-x / tau))) for x in range(0, 241, 3)], c, 5))
    s += [t(sx(66), sy(0.47), "laser between lines:", 21, 700, INK), t(sx(66), sy(0.47) + 26, "only the mirrors lose light", 20),
          line(sx(63), sy(0.45), sx(48), sy(math.exp(-48 / TAU0)), INK2, 2),
          t(ml + 12, sy(0.115), sub("on a CO", 2), 21, 700, INK), t(ml + 12, sy(0.115) + 25, "line: faster", 20)]
    return svg(w, h, s, "Illustration of light decaying in the cavity, faster when carbon dioxide absorbs")


def spectrum_svg():
    w, h = 500, 350
    ml, mr, mt, mb = 48, 12, 20, 62
    sx = lambda x: ml + (x + 1) / 2 * (w - ml - mr)
    ytop = 1.35 / TAU1
    sy = lambda y: h - mb - y / ytop * (h - mt - mb)
    loss = lambda x: 1 / TAU0 + (1 / TAU1 - 1 / TAU0) / (1 + (x / 0.2) ** 2)
    base = loss(1)
    s = [line(ml, mt, ml, h - mb, INK, 2), line(ml, h - mb, w - mr, h - mb, INK, 2),
         t(sx(0), h - mb + 24, "1.60 µm", 19, anchor="middle"),
         t(sx(0), h - 8, "laser wavelength, stepped across one line", 20, anchor="middle"),
         f'<text transform="translate(26 {(mt + h - mb) / 2:.0f}) rotate(-90)" text-anchor="middle" font-family="{BODY}" font-size="20" fill="{INK2}">light lost</text>',
         line(ml, sy(base), w - mr, sy(base), BLUE, 2.5, 'stroke-dasharray="7 8"')]
    xs = [-1 + 2 * i / 100 for i in range(101)]
    s.append(poly([(sx(x), sy(loss(x))) for x in xs], INK2, 3))
    for i in range(17):
        x = -1 + i / 8
        c = ORANGE if i == 8 else BLUE if abs(x) > 0.8 else INK
        s.append(dot(sx(x), sy(loss(x)), 10 if i == 8 else 7, c, 'stroke="#fff" stroke-width="2"'))
    s += [arrow(sx(0), sy(base) - 2, sx(0), sy(loss(0)) + 14, ORANGE, 4),
          t(sx(0.24), sy(loss(0)) - 8, "peak height", 21, 700, INK), t(sx(0.24), sy(loss(0)) + 18, sub("= how much CO", 2), 20),
          t(sx(0), sy(base) + 34, "loss from the mirrors alone", 20, anchor="middle")]
    return svg(w, h, s, "Illustration of light loss measured at steps across one carbon dioxide absorption line")


# ---------------------------------------------------------------- panel 3
def gc_flow_svg():
    w, h = CW, 354
    s = []
    y = 74
    # tubing
    s.append(line(96, y, 752, y, INK, 6))
    # carrier tank
    s += [rect(20, 28, 56, 104, BLUE_LT, 20, INK, 4), rect(38, 10, 20, 20, INK, 3), line(76, y, 96, y, INK, 6),
          t(0, 164, "Carrier gas", 21, 700, INK)]
    # valve + loop
    s += [f'<path d="M206,56 C176,-6 304,-6 274,56" fill="none" stroke="{ORANGE}" stroke-width="7"/>', dot(240, y, 36, "#FFFFFF", f'stroke="{INK}" stroke-width="5"'),
          line(222, y, 258, y, INK, 6), t(240, 138, "Valve injects a fixed", 21, 700, INK, "middle"), t(240, 164, "loop of sample air", 21, 700, INK, "middle")]
    # oven with coil
    s += [rect(400, 6, 264, 130, "#FFFFFF", 12, INK, 5)]
    s += [rect(403, y - 5, 258, 10, "#FFFFFF"), line(403, y, 440, y, INK, 6), line(624, y, 661, y, INK, 6)]
    s.append(poly([(440 + i / 360 * 184 + 22 * math.sin(i / 360 * 12 * math.pi), y + 42 * math.sin(i / 360 * 12 * math.pi + math.pi / 2)) for i in range(0, 361)], BLUE, 7))
    s.append(t(532, 164, "Packed column in an oven", 21, 700, INK, "middle"))
    # ECD + signal
    s += [rect(752, 34, 104, 80, NAVY, 10), t(804, 83, "ECD", 28, 700, "#fff", "middle"), t(804, 164, "Detector", 21, 700, INK, "middle")]
    s += [arrow(858, y, 902, y, INK, 5, 18), rect(908, 18, 122, 104, "#FFFFFF", 8, INK, 4),
          poly([(918 + i, 108 - 74 * math.exp(-((i - 30) / 7) ** 2) - 44 * math.exp(-((i - 72) / 9) ** 2)) for i in range(0, 103, 2)], ORANGE, 4),
          t(969, 164, "Signal", 21, 700, INK, "middle")]
    # the race: three snapshots of the inside of the column
    rnd = random.Random(7)
    X0, X1 = 170, w - 6
    rows_ = [("Start", 190, {"o": (.05, .02), "s": (.05, .02), "n": (.05, .02)}),
             ("Midway", 236, {"o": (.60, .035), "s": (.40, .03), "n": (.25, .03)}),
             ("Finish", 282, {"o": (None, 0), "s": (.90, .035), "n": (.56, .04)})]
    for lab, yy, bands in rows_:
        s.append(t(0, yy + 25, lab, 23, 700, INK))
        s.append(rect(X0, yy, X1 - X0, 36, "#FFFFFF", 18, INK, 3))
        for xx in range(int(X0) + 18, int(X1) - 10, 19):      # packing beads
            for k in range(2):
                s.append(dot(xx + (9 if k else 0), yy + 11 + 14 * k, 6.5, "#E3E9F1"))
        for key, c, n in (("o", O2C, 26), ("n", BLUE, 13), ("s", ORANGE, 13)):
            m, sd = bands[key]
            if m is None:
                continue
            for _ in range(n):
                px = min(max(rnd.gauss(m, sd), 0.015), 0.985)
                s.append(dot(X0 + px * (X1 - X0), yy + rnd.uniform(8, 28), 5.5, c))
    tx = lambda f: X0 + f * (X1 - X0)
    # legend row
    ly = h - 6
    for x, c, lab in ((170, O2C, "oxygen: barely sticks, exits first"), (536, ORANGE, sub("SF", 6)), (636, BLUE, sub("N", 2) + "O: sticks longest, exits last")):
        s += [dot(x + 7, ly - 7, 8, c), t(x + 24, ly, lab, 21, 500, INK)]
    return svg(w, h, s, "Gas chromatograph: carrier gas pushes a loop of air through a packed column, where gases separate, to the detector")


def ecd_cell(with_sf6):
    w, h = 502, 292
    s = [rect(56, 26, 390, 180, "#FFFFFF", 14, INK, 5)]
    s += [rect(120, 30, 230, 13, "#C9A227", 2), rect(120, 189, 230, 13, "#C9A227", 2)]
    s += [arrow(4, 116, 52, 116, INK, 6, 18)]
    # collector electrode
    s += [rect(404, 78, 16, 76, INK, 4), line(420, 116, 494, 116, INK, 5)]
    # beta tracks
    for x, y0, x2, y2 in ((150, 44, 176, 92), (236, 44, 214, 90), (318, 44, 340, 88), (190, 188, 166, 142), (286, 188, 306, 144)):
        s.append(arrow(x, y0, x2, y2, "#8A6D0F", 3, 11))
    e = [(120, 104), (150, 124), (196, 112), (232, 134), (262, 98), (286, 122), (330, 112), (352, 136), (366, 94), (384, 118), (246, 162), (346, 164)]
    mol = [(142, 116), (232, 114), (320, 120)] if with_sf6 else []
    free = [e[8], e[9], e[10]] if with_sf6 else e
    for x, y in free:
        s.append(dot(x, y, 10, BLUE) + line(x - 5, y, x + 5, y, "#fff", 2.5))
    for x, y in mol:
        s.append(sf6(x, y, 1.15))
        s.append(dot(x + 26, y - 22, 10, BLUE, 'stroke="#fff" stroke-width="2"') + line(x + 21, y - 22, x + 31, y - 22, "#fff", 2.5))
    # pulses
    n = 14 if with_sf6 else 6
    yb = 276
    x0, x1 = 56, 446
    step = (x1 - x0) / n
    pts = [(x0, yb)]
    for i in range(n):
        a = x0 + step * (i + 0.5)
        pts += [(a - 4, yb), (a - 4, yb - 40), (a + 4, yb - 40), (a + 4, yb)]
    pts.append((x1, yb))
    s.append(poly(pts, ORANGE if with_sf6 else INK, 3.5))
    s.append(t(0, 306, "many electrons left: slow pulses, low signal" if not with_sf6 else "few electrons left: fast pulses, high signal", 21, 700, INK))
    s = ['<g transform="translate(0 -22)">'] + s + ["</g>"]
    return svg(w, h, s, "Electron capture detector cell " + ("with SF6 capturing electrons" if with_sf6 else "with only carrier gas"))


def chrom():
    out = []
    with open(DATA / "chromatograms" / "sf6_example.csv") as f:
        rdr = csv.reader(x for x in f if not x.startswith("#"))
        next(rdr)
        out = [tuple(map(float, r)) for r in rdr]
    b1 = sorted(r[1] for r in out)[20]
    b2 = sorted(r[2] for r in out)[20]
    return [(x, (a - b1) / 1000, (r - b2) / 1000) for x, a, r in out]


def chrom_svg(d):
    w, h = 640, 346
    ml, mr, mt, mb = 56, 8, 30, 58
    ymax = 45
    sx = lambda x: ml + (x - 30) / (300 - 30) * (w - ml - mr)
    sy = lambda y: h - mb - y / ymax * (h - mt - mb)
    s = []
    for v in (0, 10, 20, 30, 40):
        s += [line(ml, sy(v), w - mr, sy(v), INK if v == 0 else GRID, 2 if v == 0 else 1.5), t(ml - 9, sy(v) + 7, str(v), 19, anchor="end")]
    for m in (1, 2, 3, 4, 5):
        s.append(t(sx(60 * m), h - mb + 25, str(m), 19, anchor="middle" if m < 5 else "end"))
    s.append(t(sx(165), h - 6, "minutes after injection", 20, anchor="middle"))
    s.append(t(0, 17, "Detector signal, thousand counts", 20))
    seg = [(x, a) for x, a, _ in d if 30 <= x <= 300]
    pk = [(x, a) for x, a in seg if 137 <= x <= 164]
    s.append(f'<polygon points="{sx(137):.1f},{sy(pk[0][1]):.1f} ' + " ".join(f"{sx(x):.1f},{sy(a):.1f}" for x, a in pk) + f'" fill="{ORANGE}" fill-opacity="0.85"/>')
    clip = (f'<clipPath id="cc"><rect x="{ml}" y="{mt}" width="{w - ml - mr}" height="{h - mt - mb + 3}"/></clipPath>')
    s.append(clip + f'<g clip-path="url(#cc)">{poly([(sx(x), sy(min(a, 200))) for x, a in seg], BLUE, 4)}</g>')
    halo = f'paint-order="stroke" stroke="{SURF}" stroke-width="6"'
    s += [t(sx(150), sy(30.5), sub("SF", 6), 28, 700, ORANGE_DK, "middle"),
          t(sx(99), sy(40) + 7, f'Oxygen: <tspan font-weight="400">2,800× taller</tspan>', 20, 700, INK, extra=halo),
          t(sx(254), sy(40) + 7, sub("N", 2) + "O:", 20, 700, INK, extra=halo), t(sx(254), sy(40) + 32, "8× taller", 20)]
    return svg(w, h, s, "Real chromatogram of outside air: oxygen, SF6 and N2O peaks")


def zoom_svg(d):
    w, h = 366, 346
    ml, mr, mt, mb = 6, 6, 30, 58
    lo, hi, ymax = 134, 166, 33
    sx = lambda x: ml + (x - lo) / (hi - lo) * (w - ml - mr)
    sy = lambda y: h - mb - y / ymax * (h - mt - mb)
    s = [line(ml, sy(0), w - mr, sy(0), INK, 2), t(0, 17, sub("The SF", 6) + " peak, enlarged", 20)]
    for i, c, dash in ((2, INK, 'stroke-dasharray="4 9"'), (1, ORANGE, "")):
        seg = [(r[0], r[i]) for r in d if lo <= r[0] <= hi]
        # straight baseline under the peak, as the integrator draws it
        x0, y0 = seg[0]
        x1, y1 = seg[-1]
        s.append(poly([(sx(x), sy(v - (y0 + (y1 - y0) * (x - x0) / (x1 - x0)))) for x, v in seg], c, 5 if i == 1 else 4, dash))
    s += [t(sx(151.7), sy(25.5), "outside air", 21, 700, ORANGE_DK), t(sx(134.5), sy(20), "reference", 21, 700, INK), t(sx(134.5), sy(20) + 25, "tank", 21, 700, INK),
          t(w / 2, h - 28, "about 27 seconds", 19, anchor="middle"),
          line(sx(137), h - 48, sx(164), h - 48, INK2, 2)]
    return svg(w, h, s, "SF6 peak of outside air compared with the reference tank")


# ---------------------------------------------------------------- page
def h3(s):
    return f'<h3 style="margin:0;font-family:{HEAD};font-size:37px;line-height:1.1;letter-spacing:-0.02em">{s}</h3>'


def p(s, size=24, color=INK, extra=""):
    return f'<p style="margin:0;font-size:{size}px;line-height:1.4;color:{color};{extra}">{s}</p>'


def build():
    mapsvg, act, last_year = world_map(sites(), CW, 500)
    mapsvg = re.sub(r"<text[^>]*>30°S</text>", "", mapsvg)   # collides with the Samoa label here
    mapsvg = re.sub(r'(<text x="[\d.]+" y=")([\d.]+)("[^>]*>Am\. Samoa)', lambda m: f"{m[1]}{float(m[2]) - 40:.1f}{m[3]}", mapsvg)   # clear of an aircraft site
    ntot = sum(magicc_counts().values())
    d = chrom()
    o2 = max(r[1] for r in d)
    print(f"oxygen/SF6 height ratio {o2 * 1000 / AIR_HT:.0f}; air/ref {AIR_HT / REF_HT:.3f} -> {REF_PPT * AIR_HT / REF_HT:.2f} ppt")
    steps = [("Fill.", f"People fill glass flasks with air at {act['surface-flask']} sites and on ships. Automated flask packages (PFPs) fill themselves at {act['surface-pfp']} towers and sites and on aircraft."),
             ("Ship.", "The flasks travel to NOAA in Boulder, Colorado."),
             ("Measure.", "MAGICC dries the air and shares it among its analyzers: <strong>lasers</strong> for CO₂, CH₄ and N₂O, a <strong>gas chromatograph (GC)</strong> for SF₆."),
             ("Calibrate.", "Tanks of air with known amounts of each gas are measured between samples.")]
    step_html = "".join(
        f'<li style="display:flex;gap:16px"><div style="flex:none;width:42px;height:42px;border-radius:21px;background:{INK};color:#fff;display:flex;align-items:center;justify-content:center;font-family:{HEAD};font-weight:700;font-size:23px">{i + 1}</div>'
        f'<div style="font-size:25px;line-height:1.38"><strong>{a}</strong> {b}</div></li>' for i, (a, b) in enumerate(steps))
    tiles = "".join(trend_tile(g) for g in GASES)

    def head(i, eyebrow, title, subt):
        return (f'<div style="width:{PW}px;box-sizing:border-box;padding:36px {PAD}px 0;display:flex;flex-direction:column;gap:12px;position:relative">'
                f'<div style="font-size:22px;font-weight:700;letter-spacing:0.13em;color:{BLUE_LT}">{eyebrow}</div>'
                f'<div style="font-family:{HEAD};font-weight:700;font-size:{112 if i == 0 else 78}px;line-height:{0.9 if i == 0 else 1.0};letter-spacing:-0.035em">{title}</div>'
                f'<div style="font-size:{32 if i == 0 else 30}px;line-height:1.28;{"font-family:" + HEAD + ";font-weight:700;color:#F2894E" if i == 0 else "color:#D5DEEA"}">{subt}</div></div>')

    ecd_steps = [("Make electrons.", "Radioactive nickel-63 emits beta particles. They ionize the carrier gas, freeing a cloud of slow electrons."),
                 ("Lose electrons.", "SF<sub>6</sub> + e<sup>−</sup> → SF<sub>6</sub><sup>−</sup>. Oxygen and N<sub>2</sub>O capture electrons too, though weakly, so the column must separate them first."),
                 ("Count the loss.", "Voltage pulses collect free electrons. To keep the current steady the detector pulses faster. That rate is the signal.")]
    ecd_html = "".join(f'<div style="font-size:21px;line-height:1.38;border-top:4px solid {INK};padding-top:8px"><strong>{a}</strong> {b}</div>' for a, b in ecd_steps)
    col = f'width:{PW}px;box-sizing:border-box;padding:32px {PAD}px 0;display:flex;flex-direction:column;justify-content:space-between'

    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>MAGICC: how NOAA measures greenhouse gases</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&amp;family=JetBrains+Mono:wght@500;700&amp;family=Space+Grotesk:wght@500;700&amp;display=swap" rel="stylesheet">
<style>body{{margin:0;background:{SURF}}} sub,sup{{font-size:0.65em;line-height:0}} p{{text-wrap:pretty}}</style></head><body>
<div style="width:{W}px;height:{H}px;position:relative;overflow:hidden;background:{SURF};color:{INK};font-family:{BODY};display:flex;flex-direction:column">
<header style="height:298px;flex:none;background:{NAVY};color:#fff;display:flex;position:relative;overflow:hidden">
{head(0, "NOAA GLOBAL MONITORING LABORATORY", "MAGICC", "Measurement of Atmospheric Gases<br>that Influence Climate Change")}
{head(1, "HOW IT WORKS · LASER SPECTROSCOPY · CO₂ AND CH₄", "Timing light as it fades", "Trap laser light in a cell of air. The faster it dies away, the more greenhouse gas is in the cell.")}
{head(2, "HOW IT WORKS · GAS CHROMATOGRAPHY · SF₆", "Separate, then detect", "Sort the air into its gases, then find the one that steals electrons.")}
</header>
<main style="flex:1;min-height:0;display:flex;position:relative">
<div style="position:absolute;left:{PW}px;top:36px;bottom:20px;width:2px;background:#C3CDDB"></div>
<div style="position:absolute;left:{2 * PW}px;top:36px;bottom:20px;width:2px;background:#C3CDDB"></div>

<section class="panel" style="{col}">
<div style="display:grid;grid-template-columns:330px 1fr;gap:34px">
  <figure style="margin:0;display:flex;flex-direction:column;gap:8px"><img src="photos/magicc_03.jpg" alt="The MAGICC-3 instrument rack" style="width:330px;height:420px;object-fit:cover;object-position:center 40%;display:block">
  <figcaption style="font-size:19px;line-height:1.35;color:{INK2}">MAGICC-3 in Boulder. The Picarro laser analyzer is the gray box in the middle.</figcaption></figure>
  <div style="display:flex;flex-direction:column;gap:16px">{h3("From a flask of air to a number")}
  <ol style="margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:12px">{step_html}</ol></div>
</div>
<div style="display:flex;flex-direction:column;gap:10px">
  <div style="display:flex;justify-content:space-between;align-items:baseline">{h3("Where the air comes from")}<div style="font-size:21px;color:{INK2}"><strong style="color:{INK}">{ntot / 1e6:.1f} million</strong> measurements since 1997</div></div>
  {mapsvg}
</div>
<div style="display:flex;flex-direction:column;gap:14px">
  <div style="display:flex;justify-content:space-between;align-items:baseline">{h3("All four gases keep climbing")}<div style="font-size:21px;color:{INK2}">global averages</div></div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:18px 40px">{tiles}</div>
</div>
</section>

<section class="panel" style="{col}">
<div style="display:grid;grid-template-columns:1fr 400px;gap:30px;align-items:center">
  <div style="display:flex;flex-direction:column;gap:12px">{h3("Each gas absorbs its own colors")}
  {p("The bonds in a molecule stretch and bend at set frequencies. Infrared light that matches one is absorbed. This is how CO₂ and CH₄ trap heat, and it also gives each gas a fingerprint: a pattern of narrow absorption lines. MAGICC’s Picarro analyzer uses one laser tuned to a CO₂ line and another tuned to a CH₄ line.")}</div>
  {vibration_svg()}
</div>
<div style="display:flex;flex-direction:column;gap:10px">{h3("Inside the Picarro: a racetrack for light")}
{cavity_svg()}
{p("The laser fills the cavity with light, then shuts off. The light keeps circling between mirrors that reflect nearly all of it, and slowly leaks away. This fading is the <strong>ring-down</strong>, like a bell going quiet.")}</div>
<div style="display:grid;grid-template-columns:500px 500px;gap:36px">
  <div style="display:flex;flex-direction:column;gap:8px">{h3("1. Time the fade")}{ringdown_svg()}</div>
  <div style="display:flex;flex-direction:column;gap:8px">{h3("2. Trace the line")}{spectrum_svg()}</div>
  <div style="grid-column:1/3;font-size:19px;color:{INK2}">Illustrations, not measured data. Light lost = 1 ÷ ring-down time. Orange: laser at the center of the CO₂ line.</div>
</div>
<div style="background:{PALE};padding:22px 28px;display:grid;grid-template-columns:auto 1fr;gap:30px;align-items:center">
  <div style="text-align:center"><div style="font-family:{HEAD};font-weight:700;font-size:58px;line-height:1.1">A = ε<span style="color:{ORANGE_DK}">b</span>c</div><div style="font-size:20px;color:{INK2}">Beer’s law</div></div>
  {p(f"In a chemistry lab the path length <strong style='color:{ORANGE_DK}'>b</strong> is a 1 cm cuvette. Here it is up to 20 km, so even weak absorption by a trace gas is easy to see. Timing the fade also means a flicker in laser brightness does not matter.")}
</div>
{p("<strong>And N₂O?</strong> A second laser instrument, the Aerodyne QC-TILDAS, bounces a mid-infrared beam through a cell many times and measures the light absorbed directly.", 22, INK2)}
</section>

<section class="panel" style="{col}">
<div style="display:grid;grid-template-columns:1fr 330px;gap:30px;align-items:start">
  <div style="display:flex;flex-direction:column;gap:10px">{h3("Finding 12 molecules in a trillion")}
  {p("Air holds only about 12 parts per trillion of sulfur hexafluoride, like 12 drops of water in 20 Olympic pools. It matters because, over 100 years, a kilogram of SF₆ warms the climate 24,300 times as much as a kilogram of CO₂.")}</div>
  <figure style="margin:0;display:flex;flex-direction:column;gap:6px"><img src="photos/magicc_01.jpg" alt="Gas chromatograph H6" style="width:330px;height:168px;object-fit:cover;object-position:30% 62%;display:block"><figcaption style="font-size:19px;color:{INK2}">H6, the MAGICC GC for SF₆</figcaption></figure>
</div>
<div style="display:flex;flex-direction:column;gap:12px">{h3("Separate: a race through a packed column")}
{gc_flow_svg()}</div>
<div style="display:flex;flex-direction:column;gap:10px">{h3("Detect: the electron capture detector (ECD)")}
<div style="display:grid;grid-template-columns:1fr 1fr;gap:32px">
<div><div style="font-size:23px;font-weight:700;margin-bottom:6px">Carrier gas only <span style="font-size:20px;font-weight:400;color:{INK2}">gold: nickel-63 foil</span></div>{ecd_cell(False)}</div>
<div><div style="font-size:23px;font-weight:700;margin-bottom:6px;color:{ORANGE_DK}">SF₆ arrives <span style="font-size:20px;font-weight:400;color:{INK2}">and captures electrons</span></div>{ecd_cell(True)}</div></div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:24px">{ecd_html}</div></div>
<div style="display:flex;flex-direction:column;gap:10px">{h3("Read the chromatogram")}
<div style="display:flex;gap:30px">{chrom_svg(d)}{zoom_svg(d)}</div>
<div style="background:{WARM};padding:14px 24px;font-size:23px;line-height:1.4"><strong>Peak height gives the amount.</strong> The air peak is {AIR_HT / REF_HT:.3f} times as tall as the peak from a tank known to hold {REF_PPT} ppt: {AIR_HT / REF_HT:.3f} × {REF_PPT} ≈ <strong>{REF_PPT * AIR_HT / REF_HT:.1f} ppt</strong>.</div>
<div style="font-size:19px;line-height:1.35;color:{INK2}">Real, preliminary data from a similar NOAA GC in American Samoa, 23 Dec 2026. Final values use a full calibration.</div></div>
</section>
</main>
<footer style="height:136px;flex:none;margin-top:18px;background:{NAVY};color:#D5DEEA;box-sizing:border-box;padding:0 {PAD}px;display:flex;gap:56px;align-items:center">
  <div style="flex:1;font-size:18px;line-height:1.45"><strong style="color:#fff">Sources:</strong> Trends: NOAA GML, gml.noaa.gov/ccgg/trends, through Dec {int(gas_data("co2")["mm"][-1][0])}. Sites and counts: NOAA GML flask and PFP releases (DOIs 10.15138/wkgj-f215, VNCZ-M766, 53g1-x417, p646-pa37, 39HR-9N34 and surface PFP releases); filled map symbols were sampled in {last_year}.
  Cavity ring-down: Crosson (2008); Rella et al. (2013), doi 10.5194/amt-6-837-2013. SF₆ by GC-ECD: Hall et al. (2011), doi 10.5194/amt-4-2441-2011. Warming per kg (GWP-100): IPCC AR6 (2021). Map: Natural Earth. Instrument drawings are schematic, not to scale.</div>
  <div style="display:flex;gap:14px;align-items:center"><div style="background:#fff;padding:7px"><img src="qr/trends.svg" alt="QR code: NOAA trends page" width="88" height="88" style="display:block"></div><div style="font-size:18px;line-height:1.35">Latest<br>trends</div></div>
  <img src="logos/noaa_logo.svg" alt="NOAA" width="108" height="108"><div style="background:#fff;padding:12px 16px"><img src="logos/cires_logo.svg" alt="CIRES" height="74" style="display:block"></div>
</footer></div></body></html>'''
    (HERE / "poster_landscape.html").write_text(page)
    print("wrote", HERE / "poster_landscape.html")


if __name__ == "__main__":
    build()
