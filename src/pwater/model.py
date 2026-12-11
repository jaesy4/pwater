"""The network project (*.pwater.json) and the step that fills missing values with assumptions.

A value left as null in the project file is "not given". ``resolve`` fills it from the project
defaults and records every value it filled in ``assumptions``, so the report can list them all.
Coordinates are in metres. Pipe diameters are in millimetres, demands in litres per second.
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path

DEFAULTS = {
    "elevation_m": 0.0,
    "main_diameter_mm": 100.0,
    "branch_diameter_mm": 50.0,
    "roughness_C": 130.0,
    "material": "PVC / HDPE",
    "source_head_m": 30.0,
    "tank_diameter_m": 6.0,
    "tank_staging_m": 10.0,     # height of an elevated tank's floor above the ground
    "tank_min_level_m": 0.5,
    "tank_max_level_m": 4.0,
    "tank_init_level_m": 3.0,
}

DEMAND = {
    "population": None,        # persons served; or use connections x persons_per_connection
    "connections": None,
    "persons_per_connection": 5.0,
    "lpcd": 150.0,             # litres per person per day
    "nrw_percent": 0.0,        # non-revenue water added on top of consumption
    "max_day_factor": 1.3,
    "peak_factor": 2.5,        # peak hour / average day
    "min_hour_factor": 0.3,    # night flow / average day (gives the highest pressures)
    "distribute": "pipe_length",  # or "equal"
    "fire_flow_lps": 0.0,
    "fire_nodes": [],
}

CRITERIA = {
    "min_pressure_m": 7.0,
    "max_pressure_m": 70.0,
    "max_velocity_mps": 3.0,
    "min_velocity_mps": 0.3,         # below this only a note (stagnation), not a failure
    "max_headloss_m_per_km": 10.0,
    "fire_min_pressure_m": 14.0,
}

ANALYSIS = {"mode": "peak", "duration_h": 24}

# A typical residential day, mean 1.0 (hour 0 = midnight). Scaled to the peak factor in ``pattern``.
BASE_PATTERN = [0.45, 0.40, 0.38, 0.38, 0.45, 0.75, 1.35, 1.70, 1.55, 1.25, 1.10, 1.05,
                1.15, 1.05, 0.95, 0.95, 1.05, 1.35, 1.55, 1.50, 1.30, 1.05, 0.80, 0.60]

STANDARD_DIAMETERS_MM = [25, 32, 40, 50, 63, 75, 100, 150, 200, 250, 300, 350, 400, 450, 500, 600, 700, 800]


def default_pattern(peak_factor: float, min_factor: float | None = None) -> list[float]:
    """The base day raised to a power k, normalised to mean 1.0, with k chosen so that the highest
    hour equals the peak factor. (The night factor has its own run; the pattern's lowest hour follows
    from the shape.)"""
    def shaped(k):
        v = [x ** k for x in BASE_PATTERN]
        m = sum(v) / len(v)
        return [x / m for x in v]
    lo, hi = 0.0, 10.0
    for _ in range(60):
        k = (lo + hi) / 2
        if max(shaped(k)) < peak_factor:
            lo = k
        else:
            hi = k
    return [round(x, 3) for x in shaped((lo + hi) / 2)]


def new_project(name: str) -> dict:
    return {
        "format": "pwater", "version": 1, "name": name, "location": "", "notes": "",
        "defaults": dict(DEFAULTS), "demand": copy.deepcopy(DEMAND), "criteria": dict(CRITERIA),
        "analysis": dict(ANALYSIS), "pattern": None,
        "nodes": [], "pipes": [], "pumps": [], "valves": [], "backdrop": None, "source": {},
    }


def normalise(p: dict) -> dict:
    """Fill in sections an older or hand-written file may lack."""
    p = copy.deepcopy(p)
    base = new_project(p.get("name") or "Network")
    for k, v in base.items():
        if k not in p or p[k] is None and v is not None:
            p[k] = copy.deepcopy(v)
        elif isinstance(v, dict) and isinstance(p[k], dict):
            for kk, vv in v.items():
                p[k].setdefault(kk, copy.deepcopy(vv))
    for n in p["nodes"]:
        n.setdefault("type", "junction")
        n.setdefault("x", 0.0)
        n.setdefault("y", 0.0)
    for q in p["pipes"]:
        q.setdefault("vertices", [])
    return p


def load(path: str | Path) -> dict:
    return normalise(json.loads(Path(path).read_text(encoding="utf-8")))


def save(p: dict, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(p, indent=1), encoding="utf-8")
    return path


def validate(p: dict) -> list[str]:
    """Errors that stop an analysis."""
    errs = []
    ids = [n["id"] for n in p["nodes"]]
    if len(set(ids)) != len(ids):
        errs.append("Two nodes have the same id")
    nodes = set(ids)
    lids = [q["id"] for q in p["pipes"] + p.get("pumps", []) + p.get("valves", [])]
    if len(set(lids)) != len(lids):
        errs.append("Two pipes or pumps have the same id")
    for q in p["pipes"] + p.get("pumps", []) + p.get("valves", []):
        if q["from"] not in nodes or q["to"] not in nodes:
            errs.append(f"{q['id']} connects to a node that does not exist")
        if q["from"] == q["to"]:
            errs.append(f"{q['id']} starts and ends at the same node")
    if not any(n["type"] in ("reservoir", "tank") for n in p["nodes"]):
        errs.append("No water source: make one node a reservoir or a tank")
    if not p["pipes"]:
        errs.append("The network has no pipes")
    return errs


def pipe_geom_length(p: dict, pipe: dict) -> float:
    pos = {n["id"]: (n["x"], n["y"]) for n in p["nodes"]}
    pts = [pos[pipe["from"]]] + [tuple(v) for v in pipe.get("vertices", [])] + [pos[pipe["to"]]]
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def components(p: dict) -> list[set]:
    adj = {n["id"]: set() for n in p["nodes"]}
    for q in p["pipes"] + p.get("pumps", []) + p.get("valves", []):
        if q["from"] in adj and q["to"] in adj:
            adj[q["from"]].add(q["to"])
            adj[q["to"]].add(q["from"])
    seen, out = set(), []
    for s in adj:
        if s in seen:
            continue
        comp, stack = set(), [s]
        while stack:
            u = stack.pop()
            if u in comp:
                continue
            comp.add(u)
            stack.extend(adj[u] - comp)
        seen |= comp
        out.append(comp)
    return out


def _idw(known: list[tuple], x: float, y: float) -> float:
    num = den = 0.0
    for kx, ky, kz in known:
        d2 = (kx - x) ** 2 + (ky - y) ** 2
        if d2 < 1e-9:
            return kz
        w = 1.0 / d2
        num += w * kz
        den += w
    return num / den


def _group(ids: list[str], limit: int = 12) -> str:
    if len(ids) <= limit:
        return ", ".join(ids)
    return ", ".join(ids[:limit]) + f" and {len(ids) - limit} more"


def resolve(p: dict) -> dict:
    """Return a copy with every value filled in and an ``assumptions`` list describing each fill.

    Each node and pipe gets ``assumed``: the list of its fields that were not given.
    """
    p = normalise(p)
    d, dm = p["defaults"], p["demand"]
    assumptions: list[dict] = []
    notes: list[str] = []

    def note(topic, text, items=None, value=None):
        assumptions.append({"topic": topic, "text": text, "items": items or [], "value": value})

    degree: dict[str, int] = {n["id"]: 0 for n in p["nodes"]}
    for q in p["pipes"] + p["pumps"] + p["valves"]:
        degree[q["from"]] = degree.get(q["from"], 0) + 1
        degree[q["to"]] = degree.get(q["to"], 0) + 1

    kind = {n["id"]: n["type"] for n in p["nodes"]}
    # nodes
    miss_elev, miss_head, miss_stage, miss_tank = [], [], [], []
    known = [(n["x"], n["y"], float(n["elevation"])) for n in p["nodes"]
             if n["type"] in ("junction", "tank") and n.get("elevation") is not None]
    for n in p["nodes"]:
        n["assumed"] = []
        if n["type"] in ("junction", "tank"):
            if n.get("elevation") is None:
                n["elevation"] = round(_idw(known, n["x"], n["y"]), 2) if known else float(d["elevation_m"])
                n["assumed"].append("elevation")
                miss_elev.append(n["id"])
        if n["type"] == "tank" and n.get("staging_m") is None:
            n["staging_m"] = float(d["tank_staging_m"])
            n["assumed"].append("staging_m")
            miss_stage.append(n["id"])
        if n["type"] == "reservoir" and n.get("head") is None:
            n["head"] = float(d["source_head_m"])
            n["assumed"].append("head")
            miss_head.append(n["id"])
        if n["type"] == "tank":
            filled = []
            for key, dk in (("diameter", "tank_diameter_m"), ("min_level", "tank_min_level_m"),
                            ("max_level", "tank_max_level_m"), ("init_level", "tank_init_level_m")):
                if n.get(key) is None:
                    n[key] = float(d[dk])
                    n["assumed"].append(key)
                    filled.append(key)
            if filled:
                miss_tank.append(n["id"])
    if miss_elev and known:
        note("Elevation", f"Ground elevation not given at {len(miss_elev)} node(s); interpolated from the "
             f"{len(known)} elevation(s) that are given (inverse-distance weighting)", miss_elev, None)
    elif miss_elev:
        note("Elevation", f"Ground elevation not given; taken as {d['elevation_m']:g} m "
             f"(flat site) at {len(miss_elev)} node(s)", miss_elev, d["elevation_m"])
    if miss_tank:
        note("Tank", f"Tank size and levels not given; taken as {d['tank_diameter_m']:g} m diameter, water level "
             f"{d['tank_init_level_m']:g} m at the start (min {d['tank_min_level_m']:g} m, max "
             f"{d['tank_max_level_m']:g} m)", miss_tank, None)
    if miss_stage:
        note("Tank", f"Tank floor height above ground not given; taken as {d['tank_staging_m']:g} m "
             "(use 0 for a ground-level tank)", miss_stage, d["tank_staging_m"])
    if miss_head:
        note("Source", f"Source total head not given; taken as {d['source_head_m']:g} m "
             "(hydraulic grade line at the source)", miss_head, d["source_head_m"])

    # pipes
    miss_len, miss_dmain, miss_dbranch, miss_c = [], [], [], []
    for q in p["pipes"]:
        q["assumed"] = []
        if q.get("length") is None:
            q["length"] = round(max(pipe_geom_length(p, q), 0.1), 2)
            q["measured"] = True
        if q.get("diameter_mm") is None:
            role = q.get("role")
            if role is None:
                ends = [kind.get(q["from"]), kind.get(q["to"])]
                dead = any(kind.get(e) == "junction" and degree.get(e, 0) == 1 for e in (q["from"], q["to"]))
                role = "branch" if dead and "reservoir" not in ends and "tank" not in ends else "main"
            q["role"] = role
            if role == "branch":
                q["diameter_mm"] = float(d["branch_diameter_mm"])
                miss_dbranch.append(q["id"])
            else:
                q["diameter_mm"] = float(d["main_diameter_mm"])
                miss_dmain.append(q["id"])
            q["assumed"].append("diameter_mm")
        if q.get("roughness") is None:
            q["roughness"] = float(d["roughness_C"])
            q["assumed"].append("roughness")
            miss_c.append(q["id"])
    measured = [q["id"] for q in p["pipes"] if q.get("measured")]
    if measured:
        notes.append(f"{len(measured)} pipe length(s) measured from the plan geometry.")
    if miss_dmain:
        note("Diameter", f"Main pipe diameter not given; taken as {d['main_diameter_mm']:g} mm",
             miss_dmain, d["main_diameter_mm"])
    if miss_dbranch:
        note("Diameter", f"Dead-end branch diameter not given; taken as {d['branch_diameter_mm']:g} mm "
             "(a pipe that ends at a dead end is treated as a branch)", miss_dbranch, d["branch_diameter_mm"])
    if miss_c:
        note("Roughness", f"Hazen-Williams C not given; taken as {d['roughness_C']:g} ({d['material']})",
             miss_c, d["roughness_C"])

    # demand
    junctions = [n for n in p["nodes"] if n["type"] == "junction"]
    given = [n for n in junctions if n.get("demand_lps") is not None]
    open_ = [n for n in junctions if n.get("demand_lps") is None]
    pop = dm.get("population")
    pop_src = "population"
    if pop is None and dm.get("connections"):
        pop = float(dm["connections"]) * float(dm["persons_per_connection"])
        pop_src = (f"{dm['connections']:g} connections x {dm['persons_per_connection']:g} persons "
                   "per connection")
    if pop is None and not given:
        pop = 5.0 * max(len(junctions), 1) * 4  # 4 households of 5 per junction
        pop_src = "assumed 20 persons per junction (no population, connections or demands given)"
        note("Demand", f"No population, connections or junction demands given; population taken as "
             f"{pop:g} (20 persons per junction)", [], pop)
    avg_total = 0.0
    if pop is not None and open_:
        avg_total = float(pop) * float(dm["lpcd"]) / 86400.0 * (1 + float(dm["nrw_percent"]) / 100.0)
        w = {}
        if dm.get("distribute") == "equal":
            w = {n["id"]: 1.0 for n in open_}
        else:
            half = {n["id"]: 0.0 for n in open_}
            for q in p["pipes"]:
                for end in (q["from"], q["to"]):
                    if end in half:
                        half[end] += q["length"] / 2.0
            w = half if sum(half.values()) > 0 else {n["id"]: 1.0 for n in open_}
        tot_w = sum(w.values()) or 1.0
        for n in open_:
            n["demand_lps"] = round(avg_total * w[n["id"]] / tot_w, 5)
            n["assumed"].append("demand_lps")
        how = "by the length of pipe each junction serves" if dm.get("distribute") != "equal" else "equally"
        note("Demand", f"Average-day demand {avg_total:.3f} L/s from {pop:g} persons ({pop_src}) x "
             f"{dm['lpcd']:g} L/person/day" + (f" + {dm['nrw_percent']:g}% non-revenue water"
                                                if dm['nrw_percent'] else "") +
             f", spread {how} over {len(open_)} junction(s)", [n["id"] for n in open_], avg_total)
    else:
        for n in open_:
            n["demand_lps"] = 0.0
            n["assumed"].append("demand_lps")
        if open_:
            note("Demand", "Demand not given at these junctions; taken as zero", [n["id"] for n in open_], 0)
    notes.append(f"Peak hour factor {dm['peak_factor']:g}, night factor {dm['min_hour_factor']:g}, "
                 f"maximum day factor {dm['max_day_factor']:g} (editable under Demand).")

    if p.get("pattern") is None:
        p["pattern"] = default_pattern(float(dm["peak_factor"]), float(dm["min_hour_factor"]))
        if p["analysis"].get("mode") == "eps":
            note("Pattern", "24-hour demand pattern not given; a typical residential day scaled to the "
                 "peak and night factors is used", [], None)

    for pu in p["pumps"]:
        pu["assumed"] = []
    for a in assumptions:
        a["summary"] = _group(a["items"]) if a["items"] else ""
    p["assumptions"] = assumptions
    p["notes_auto"] = notes
    p["totals"] = {"average_lps": round(sum(n["demand_lps"] for n in junctions), 4),
                   "population": pop, "junctions": len(junctions), "pipes": len(p["pipes"]),
                   "length_m": round(sum(q["length"] for q in p["pipes"]), 1),
                   "assumed_values": sum(len(x.get("assumed", [])) for x in p["nodes"] + p["pipes"])}
    return p


def next_id(existing: set, prefix: str) -> str:
    i = 1
    while f"{prefix}{i}" in existing:
        i += 1
    return f"{prefix}{i}"
