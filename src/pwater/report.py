"""PDF report (A4): status, every assumption, network plans, junction and pipe tables, method."""
from __future__ import annotations

import datetime as _dt
import math
from pathlib import Path

from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from . import __version__

NAVY = colors.HexColor("#14233c")
TEAL = colors.HexColor("#1f7a74")
GREY = colors.HexColor("#6b7280")
LIGHT = colors.HexColor("#eef1f5")
AMBER = colors.HexColor("#b45309")
RED = colors.HexColor("#b91c1c")
GREEN = colors.HexColor("#15803d")
ASSUMED_BG = colors.HexColor("#fff4e0")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=15, textColor=NAVY,
                    spaceBefore=6, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, textColor=NAVY,
                    spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("b", parent=ss["BodyText"], fontName="Helvetica", fontSize=9, leading=12, alignment=TA_LEFT)
SMALL = ParagraphStyle("s", parent=BODY, fontSize=7.5, leading=9.5, textColor=GREY)
CELL = ParagraphStyle("c", parent=BODY, fontSize=7.5, leading=9)


def _p(t, st=BODY):
    return Paragraph(t, st)


def pressure_color(p, cr):
    if p is None:
        return colors.HexColor("#1f2937")
    if p < 0:
        return RED
    if p < cr["min_pressure_m"]:
        return colors.HexColor("#ea580c")
    if p > cr["max_pressure_m"]:
        return colors.HexColor("#7c3aed")
    return GREEN


def _plan(res: dict, width: float, height: float, mode: str) -> Drawing:
    r = res["resolved"]
    cr = r["criteria"]
    pos = {n["id"]: (n["x"], n["y"]) for n in r["nodes"]}
    xs = [v[0] for v in pos.values()] + [v[0] for q in r["pipes"] for v in q.get("vertices", [])]
    ys = [v[1] for v in pos.values()] + [v[1] for q in r["pipes"] for v in q.get("vertices", [])]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    pad = 14
    legend_h = 16
    sx = (width - 2 * pad) / max(maxx - minx, 1e-6)
    sy = (height - 2 * pad - legend_h) / max(maxy - miny, 1e-6)
    s = min(sx, sy)
    ox = pad + (width - 2 * pad - s * (maxx - minx)) / 2
    oy = pad + legend_h + (height - 2 * pad - legend_h - s * (maxy - miny)) / 2

    def T(x, y):
        return ox + (x - minx) * s, oy + (y - miny) * s

    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, strokeColor=colors.HexColor("#cbd5e1"), fillColor=None, strokeWidth=0.5))
    pipes = {x["id"]: x for x in res["pipes"]}
    nodes = {x["id"]: x for x in res["nodes"]}
    dmax = max((q["diameter_mm"] for q in r["pipes"]), default=100)
    for q in r["pipes"]:
        pts = [pos[q["from"]]] + [tuple(v) for v in q.get("vertices", [])] + [pos[q["to"]]]
        flat = []
        for x, y in pts:
            flat += list(T(x, y))
        pr = pipes[q["id"]]
        if mode == "diameter":
            col = AMBER if "diameter_mm" in q.get("assumed", []) else (TEAL if q.get("sized") else NAVY)
            w = 0.6 + 2.4 * q["diameter_mm"] / dmax
        else:
            col = RED if pr["issues"] else NAVY
            w = 0.6 + 2.4 * q["diameter_mm"] / dmax
        d.add(PolyLine(flat, strokeColor=col, strokeWidth=w))
        if mode == "diameter" and len(r["pipes"]) <= 80:
            mx, my = _midpoint(pts)
            X, Y = T(mx, my)
            d.add(String(X + 2, Y + 2, f"{q['diameter_mm']:g}", fontSize=5.5, fillColor=col))
    for q in r.get("pumps", []) + r.get("valves", []):
        (x1, y1), (x2, y2) = T(*pos[q["from"]]), T(*pos[q["to"]])
        col = colors.HexColor("#be185d") if q in r.get("pumps", []) else colors.HexColor("#7c3aed")
        d.add(Line(x1, y1, x2, y2, strokeColor=col, strokeWidth=2.2, strokeDashArray=[3, 2]))
        d.add(Circle((x1 + x2) / 2, (y1 + y2) / 2, 4, fillColor=col, strokeColor=colors.white))
        d.add(String((x1 + x2) / 2 + 5, (y1 + y2) / 2 + 4, q["id"], fontSize=5.5, fillColor=col))
    for n in r["nodes"]:
        X, Y = T(*pos[n["id"]])
        if n["type"] == "reservoir":
            d.add(Rect(X - 4, Y - 4, 8, 8, fillColor=colors.HexColor("#2563eb"), strokeColor=colors.white))
        elif n["type"] == "tank":
            d.add(Rect(X - 4.5, Y - 3, 9, 6, fillColor=colors.HexColor("#0891b2"), strokeColor=colors.white))
        else:
            nr = nodes[n["id"]]
            if mode != "pressure":
                col = colors.HexColor("#334155")
            elif nr.get("p_req") is None and "p_req" in nr:
                col = RED if nr["p_min"] < 0 else colors.HexColor("#94a3b8")
            else:
                col = pressure_color(nr.get("p_min"), {**cr, "min_pressure_m": nr.get("p_req") or cr["min_pressure_m"]})
            d.add(Circle(X, Y, 2.3, fillColor=col, strokeColor=colors.white, strokeWidth=0.4))
        if len(r["nodes"]) <= 90 and (not n.get("label") or True):
            lab = n.get("label") or n["id"]
            if res.get("building_design") and n["type"] == "junction" and not n["id"].startswith("G"):
                if not n["id"].startswith("F") or mode != "pressure":
                    continue
                lab = ""
            if mode == "pressure" and n["type"] == "junction":
                lab += f" {nodes[n['id']]['p_min']:.1f}"
            d.add(String(X + 3, Y - 6, lab, fontSize=5.2, fillColor=colors.HexColor("#334155")))
    # legend
    lx = pad
    items = ([("ok", GREEN), (f"< {cr['min_pressure_m']:g} m", colors.HexColor("#ea580c")), ("negative", RED),
              (f"> {cr['max_pressure_m']:g} m", colors.HexColor("#7c3aed"))] if mode == "pressure" else
             [("given", NAVY), ("assumed", AMBER), ("sized by pwater", TEAL)])
    title = "Pressure at peak hour (m), lowest of all runs" if mode == "pressure" else "Pipe diameters (mm)"
    d.add(String(lx, 6, title, fontSize=6.5, fillColor=GREY))
    lx += 175 if mode == "pressure" else 75
    for lab, col in items:
        if mode == "pressure":
            d.add(Circle(lx, 8, 2.5, fillColor=col, strokeColor=None))
        else:
            d.add(Line(lx - 4, 8, lx + 4, 8, strokeColor=col, strokeWidth=2))
        d.add(String(lx + 6, 6, lab, fontSize=6.5, fillColor=GREY))
        lx += 12 + 4.2 * len(lab) + 10
    # scale bar
    span_m = (width - 2 * pad) / s
    nice = 10 ** math.floor(math.log10(max(span_m / 5, 1e-6)))
    for m_ in (1, 2, 5):
        if nice * m_ * s > 40:
            nice *= m_
            break
    bx = width - pad - nice * s
    d.add(Line(bx, 8, bx + nice * s, 8, strokeColor=NAVY, strokeWidth=1))
    d.add(String(bx, 11, f"{nice:g} m", fontSize=6, fillColor=GREY))
    return d


def _midpoint(pts):
    L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    half, acc = L / 2, 0.0
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a, b)
        if acc + seg >= half and seg > 0:
            t = (half - acc) / seg
            return a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
        acc += seg
    return pts[0]


def _chart(eps: dict, node_ids: list[str], width: float, height: float, title: str, unit: str) -> Drawing:
    d = Drawing(width, height)
    hours = eps["hours"]
    series = [(nid, eps["pressure"][nid]) for nid in node_ids if nid in eps["pressure"]]
    vals = [v for _, s in series for v in s] or [0, 1]
    lo, hi = min(min(vals), 0), max(vals) * 1.1 + 0.1
    pl, pb, pr_, pt = 34, 22, 10, 16
    W, H = width - pl - pr_, height - pb - pt
    d.add(String(pl, height - 11, title, fontSize=8, fillColor=NAVY, fontName="Helvetica-Bold"))
    d.add(Rect(pl, pb, W, H, strokeColor=colors.HexColor("#cbd5e1"), fillColor=None, strokeWidth=0.5))
    tmax = max(hours) or 1
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        y = pb + H * k / 4
        d.add(Line(pl, y, pl + W, y, strokeColor=LIGHT, strokeWidth=0.4))
        d.add(String(pl - 3, y - 2, f"{v:.0f}", fontSize=6, fillColor=GREY, textAnchor="end"))
    for h in range(0, int(tmax) + 1, 3):
        x = pl + W * h / tmax
        d.add(String(x, pb - 9, f"{h}h", fontSize=6, fillColor=GREY, textAnchor="middle"))
    pal = [NAVY, TEAL, AMBER, colors.HexColor("#7c3aed"), RED]
    for k, (nid, s) in enumerate(series):
        pts = []
        for h, v in zip(hours, s):
            pts += [pl + W * h / tmax, pb + H * (v - lo) / (hi - lo)]
        d.add(PolyLine(pts, strokeColor=pal[k % 5], strokeWidth=1.2))
        d.add(String(pl + W - 4, pb + H - 9 - 8 * k, nid, fontSize=6.5, fillColor=pal[k % 5], textAnchor="end"))
    d.add(String(4, pb + H / 2, unit, fontSize=6.5, fillColor=GREY))
    return d


def _tbl(data, widths, assumed_cells=(), bad_rows=(), head_rows=1):
    t = Table(data, colWidths=widths, repeatRows=head_rows)
    st = [("FONT", (0, 0), (-1, -1), "Helvetica", 7.2),
          ("LINEBELOW", (0, head_rows), (-1, -1), 0.25, colors.HexColor("#e2e8f0")),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6)]
    if head_rows:
        st += [("FONT", (0, 0), (-1, head_rows - 1), "Helvetica-Bold", 7.2),
               ("TEXTCOLOR", (0, 0), (-1, head_rows - 1), colors.white),
               ("BACKGROUND", (0, 0), (-1, head_rows - 1), NAVY)]
    else:
        st += [("BACKGROUND", (0, 0), (-1, -1), LIGHT)]
    for c, r_ in assumed_cells:
        st.append(("BACKGROUND", (c, r_), (c, r_), ASSUMED_BG))
    for r_ in bad_rows:
        st.append(("TEXTCOLOR", (-1, r_), (-1, r_), RED))
    t.setStyle(TableStyle(st))
    return t


def write_pdf(res: dict, path: str | Path, prepared_by: str = "", checked_by: str = "") -> Path:
    r = res["resolved"]
    sm, cr, dm = res["summary"], r["criteria"], r["demand"]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title=f"{r['name']} water network analysis",
                            author=prepared_by or "pwater")
    W = A4[0] - 32 * mm
    story = []
    today = _dt.date.today().isoformat()
    kind = "BUILDING COLD WATER SUPPLY: PLUMBING DESIGN" if res.get("building_design") else "WATER DISTRIBUTION NETWORK ANALYSIS"
    story += [_p(f"<font color='#1f7a74' size=8>{kind}</font>", BODY),
              _p(r["name"], H1)]
    meta = [["Location", r.get("location") or "-", "Date", today],
            ["Prepared by", prepared_by or "-", "Checked by", checked_by or "-"],
            ["Engine", res["engine"], "Program", f"pwater {__version__}"]]
    story.append(_tbl([[_p(f"<b>{a}</b>", CELL), _p(str(b), CELL), _p(f"<b>{c}</b>", CELL), _p(str(d_), CELL)]
                       for a, b, c, d_ in meta], [24 * mm, 66 * mm, 22 * mm, W - 112 * mm], head_rows=0))
    story.append(Spacer(1, 6))
    ok = sm["all_ok"]
    parts = [f"{sm['failing_nodes']} JUNCTION(S)" if sm["failing_nodes"] else "",
             f"{sm['failing_pipes']} PIPE(S)" if sm["failing_pipes"] else "",
             f"{sm.get('failing_fire', 0)} FIRE-FLOW CHECK(S)" if sm.get("failing_fire") else ""]
    status = "ALL CHECKS PASS" if ok else (", ".join(x for x in parts if x) + " OUTSIDE THE CRITERIA")
    n_ass = sm["assumed_values"]
    band = Table([[_p(f"<font color='white'><b>{status}</b></font>", BODY)],
                  [_p(f"<font color='white'>{'Indicative only: ' + str(n_ass) + ' value(s) are assumed and listed in Section ' + ('3' if res.get('building_design') else '2') + '. Replace them with surveyed or design values before relying on the results.' if n_ass else 'Every input value was given; none is assumed.'}</font>", CELL)]],
                 colWidths=[W])
    band.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), GREEN if ok else RED),
                              ("BACKGROUND", (0, 1), (-1, 1), AMBER if n_ass else NAVY),
                              ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story += [band, Spacer(1, 6)]
    for w in res["warnings"]:
        story.append(_p(f"<font color='#b91c1c'><b>Warning:</b> {w}</font>", BODY))

    if res.get("building_design"):
        _building_sections(story, res, W)
        _finish(story, res, r, W, doc, building=True)
        return path
    story.append(_p("1. Summary", H2))
    rows = [["Item", "Value", "Criterion"],
            ["Junctions / pipes / pumps", f"{r['totals']['junctions']} / {len(r['pipes'])} / {len(r['pumps'])}", ""],
            ["Total pipe length", f"{r['totals']['length_m']:,.0f} m", ""],
            ["Population served", f"{r['totals']['population']:,.0f}" if r['totals']['population'] else "-", ""],
            ["Average-day demand", f"{sm['average_lps']:.3f} L/s ({sm['average_lps'] * 86.4:,.1f} m³/day)", ""],
            ["Peak-hour demand", f"{sm['peak_lps']:.3f} L/s (factor {dm['peak_factor']:g})", ""],
            ["Source hydraulic grade", f"{sm['source_hgl']:.2f} m", ""],
            ["Lowest pressure", f"{sm['min_pressure']:.2f} m at {sm['critical_node']}", f"≥ {cr['min_pressure_m']:g} m"],
            ["Highest pressure (night)", f"{sm['max_pressure']:.2f} m", f"≤ {cr['max_pressure_m']:g} m"],
            ["Highest velocity", f"{sm['max_velocity']:.2f} m/s", f"≤ {cr['max_velocity_mps']:g} m/s"],
            ["Steepest head loss", f"{sm['max_hl_km']:.2f} m/km", f"≤ {cr['max_headloss_m_per_km']:g} m/km"]]
    for f_ in res["fire"]:
        rows.append([f"Fire flow {f_['flow_lps']:g} L/s at {f_['node']}",
                     f"residual {f_['residual_m']:.2f} m; lowest {f_['lowest_m']:.2f} m at {f_['lowest_node']}",
                     f"≥ {cr['fire_min_pressure_m']:g} m"])
    story.append(_tbl([rows[0]] + [[_p(c, CELL) for c in row] for row in rows[1:]], [55 * mm, 80 * mm, W - 135 * mm]))
    story.append(_p("Criteria are the values set for this project (editable). Velocities below "
                    f"{cr['min_velocity_mps']:g} m/s are noted, not failed: they mean low turnover, which matters "
                    "for water age, not for pressure.", SMALL))

    story.append(_p("2. Assumptions", H2))
    if res["assumptions"]:
        story.append(_p("Each value below was not in the plan or the project data and was filled in by pwater. "
                        "Cells shaded like this <font backColor='#fff4e0'>&nbsp;assumed&nbsp;</font> in the tables "
                        "of Section 4 are these values.", BODY))
        rows = [["Topic", "Assumption", "Applies to"]]
        for a in res["assumptions"]:
            rows.append([_p(a["topic"], CELL), _p(a["text"], CELL), _p(a["summary"] or "whole network", CELL)])
        story.append(_tbl(rows, [22 * mm, 95 * mm, W - 117 * mm]))
    else:
        story.append(_p("None: every value was given.", BODY))
    notes = list(r.get("source", {}).get("notes", [])) + res["notes"]
    if notes:
        story.append(_p("Source of the network and other notes", ParagraphStyle("h3", parent=BODY, fontName="Helvetica-Bold",
                                                                               spaceBefore=6)))
        for n_ in notes:
            story.append(_p("• " + n_, BODY))

    _finish(story, res, r, W, doc, building=False)
    return path


def _finish(story, res, r, W, doc, building: bool):
    dm = r["demand"]
    n0 = 3 if not building else 4
    story.append(PageBreak())
    story.append(_p(f"{n0}. " + ("Riser diagrams" if building else "Network plans"), H2))
    if building:
        story.append(_p("Schematic: height to scale (elevation in m), floor branches drawn to the right of the "
                        "risers. Fixture groups are labelled with their pressure at the peak flow.", SMALL))
    story.append(_plan(res, W, 118 * mm, "pressure"))
    story.append(Spacer(1, 6))
    story.append(_plan(res, W, 118 * mm, "diameter"))

    if res.get("eps"):
        story.append(PageBreak())
        story.append(_p("24-hour run", H2))
        jn = [x for x in res["nodes"] if x["type"] == "junction"]
        worst = sorted(jn, key=lambda x: x["p_min"])[:3]
        story.append(_chart(res["eps"], [x["id"] for x in worst], W, 70 * mm,
                            "Pressure at the three lowest junctions", "m"))
        tanks = [n["id"] for n in r["nodes"] if n["type"] == "tank"]
        if tanks:
            story.append(Spacer(1, 4))
            story.append(_chart(res["eps"], tanks, W, 60 * mm, "Tank water level", "m"))
        pat = [["Hour"] + [str(h) for h in range(0, 24, 2)],
               ["Factor"] + [f"{r['pattern'][h]:.2f}" for h in range(0, 24, 2)]]
        story += [Spacer(1, 4), _p("Demand pattern (every second hour shown)", SMALL),
                  _tbl(pat, [16 * mm] + [(W - 16 * mm) / 12] * 12)]

    story.append(PageBreak())
    story.append(_p(f"{n0 + 1}. " + ("Nodes" if building else "Junctions"), H2))
    rows = [["Node", "Type", "Elev. m", "Avg L/s", "Peak L/s", "P min m", "P max m", "Status"]]
    ass, bad = [], []
    for k, x in enumerate(res["nodes"], start=1):
        if x["type"] == "junction":
            st = ", ".join(x["issues"]) or "ok"
            rows.append([x["id"], "junction", f"{x['elevation']:.2f}", f"{x['demand_lps']:.4f}",
                         f"{x['peak_demand_lps']:.4f}", f"{x['p_min']:.2f}", f"{x['p_max']:.2f}", st])
            if "elevation" in x["assumed"]:
                ass.append((2, k))
            if "demand_lps" in x["assumed"]:
                ass += [(3, k), (4, k)]
            if x["issues"]:
                bad.append(k)
        else:
            nn = next(n for n in r["nodes"] if n["id"] == x["id"])
            if nn["type"] == "reservoir":
                rows.append([x["id"], "reservoir", "", "", "", "", "", f"head {nn['head']:.2f} m"])
                if "head" in nn["assumed"]:
                    ass.append((7, k))
            else:
                rows.append([x["id"], "tank", f"{nn['elevation']:.2f}", "", "", "", "",
                             f"floor +{nn['staging_m']:g} m, level {nn['init_level']:g}/{nn['max_level']:g} m"])
                if "elevation" in nn["assumed"]:
                    ass.append((2, k))
                if "staging_m" in nn["assumed"]:
                    ass.append((7, k))
    cw = [16 * mm, 17 * mm, 16 * mm, 17 * mm, 17 * mm, 16 * mm, 16 * mm]
    story.append(_tbl(rows, cw + [W - sum(cw)], ass, bad))

    story.append(_p(f"{n0 + 2}. Pipes", H2))
    rows = [["Pipe", "From", "To", "L m", "D mm", "C", "Q L/s", "V m/s", "hf m/km", "Status"]]
    ass, bad = [], []
    for k, x in enumerate(res["pipes"], start=1):
        st = ", ".join(x["issues"] + x["notes"]) or "ok"
        if x["sized"]:
            st = "sized; " + st
        rows.append([x["id"], x["from"], x["to"], f"{x['length']:.1f}", f"{x['diameter_mm']:g}",
                     f"{x['roughness']:g}", f"{x['flow_lps']:.3f}", f"{x['velocity']:.2f}", f"{x['hl_km']:.2f}", st])
        if "diameter_mm" in x["assumed"]:
            ass.append((4, k))
        if "roughness" in x["assumed"]:
            ass.append((5, k))
        if x["issues"]:
            bad.append(k)
    cw = [14 * mm, 14 * mm, 14 * mm, 15 * mm, 13 * mm, 10 * mm, 15 * mm, 14 * mm, 15 * mm]
    story.append(_tbl(rows, cw + [W - sum(cw)], ass, bad))
    if res["pumps"]:
        story.append(_p("Pumps", H2))
        rows = [["Pump", "From", "To", "Flow L/s", "Head gain m"]] + [
            [x["id"], x["from"], x["to"], f"{x['flow_lps']:.2f}", f"{x['head_gain_m']:.2f}"] for x in res["pumps"]]
        story.append(_tbl(rows, [25 * mm] * 5))

    if res.get("valves"):
        story.append(_p("Pressure-reducing valves", H2))
        rows = [["Valve", "From", "To", "Setting m", "Flow L/s", "Drop at peak m", "Drop at no flow m"]] + [
            [x["id"], x["from"], x["to"], f"{x['setting_m']:.1f}", f"{x['flow_lps']:.2f}", f"{x['drop_m']:.1f}",
             f"{x['drop_static_m']:.1f}"] for x in res["valves"]]
        story.append(_tbl(rows, [W / 7] * 7))

    story.append(_p(f"{n0 + 3}. Method", H2))
    method = [
        f"Hydraulics solved by {res['engine']}, the U.S. EPA's open-source network solver, demand-driven, with "
        "Hazen-Williams head loss: h<sub>f</sub> = 10.67 L Q<super>1.852</super> / (C<super>1.852</super> "
        "D<super>4.87</super>).",
        "Fixture units per floor from the RNPCP fixture unit table; each riser segment carries the peak flow of the "
        "fixture units beyond it by Hunter's curve (UPC Appendix A, the same curve as IPC Table E103.3(3)); "
        "the flush-valve curve is used where flushometers are fitted. Each floor's fixture group draws the "
        "difference, so EPANET's riser flows equal Hunter's flows.",
        "Peak run for the minimum flowing pressure at every floor; near-zero flow run for the static pressure "
        "(pressure-reducing valve zones). Roof tanks are taken at their low water level. Booster pump heads are "
        "set so the worst floor they serve gets its minimum pressure plus 1 m; EPANET draws the pump curve through "
        "that one duty point.",
        "Pipes are first sized for the velocity limit at their peak flow, then enlarged where a floor is short of "
        "pressure. Fixture branches are never below the code minimum for their fixtures.",
        "This report is a preliminary design for review by a registered master plumber or sanitary engineer.",
    ] if building else None
    for t in method or [
        f"Hydraulics solved by {res['engine']}, the U.S. EPA's open-source network solver, demand-driven, with "
        "Hazen-Williams head loss: h<sub>f</sub> = 10.67 L Q<super>1.852</super> / (C<super>1.852</super> "
        "D<super>4.87</super>).",
        f"Runs: peak hour (average-day demand x {dm['peak_factor']:g}) for the lowest pressures, velocities and "
        f"head losses; night (x {dm['min_hour_factor']:g}) for the highest pressures"
        + (f"; maximum day (x {dm['max_day_factor']:g}) plus {dm['fire_flow_lps']:g} L/s fire flow at each fire node"
           if res["fire"] else "")
        + ("; and a 24-hour extended-period run with the demand pattern." if res.get("eps") else "."),
        "Pressures are in metres of water above the ground at each junction. Results depend most on ground "
        "elevations and the source head: where those are assumed, treat the pressures as indicative.",
        "This report is a preliminary analysis for review by a licensed sanitary or civil engineer.",
    ]:
        story.append(_p("• " + t, BODY))

    def _footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(GREY)
        canvas.drawString(16 * mm, 9 * mm, f"{r['name']} · {'building water supply' if building else 'water network analysis'}"
                                           f" · pwater {__version__}")
        canvas.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Page {doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)


def _building_sections(story, res, W):
    from .building import FIXTURES, GPM
    bd = res["building_design"]
    r = res["resolved"]
    b = r["building"]
    story.append(_p("1. Building and water supply system", H2))
    rows = [["Item", "Value"],
            ["Building type", f"{bd['category']}: {bd['storeys']} storey(s), roof at {bd['roof_level_m']:.2f} m"],
            ["Supply system", f"{bd['supply_label']} ({bd['chosen_by']})"],
            ["Occupancy (fixture units)", "public" if b.get("occupancy") == "public" else "private"]]
    if bd.get("main_pressure_m") is not None:
        mp = bd["main_pressure_m"]
        rows.append(["Main pressure at the tap", f"{mp:.1f} m ({mp / 0.70307:.0f} psi, {mp * 9.80665:.0f} kPa) at peak hour"])
        nb = bd.get("main_needed_by_floor") or {}
        if nb:
            rows.append(["Main pressure needed for direct feed", "; ".join(
                f"{k}: {v:.1f} m ({v / 0.70307:.0f} psi)" for k, v in nb.items()) + " (with the pipe sizes of this design)"])
    rows += [
            ["Fixture units", f"{bd['wsfu_total']:g} WSFU" + (" (flushometer valves)" if bd["flushometer"] else "")],
            ["Peak demand (Hunter)", f"{bd['peak_lps']:.2f} L/s ({bd['peak_lps'] / GPM:.0f} gpm)"],
            ["Daily demand", f"{bd['daily_m3']:.1f} m³/day ({bd['occupants']:g} persons x {b.get('lpcd') or 150:g} L/person/day)"]]
    story.append(_tbl([rows[0]] + [[_p(a, CELL), _p(c, CELL)] for a, c in rows[1:]], [45 * mm, W - 45 * mm]))

    story.append(_p("Fixtures and fixture units per floor", ParagraphStyle("h3", parent=BODY, fontName="Helvetica-Bold", spaceBefore=6)))
    kinds = [k for k in FIXTURES if any((f.get("fixtures") or {}).get(k) for f in b["storeys"])]
    k_ = 1 if b.get("occupancy") == "public" else 0
    head = ["Floor", "Level m"] + [FIXTURES[k]["label"].replace(", ", "\n").split("\n")[0][:12] for k in kinds] + ["WSFU", "Peak L/s"]
    rows = [head]
    from .building import hunter_lps
    for fl, f in zip(bd["floors"], b["storeys"]):
        rows.append([f["name"], f"{fl['level']:.2f}"] + [str(int((f.get("fixtures") or {}).get(k) or 0) or "") for k in kinds]
                    + [f"{fl['wsfu']:g}", f"{hunter_lps(fl['wsfu'], bd['flushometer']):.2f}"])
    nk = len(kinds)
    cw = [26 * mm, 14 * mm] + [max(11 * mm, (W - 66 * mm) / max(nk, 1))] * nk + [12 * mm, 14 * mm]
    scale = W / sum(cw)
    story.append(_tbl([[_p(f"<font color='white'><b>{c}</b></font>", CELL) for c in rows[0]]] + rows[1:], [c * scale for c in cw]))
    wrow = [["Fixture", "WSFU used", "Table value (private / public)", "Status"]]
    for k in kinds:
        v = FIXTURES[k]
        used = (b.get("fixture_wsfu") or {}).get(k, v["wsfu"][k_])
        wrow.append([v["label"], f"{used:g}", f"{v['wsfu'][0]:g} / {v['wsfu'][1]:g}",
                     "confirmed" if v["verified"] else "verify against RNPCP Table 6-5"])
    story.append(Spacer(1, 4))
    story.append(_tbl(wrow, [55 * mm, 22 * mm, 45 * mm, W - 122 * mm]))

    story.append(_p("Zones, pumps and tanks", ParagraphStyle("h3b", parent=BODY, fontName="Helvetica-Bold", spaceBefore=6)))
    rows = [["Zone", "Floors", "Fed by"]] + [[z["name"], _p(", ".join(z["floors"]), CELL),
                                              _p(z["fed_by"] + (f" (set to {z['prv_setting_m']:g} m)" if z.get("prv_setting_m") else ""), CELL)]
                                             for z in bd["zones"]]
    story.append(_tbl(rows, [16 * mm, W - 76 * mm, 60 * mm]))
    rows = [["Pump", "Duty", "Flow", "Head", "Power (approx.)"]]
    for pu in bd.get("pumps", []):
        rows.append([pu["id"], "booster", f"{pu['flow_lps']:.2f} L/s ({pu['gpm']:.0f} gpm)", f"{pu['head_m']:.1f} m",
                     f"{pu['power_kw']:.2f} kW at {float(b.get('pump_efficiency') or 0.65) * 100:.0f}% efficiency"])
    if bd.get("transfer_pump"):
        t = bd["transfer_pump"]
        rows.append(["TP1", f"transfer, cistern to roof tank in {t['fill_hours']:g} h",
                     f"{t['flow_lps']:.2f} L/s ({t['flow_lps'] / GPM:.0f} gpm)",
                     f"{t['head_m']:.1f} m (static {t['static_m']:.1f} + friction {t['friction_m']:.1f} + 3)",
                     f"{t['power_kw']:.2f} kW; {t['pipe_mm']:g} mm delivery pipe"])
    if len(rows) > 1:
        story.append(Spacer(1, 4))
        story.append(_tbl([rows[0]] + [[_p(str(c), CELL) for c in row] for row in rows[1:]],
                          [14 * mm, 40 * mm, 34 * mm, 45 * mm, W - 133 * mm]))
    rows = [["Tank", "Volume"]] + [[t["role"], f"{t['volume_m3']:.1f} m³" + (
        f", {t['diameter_m']:.2f} m diameter x {t['depth_m']:g} m deep, floor at {t['floor_m']:.2f} m" if t.get("floor_m") is not None else "")]
        for t in bd["tanks"]]
    if len(rows) > 1:
        story.append(Spacer(1, 4))
        story.append(_tbl(rows, [60 * mm, W - 60 * mm]))

    bc = res["building"]
    story.append(PageBreak())
    story.append(_p("2. Design considerations: Revised National Plumbing Code of the Philippines", H2))
    story.append(_p("The RNPCP water supply provisions (Chapter 6, Water Supply and Distribution) follow the Uniform "
                    "Plumbing Code. Rows marked <b>verify</b> use a UPC value or a design practice that was not "
                    "confirmed against the RNPCP text: check them against the code before relying on the result.", BODY))
    rows = [["Check", "Required", "Provided", "", "Basis"]]
    bad = []
    for k, x in enumerate(bc["rows"], start=1):
        rows.append([_p(x["item"], CELL), _p(x["required"], CELL), _p(x["provided"], CELL),
                     _p(("<font color='#15803d'><b>OK</b></font>" if x["ok"] else "<font color='#b91c1c'><b>FAILS</b></font>"), CELL),
                     _p(x["ref"] + (" <font color='#b45309'><b>verify</b></font>" if x["verify"] else ""), CELL)])
    story.append(_tbl(rows, [45 * mm, 34 * mm, 30 * mm, 12 * mm, W - 121 * mm]))
    story.append(_p("Also required (not computed here)", ParagraphStyle("h3c", parent=BODY, fontName="Helvetica-Bold", spaceBefore=6)))
    for n_ in bc["notes"]:
        story.append(_p("• " + n_, BODY))

    story.append(_p("3. Assumptions", H2))
    rows = [["Topic", "Assumption"]] + [[_p(a["topic"], CELL), _p(a["text"], CELL)] for a in res["assumptions"]]
    story.append(_tbl(rows, [25 * mm, W - 25 * mm]))
    for n_ in r.get("source", {}).get("notes", []):
        story.append(_p("• " + n_, BODY))
