"""Turn a CAD plan (DXF) into a network.

* Pipe lines: LINE, LWPOLYLINE and POLYLINE on the chosen layers (default: layers whose name looks
  like a water line; all layers when none do). Lines inside blocks are read too.
* Nodes: line ends that meet within the snap tolerance, and T-joints where a line ends on another.
  Lines that only cross are not joined (a crossing is not a connection). Bends inside a polyline
  stay as pipe vertices, not nodes.
* Annotations (TEXT, MTEXT, any layer): a diameter near a pipe ("100mm", "Ø100", "%%c100", "4\\"",
  "DN100") sets its diameter; "EL 12.5" / "ELEV. 12.5" / "RL 12.5" near a node sets its elevation;
  RESERVOIR, TANK, SOURCE, DEEPWELL, WELL or PUMP near a node makes it the source.
* Elevations also come from the Z of 3D lines when they are not all zero.
Drawing units come from $INSUNITS; when it is not set, a drawing larger than 5 km across is read as mm.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from pathlib import Path

from . import model as M

UNIT_M = {1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0, 7: 1000.0, 14: 0.1}
UNIT_NAME = {1: "inches", 2: "feet", 4: "millimetres", 5: "centimetres", 6: "metres", 7: "kilometres",
             14: "decimetres"}
WATER_LAYER = re.compile(r"water|wtr|pipe|w[-_ ]?line|wl\b|main|supply|potable|distrib|hdpe|pvc|gi[-_ ]?pipe|"
                         r"service", re.I)
DIA_RES = [
    (re.compile(r"(?:%%c|ø|Ø|⌀|dia\.?\s*|dn\s*)(\d+(?:\.\d+)?)\s*(mm)?", re.I), "mm"),
    (re.compile(r"(\d+(?:\.\d+)?)\s*mm\b", re.I), "mm"),
    (re.compile(r"(\d+(?:\s+\d/\d)?|\d/\d|\d+\.\d+)\s*(?:\"|''|in\b|inch)", re.I), "in"),
]
ELEV_RE = re.compile(r"\b(?:EL|ELEV|ELEVATION|RL|GL|NGL)\.?\s*[:=+]?\s*(-?\d+(?:\.\d+)?)", re.I)
SOURCE_RE = re.compile(r"\b(reservoir|tank|cistern|source|deep\s*well|well|pump|elevated)\b", re.I)
TANK_RE = re.compile(r"\b(tank|cistern|elevated)\b", re.I)


def _inch(s: str) -> float:
    s = s.strip()
    tot = 0.0
    for part in s.split():
        if "/" in part:
            a, b = part.split("/")
            tot += float(a) / float(b)
        else:
            tot += float(part)
    return tot


def parse_diameter(text: str) -> float | None:
    for rx, unit in DIA_RES:
        m = rx.search(text)
        if m:
            try:
                v = float(m.group(1)) if unit == "mm" else _inch(m.group(1)) * 25.4
            except (ValueError, ZeroDivisionError):
                continue
            if unit == "in":
                v = _nominal_from_inch(v)
            if 10 <= v <= 2000:
                return round(v, 1)
    return None


def _nominal_from_inch(mm: float) -> float:
    """Nominal inch sizes to the usual metric equivalents (2" -> 50 mm, 4" -> 100 mm)."""
    table = {0.5: 15, 0.75: 20, 1: 25, 1.25: 32, 1.5: 40, 2: 50, 2.5: 65, 3: 75, 4: 100, 6: 150, 8: 200,
             10: 250, 12: 300, 14: 350, 16: 400, 18: 450, 20: 500, 24: 600}
    inch = mm / 25.4
    for k, v in table.items():
        if abs(k - inch) < 0.01:
            return float(v)
    return mm


def _clean_text(t: str) -> str:
    t = re.sub(r"\\[A-Za-z][^;\\]*;", "", t)   # MTEXT formatting codes
    t = t.replace("\\P", " ").replace("{", "").replace("}", "")
    return t.strip()


def _iter_entities(msp, depth=0):
    for e in msp:
        kind = e.dxftype()
        if kind == "INSERT" and depth < 3:
            try:
                yield from _iter_entities(list(e.virtual_entities()), depth + 1)
            except Exception:
                continue
        else:
            yield e


def _layer_of(e) -> str:
    return e.dxf.get("layer", "0") if e.dxf.hasattr("layer") else "0"


def scan(path: str | Path) -> dict:
    """Layers with how many pipe-like lines and texts they hold, and the drawing units."""
    doc = _read(path)
    msp = doc.modelspace()
    layers = defaultdict(lambda: {"lines": 0, "texts": 0})
    for e in _iter_entities(msp):
        k = e.dxftype()
        if k in ("LINE", "LWPOLYLINE", "POLYLINE"):
            layers[_layer_of(e)]["lines"] += 1
        elif k in ("TEXT", "MTEXT"):
            layers[_layer_of(e)]["texts"] += 1
    ins = int(doc.header.get("$INSUNITS", 0) or 0)
    out = [{"name": k, **v, "water": bool(WATER_LAYER.search(k))} for k, v in sorted(layers.items())]
    return {"layers": out, "insunits": ins, "units": UNIT_NAME.get(ins, "not set"),
            "suggested": [x["name"] for x in out if x["water"] and x["lines"]] or
                         [x["name"] for x in out if x["lines"]]}


def _read(path):
    import ezdxf
    from ezdxf import recover
    try:
        return ezdxf.readfile(str(path))
    except Exception:
        doc, _auditor = recover.readfile(str(path))
        return doc


def _poly_points(e) -> tuple[list[tuple], bool]:
    k = e.dxftype()
    if k == "LINE":
        s, t = e.dxf.start, e.dxf.end
        return [(s.x, s.y, s.z), (t.x, t.y, t.z)], False
    if k == "LWPOLYLINE":
        z = e.dxf.get("elevation", 0.0) or 0.0
        pts = [(x, y, z) for x, y, *_ in e.get_points("xy")]
        return pts, bool(e.closed)
    if k == "POLYLINE":
        pts = [(v.dxf.location.x, v.dxf.location.y, v.dxf.location.z) for v in e.vertices]
        return pts, bool(e.is_closed)
    return [], False


def import_dxf(dxf_path: str | Path, name: str | None = None, layers: list[str] | None = None,
               units: str | float | None = None, snap_m: float = 0.25, keep: str = "largest") -> dict:
    """Read a DXF plan and return a new project dict (not yet saved).

    units: "mm", "cm", "m", "ft", "in" or a number of metres per drawing unit; default from the file.
    keep: "largest" keeps the biggest connected part (and any part with a source); "all" keeps everything.
    """
    path = dxf_path
    doc = _read(dxf_path)
    msp = doc.modelspace()
    info = scan(dxf_path)
    use_layers = set(layers or info["suggested"])
    src_notes: list[str] = []

    raw_lines, texts = [], []
    for e in _iter_entities(msp):
        k = e.dxftype()
        if k in ("LINE", "LWPOLYLINE", "POLYLINE") and _layer_of(e) in use_layers:
            pts, closed = _poly_points(e)
            if closed and len(pts) > 2:
                pts = pts + [pts[0]]
            if len(pts) >= 2:
                raw_lines.append((pts, _layer_of(e)))
        elif k == "TEXT":
            texts.append((e.dxf.insert.x, e.dxf.insert.y, _clean_text(e.dxf.text)))
        elif k == "MTEXT":
            texts.append((e.dxf.insert.x, e.dxf.insert.y, _clean_text(e.text)))
    if not raw_lines:
        raise ValueError("No lines found on the chosen layers. Pick the layer(s) that hold the water lines.")

    # drawing units -> metres
    xs = [p[0] for pts, _ in raw_lines for p in pts]
    ys = [p[1] for pts, _ in raw_lines for p in pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys))
    if isinstance(units, (int, float)):
        f = float(units)
        src_notes.append(f"Drawing scale set to {f:g} m per drawing unit.")
    elif units:
        f = {"mm": 0.001, "cm": 0.01, "m": 1.0, "ft": 0.3048, "in": 0.0254, "km": 1000.0}[units]
        src_notes.append(f"Drawing units set to {units}.")
    elif info["insunits"] in UNIT_M:
        f = UNIT_M[info["insunits"]]
        src_notes.append(f"Drawing units read from the file: {UNIT_NAME[info['insunits']]}.")
    else:
        f = 0.001 if span > 5000 else 1.0
        src_notes.append("Drawing units not set in the file; read as " +
                         ("millimetres (drawing is over 5,000 units across)." if f == 0.001 else "metres.") +
                         " Check the pipe lengths, and re-import with the right units if they are off.")
    x0, y0 = min(xs), min(ys)

    def tm(p):
        return ((p[0] - x0) * f, (p[1] - y0) * f, p[2] * f)

    segs = []  # [(a, b, layer, line_index)]
    for li, (pts, layer) in enumerate(raw_lines):
        q = [tm(p) for p in pts]
        for a, b in zip(q, q[1:]):
            if math.dist(a[:2], b[:2]) > 1e-6:
                segs.append([a, b, layer, li])
    texts = [((x - x0) * f, (y - y0) * f, t) for x, y, t in texts]

    # snap points
    tol = snap_m
    pts: list[tuple] = []
    grid: dict = defaultdict(list)

    def key(x, y):
        return (int(math.floor(x / tol)), int(math.floor(y / tol)))

    def snap(p):
        kx, ky = key(p[0], p[1])
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in grid[(kx + dx, ky + dy)]:
                    if math.dist(pts[i][:2], p[:2]) <= tol:
                        return i
        pts.append(p)
        grid[(kx, ky)].append(len(pts) - 1)
        return len(pts) - 1

    edges = []  # (i, j, layer, line)
    for a, b, layer, li in segs:
        i, j = snap(a), snap(b)
        if i != j:
            edges.append([i, j, layer, li])

    # line ends: points that are an end of an original line (not polyline bends)
    line_end = set()
    for li, (pl, _l) in enumerate(raw_lines):
        line_end.add(snap(tm(pl[0])))
        line_end.add(snap(tm(pl[-1])))

    # T-joints: a line end lying on the middle of another segment splits it
    changed = True
    while changed:
        changed = False
        seg_grid = defaultdict(list)
        cell = max(tol * 40, 5.0)
        for ei, (i, j, *_r) in enumerate(edges):
            ax, ay = pts[i][:2]
            bx, by = pts[j][:2]
            for gx in range(int(math.floor(min(ax, bx) / cell)), int(math.floor(max(ax, bx) / cell)) + 1):
                for gy in range(int(math.floor(min(ay, by) / cell)), int(math.floor(max(ay, by) / cell)) + 1):
                    seg_grid[(gx, gy)].append(ei)
        for k in list(line_end):
            px, py = pts[k][:2]
            for ei in seg_grid.get((int(math.floor(px / cell)), int(math.floor(py / cell))), []):
                i, j, layer, li = edges[ei]
                if k in (i, j):
                    continue
                (ax, ay), (bx, by) = pts[i][:2], pts[j][:2]
                L2 = (bx - ax) ** 2 + (by - ay) ** 2
                t = ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2
                if 0 < t < 1:
                    d = math.hypot(ax + t * (bx - ax) - px, ay + t * (by - ay) - py)
                    if d <= tol:
                        edges[ei] = [i, k, layer, li]
                        edges.append([k, j, layer, li])
                        changed = True
                        break
            if changed:
                break

    # dedupe overlapping edges
    seen, uniq = set(), []
    for i, j, layer, li in edges:
        kk = (min(i, j), max(i, j))
        if kk not in seen:
            seen.add(kk)
            uniq.append((i, j, layer, li))
    edges = uniq

    adj = defaultdict(list)
    for ei, (i, j, layer, li) in enumerate(edges):
        adj[i].append(ei)
        adj[j].append(ei)

    # nodes: degree != 2, or a line end where two different lines meet at an angle (keep as node)
    def is_node(i):
        if len(adj[i]) != 2:
            return True
        e1, e2 = (edges[k] for k in adj[i])
        return e1[3] != e2[3] and i in line_end

    node_idx = {i for i in adj if is_node(i)}
    # chains
    used = set()
    chains = []  # (start, end, [interior points], layer)
    for s in node_idx:
        for ei in adj[s]:
            if ei in used:
                continue
            path, cur, e = [], s, ei
            while True:
                used.add(e)
                i, j, layer, _li = edges[e]
                nxt = j if i == cur else i
                if nxt in node_idx:
                    chains.append((s, nxt, path, layer))
                    break
                path.append(nxt)
                cur = nxt
                e = adj[cur][0] if adj[cur][1] == e else adj[cur][1]
                if e in used:
                    break
    # loops with no node at all (closed ring of degree-2 points): make one point a node
    for ei in range(len(edges)):
        if ei not in used:
            s = edges[ei][0]
            node_idx.add(s)
            cur, e, path = s, ei, []
            while True:
                used.add(e)
                i, j, layer, _li = edges[e]
                nxt = j if i == cur else i
                if nxt == s:
                    chains.append((s, s, path, layer))
                    break
                path.append(nxt)
                cur = nxt
                e = adj[cur][0] if adj[cur][1] == e else adj[cur][1]
    # split self-loops into two pipes
    final = []
    for s, e, path, layer in chains:
        if s == e:
            if len(path) < 2:
                continue
            mid = path[len(path) // 2]
            node_idx.add(mid)
            k = len(path) // 2
            final.append((s, mid, path[:k], layer))
            final.append((mid, s, path[k + 1:], layer))
        else:
            final.append((s, e, path, layer))

    # ids
    order = sorted(node_idx, key=lambda i: (round(-pts[i][1], 1), round(pts[i][0], 1)))
    nid = {i: f"J{k + 1}" for k, i in enumerate(order)}
    has_z = any(abs(pts[i][2]) > 1e-9 for i in node_idx)
    nodes = []
    for i in order:
        n = {"id": nid[i], "type": "junction", "x": round(float(pts[i][0]), 3), "y": round(float(pts[i][1]), 3),
             "elevation": round(float(pts[i][2]), 3) if has_z else None, "demand_lps": None}
        nodes.append(n)
    pipes = []
    for k, (s, e, path, layer) in enumerate(final):
        if s == e:
            continue
        pipes.append({"id": f"P{k + 1}", "from": nid[s], "to": nid[e],
                      "vertices": [[round(float(pts[v][0]), 3), round(float(pts[v][1]), 3)] for v in path],
                      "length": None, "diameter_mm": None, "roughness": None, "layer": layer})
    # merge parallel duplicates
    seen, pp = set(), []
    for q in pipes:
        kk = (min(q["from"], q["to"]), max(q["from"], q["to"]), len(q["vertices"]))
        if kk in seen:
            continue
        seen.add(kk)
        pp.append(q)
    pipes = pp
    for k, q in enumerate(pipes):
        q["id"] = f"P{k + 1}"
    proj = M.new_project(name or Path(dxf_path).stem)
    proj["nodes"], proj["pipes"] = nodes, pipes

    # annotations
    nodes_by = {n["id"]: n for n in nodes}
    near = max(3.0, 0.01 * span * f)
    n_dia = n_el = 0
    src_node = None
    for x, y, t in texts:
        if not t:
            continue
        d = parse_diameter(t)
        if d is not None:
            best = _nearest_pipe(proj, x, y, end_penalty=near)
            if best and best[1] <= near:
                q = best[0]
                if q.get("_dia_d") is None or best[1] < q["_dia_d"]:
                    if q.get("_dia_d") is None:
                        n_dia += 1
                    q["diameter_mm"] = d
                    q["diameter_from"] = t
                    q["_dia_d"] = best[1]
        m = ELEV_RE.search(t)
        if m:
            n = _nearest_node(nodes, x, y)
            if n and math.dist((n["x"], n["y"]), (x, y)) <= near:
                n["elevation"] = float(m.group(1))
                n_el += 1
        if SOURCE_RE.search(t) and src_node is None:
            n = _nearest_node(nodes, x, y)
            if n and math.dist((n["x"], n["y"]), (x, y)) <= near * 3:
                src_node = (n, bool(TANK_RE.search(t)), t)
    for q in pipes:
        q.pop("_dia_d", None)
    n_dia = sum(1 for q in pipes if q.get("diameter_from"))
    if n_dia:
        src_notes.append(f"{n_dia} pipe diameter(s) read from the drawing's text.")
    if n_el:
        src_notes.append(f"{n_el} elevation(s) read from the drawing's text.")
    if has_z:
        src_notes.append("Node elevations taken from the Z of the 3D lines.")

    # keep the largest connected part
    comps = M.components(proj)
    dropped = 0
    if keep == "largest" and len(comps) > 1:
        comps.sort(key=len, reverse=True)
        keep_ids = set(comps[0])
        if src_node:
            for c in comps:
                if src_node[0]["id"] in c:
                    keep_ids |= c
        dropped = sum(len(c) for c in comps) - len(keep_ids)
        proj["nodes"] = [n for n in proj["nodes"] if n["id"] in keep_ids]
        proj["pipes"] = [q for q in proj["pipes"] if q["from"] in keep_ids]
        src_notes.append(f"{len(comps) - 1} separate small part(s) of the drawing ({dropped} node(s)) were left "
                         "out because they do not connect to the main network.")

    # source
    if src_node:
        n, tank, t = src_node
        _make_source(n, tank)
        src_notes.append(f"Source placed at {n['id']} from the label \"{t}\".")
    else:
        n = _guess_source(proj)
        if n:
            _make_source(n, False)
            src_notes.append(f"No source label found; source assumed at dead end {n['id']}. Move it in the app "
                             "(select the right node and set its type to Reservoir or Tank).")
            n["source_guessed"] = True
    nd = sum(1 for q in proj["pipes"] if q.get("diameter_from"))
    src_notes = [f"{nd} pipe diameter(s) read from the drawing's text." if "diameter(s) read" in x else x
                 for x in src_notes]
    proj["source"] = {"kind": "dxf", "file": Path(dxf_path).name, "layers": sorted(use_layers),
                      "metres_per_unit": f, "origin": [float(x0), float(y0)], "notes": src_notes}
    return proj


def _make_source(n: dict, tank: bool) -> None:
    if tank:
        n["type"] = "tank"
        n["staging_m"] = None
        n.pop("demand_lps", None)
    else:
        n["type"] = "reservoir"
        n["head"] = None
        n.pop("demand_lps", None)


def _guess_source(p: dict) -> dict | None:
    """With no label: the dead end of the largest given diameter, else the dead end farthest from the
    centre of the network (water usually enters at an edge)."""
    deg = defaultdict(int)
    for q in p["pipes"]:
        deg[q["from"]] += 1
        deg[q["to"]] += 1
    ends = [n for n in p["nodes"] if deg[n["id"]] == 1]
    if not ends:
        ends = p["nodes"]
    if not ends:
        return None
    big = {}
    for q in p["pipes"]:
        if q.get("diameter_mm"):
            for e in (q["from"], q["to"]):
                big[e] = max(big.get(e, 0), q["diameter_mm"])
    cands = [n for n in ends if big.get(n["id"])]
    if cands:
        return max(cands, key=lambda n: big[n["id"]])
    cx = sum(n["x"] for n in p["nodes"]) / len(p["nodes"])
    cy = sum(n["y"] for n in p["nodes"]) / len(p["nodes"])
    return max(ends, key=lambda n: (n["x"] - cx) ** 2 + (n["y"] - cy) ** 2)


def _nearest_node(nodes, x, y):
    return min(nodes, key=lambda n: (n["x"] - x) ** 2 + (n["y"] - y) ** 2) if nodes else None


def _seg_dist(px, py, a, b):
    (ax, ay), (bx, by) = a, b
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    if L2 == 0:
        return math.hypot(px - ax, py - ay), 0.0
    t = max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(ax + t * (bx - ax) - px, ay + t * (by - ay) - py), t


def _nearest_pipe(p, x, y, end_penalty: float = 0.0):
    """Nearest pipe to a label. A label nearest to a pipe's end node (not along the pipe) counts as
    farther away, so a label beside a junction goes to the pipe it runs along."""
    pos = {n["id"]: (n["x"], n["y"]) for n in p["nodes"]}
    best = None
    for q in p["pipes"]:
        line = [pos[q["from"]]] + [tuple(v) for v in q["vertices"]] + [pos[q["to"]]]
        segs = list(zip(line, line[1:]))
        d = math.inf
        for k, (a, b) in enumerate(segs):
            dd, t = _seg_dist(x, y, a, b)
            if (k == 0 and t <= 0.02) or (k == len(segs) - 1 and t >= 0.98):
                dd += end_penalty
            d = min(d, dd)
        if best is None or d < best[1]:
            best = (q, d)
    return best
