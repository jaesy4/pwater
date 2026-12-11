"""Building plumbing: cold water supply for 2-, 3-, 4-storey and high-rise buildings.

Design basis: Revised National Plumbing Code of the Philippines (RNPCP), Chapter 6 Water Supply and
Distribution, which follows the Uniform Plumbing Code (UPC). Values are editable in the project's
``building.code`` section; those marked ``verify`` were not confirmed against the code text and must
be checked against your copy of the RNPCP before the results are relied on.

Steps:
  1. Fixtures per floor -> water supply fixture units (WSFU), RNPCP Table 6-5 (UPC-based).
  2. Peak flow of each pipe from the WSFU it serves by Hunter's curve (UPC Appendix A, the same
     curve as IPC Table E103.3(3)); flush-valve curve where flushometers are used.
  3. Supply system chosen by building type (or set): direct from the main, cistern + booster pump,
     cistern + transfer pump + roof tank (gravity), or high-rise zoning with pressure-reducing valves
     and a booster for the top floors.
  4. An EPANET network of the risers and floor branches is generated, pipes sized for velocity then
     pressure, pumps sized for the highest fixture, and every fixture group checked for the minimum
     flowing pressure and the maximum static pressure.
"""
from __future__ import annotations

import copy
import math
import re

from . import model as M

PSI = 0.70307  # metres of water per psi
GPM = 0.0630902  # L/s per US gpm

# RNPCP Table 6-5 (UPC-based) water supply fixture units: (private, public, verified)
# "verified" = value confirmed from a published summary of the RNPCP table; others are UPC values to check.
FIXTURES = {
    "water_closet_tank":       {"label": "Water closet, flush tank",     "wsfu": (3, 5),  "verified": True, "min_branch_mm": 15, "flushometer": False},
    "water_closet_flushometer": {"label": "Water closet, flushometer valve", "wsfu": (6, 10), "verified": False, "min_branch_mm": 25, "flushometer": True},
    "urinal_flushometer":      {"label": "Urinal, flushometer valve",    "wsfu": (5, 5),  "verified": True, "min_branch_mm": 20, "flushometer": True},
    "urinal_tank":             {"label": "Urinal, flush tank",           "wsfu": (3, 3),  "verified": False, "min_branch_mm": 15, "flushometer": False},
    "lavatory":                {"label": "Lavatory",                     "wsfu": (1, 2),  "verified": True, "min_branch_mm": 15, "flushometer": False},
    "shower":                  {"label": "Shower head",                  "wsfu": (2, 4),  "verified": True, "min_branch_mm": 15, "flushometer": False},
    "bathtub":                 {"label": "Bathtub",                      "wsfu": (2, 4),  "verified": True, "min_branch_mm": 15, "flushometer": False},
    "kitchen_sink":            {"label": "Kitchen sink",                 "wsfu": (2, 4),  "verified": False, "min_branch_mm": 15, "flushometer": False},
    "laundry_tub":             {"label": "Laundry tub",                  "wsfu": (2, 4),  "verified": False, "min_branch_mm": 15, "flushometer": False},
    "clothes_washer":          {"label": "Clothes washer",               "wsfu": (2, 4),  "verified": False, "min_branch_mm": 15, "flushometer": False},
    "dishwasher":              {"label": "Dishwasher",                   "wsfu": (1, 2),  "verified": False, "min_branch_mm": 15, "flushometer": False},
    "service_sink":            {"label": "Service / mop sink",           "wsfu": (3, 3),  "verified": False, "min_branch_mm": 15, "flushometer": False},
    "drinking_fountain":       {"label": "Drinking fountain",            "wsfu": (1, 2),  "verified": False, "min_branch_mm": 15, "flushometer": False},
    "hose_bibb":               {"label": "Hose bibb / faucet",           "wsfu": (3, 5),  "verified": True, "min_branch_mm": 15, "flushometer": False},
    "bidet":                   {"label": "Bidet / health faucet",        "wsfu": (1, 2),  "verified": False, "min_branch_mm": 15, "flushometer": False},
}

# Hunter's curve: (WSFU, gpm flush tank, gpm flush valve). UPC Appendix A / IPC Table E103.3(3).
HUNTER = [
    (1, 3.0, None), (2, 5.0, None), (3, 6.5, None), (4, 8.0, None), (5, 9.4, 15.0), (6, 10.7, 17.4),
    (7, 11.8, 19.8), (8, 12.8, 22.2), (9, 13.7, 24.6), (10, 14.6, 27.0), (11, 15.4, 27.8), (12, 16.0, 28.6),
    (13, 16.5, 29.4), (14, 17.0, 30.2), (15, 17.5, 31.0), (16, 18.0, 31.8), (17, 18.4, 32.6), (18, 18.8, 33.4),
    (19, 19.2, 34.2), (20, 19.6, 35.0), (25, 21.5, 38.0), (30, 23.3, 42.0), (35, 24.9, 44.0), (40, 26.3, 46.0),
    (45, 27.7, 48.0), (50, 29.1, 50.0), (60, 32.0, 54.0), (70, 35.0, 58.0), (80, 38.0, 61.2), (90, 41.0, 64.3),
    (100, 43.5, 67.5), (120, 48.0, 73.0), (140, 52.5, 77.0), (160, 57.0, 81.0), (180, 61.0, 85.5),
    (200, 65.0, 90.0), (225, 70.0, 95.5), (250, 75.0, 101.0), (275, 80.0, 104.5), (300, 85.0, 108.0),
    (400, 105.0, 127.0), (500, 124.0, 143.0), (750, 170.0, 177.0), (1000, 208.0, 208.0), (1250, 239.0, 239.0),
    (1500, 269.0, 269.0), (1750, 297.0, 297.0), (2000, 325.0, 325.0), (2500, 380.0, 380.0),
    (3000, 433.0, 433.0), (4000, 525.0, 525.0), (5000, 593.0, 593.0),
]

CODE = {
    "min_pressure_kpa": 103.0,         # 15 psi flowing at fixtures (RNPCP Ch. 6, UPC-based)
    "min_pressure_flushometer_kpa": 172.0,  # 25 psi: usual flushometer valve minimum (manufacturer); verify
    "max_static_kpa": 552.0,           # 80 psi: above this a pressure-reducing valve is required
    "max_velocity_mps": 2.4,           # 8 ft/s design limit used with the UPC Appendix A method (editable)
    "min_building_supply_mm": 20.0,    # 3/4 in building supply
    "storage_days": 1.0,               # storage where the public supply is intermittent
}

BUILDING_SIZES_MM = [15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200]

SUPPLY_LABEL = {
    "direct": "Direct from the water main (tap on the main line)",
    "direct_boost": "Direct from the water main; ground cistern + booster pump for the floors the main cannot reach",
    "booster": "Ground cistern + booster pump (upfeed)",
    "roof_tank": "Ground cistern + transfer pump + roof tank (gravity downfeed)",
    "zoned": "High-rise: roof tank, gravity zones with pressure-reducing valves, booster for the top floors",
}


def kpa_to_m(k: float) -> float:
    return k / 9.80665


def hunter_lps(wsfu: float, flushometer: bool = False) -> float:
    """Peak demand (L/s) for a load in WSFU by Hunter's curve, interpolated. Loads below the first
    flush-valve point (5 WSFU) use the flush-tank curve."""
    if wsfu <= 0:
        return 0.0
    col = 2 if flushometer and wsfu >= 5 else 1
    pts = [(r[0], r[col]) for r in HUNTER if r[col] is not None]
    if wsfu <= pts[0][0]:
        return pts[0][1] * GPM * wsfu / pts[0][0]
    for (w0, g0), (w1, g1) in zip(pts, pts[1:]):
        if wsfu <= w1:
            return (g0 + (g1 - g0) * (wsfu - w0) / (w1 - w0)) * GPM
    (w0, g0), (w1, g1) = pts[-2], pts[-1]
    return (g1 + (g1 - g0) * (wsfu - w1) / (w1 - w0)) * GPM


def category(n_storeys: int, height_m: float | None = None) -> str:
    if n_storeys >= 5 or (height_m or 0) >= 15.0:
        return "high-rise"
    if n_storeys <= 2:
        return "2-storey"
    return f"{n_storeys}-storey"


def default_supply(cat: str) -> str:
    """2- to 4-storey: tap on the main by default; high-rise: zoned."""
    return "zoned" if cat == "high-rise" else "direct"


def new_building(storeys: int = 2, occupancy: str = "private") -> dict:
    floors = []
    for i in range(storeys):
        floors.append({"name": _floor_name(i), "level_m": None, "fixtures": {}, "occupants": None})
    return {
        "storeys": floors, "floor_height_m": 3.0, "occupancy": occupancy, "use": "residential",
        "supply": "auto", "street_pressure_m": None, "street_pressure_psi": None, "meter_loss_m": 2.0,
        "direct_fallback": "booster", "outlet_height_m": 1.2, "branch_length_m": None,
        "fittings_allowance": 0.3, "service_length_m": 15.0, "roughness_C": 140.0, "material": "PPR / copper",
        "cistern_low_level_m": -1.5, "tank_staging_m": None, "tank_depth_m": 2.0, "lpcd": 150.0,
        "occupants_per_floor": None, "transfer_pump_hours": 4.0, "pump_efficiency": 0.65,
        "code": dict(CODE), "fixture_wsfu": {}, "source": {},
    }


def _floor_name(i: int) -> str:
    if i == 0:
        return "Ground floor"
    n = i + 1
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf} floor"


def wsfu_of(b: dict, fixtures: dict) -> tuple[float, bool]:
    k = 1 if b.get("occupancy") == "public" else 0
    tot, fv = 0.0, False
    for name, count in (fixtures or {}).items():
        if not count:
            continue
        spec = FIXTURES.get(name)
        if spec is None:
            continue
        w = (b.get("fixture_wsfu") or {}).get(name)
        w = float(w) if w is not None else float(spec["wsfu"][k])
        tot += w * float(count)
        fv = fv or spec["flushometer"]
    return tot, fv


def _min_branch(fixtures: dict) -> float:
    return max([FIXTURES[f]["min_branch_mm"] for f, c in (fixtures or {}).items() if c and f in FIXTURES] or [15])


def _pick_size(q_lps: float, vmax: float, min_mm: float = 15) -> float:
    for d in BUILDING_SIZES_MM:
        if d < min_mm:
            continue
        a = math.pi * (d / 1000) ** 2 / 4
        if q_lps / 1000 / a <= vmax:
            return float(d)
    return float(BUILDING_SIZES_MM[-1])


# --------------------------------------------------------------------------------------------- network
def generate(project: dict) -> dict:
    """Build the riser network from ``project['building']`` into nodes, pipes, pumps and valves.
    Returns the project (changed in place) with ``building_design`` (supply, zones, assumptions)."""
    p = project
    b = p["building"]
    code = {**CODE, **(b.get("code") or {})}
    ass: list[dict] = []

    def note(topic, text, value=None):
        ass.append({"topic": topic, "text": text, "items": [], "value": value, "summary": ""})

    floors = b["storeys"]
    n = len(floors)
    if n == 0:
        raise ValueError("The building has no storeys")
    fh = float(b.get("floor_height_m") or 3.0)
    levels = []
    lv_missing = []
    for i, f in enumerate(floors):
        if f.get("level_m") is None:
            levels.append(i * fh)
            lv_missing.append(f["name"])
        else:
            levels.append(float(f["level_m"]))
    if lv_missing:
        note("Storeys", f"Floor levels not given for {len(lv_missing)} floor(s); taken at {fh:g} m floor to floor "
             f"from the ground floor at 0.00", fh)
    roof = levels[-1] + fh
    height = roof
    cat = category(n, height)
    supply = b.get("supply") or "auto"
    if supply == "auto":
        supply = default_supply(cat)
        chosen_by = f"chosen for a {cat} building"
    else:
        chosen_by = "set in the project"
    oh = float(b.get("outlet_height_m") or 1.2)
    fit_ = float(b.get("fittings_allowance") if b.get("fittings_allowance") is not None else 0.3)
    C = float(b.get("roughness_C") or 140)
    pmin = kpa_to_m(code["min_pressure_kpa"])
    pmin_fv = kpa_to_m(code["min_pressure_flushometer_kpa"])
    pmax = kpa_to_m(code["max_static_kpa"])
    vmax = float(code["max_velocity_mps"])
    note("Outlets", f"Highest fixture outlet {oh:g} m above each floor; fittings add {fit_ * 100:.0f}% to the "
         f"pipe lengths; Hazen-Williams C = {C:g} ({b.get('material') or 'PPR / copper'})", oh)

    # floors: wsfu, flushometer, branch length
    fl = []
    for i, f in enumerate(floors):
        w, fv = wsfu_of(b, f.get("fixtures"))
        bl = f.get("branch_length_m") or b.get("branch_length_m")
        fl.append({"i": i, "name": f["name"], "level": levels[i], "wsfu": w, "fv": fv,
                   "branch": float(bl) if bl else 10.0, "branch_assumed": not bl,
                   "min_branch": _min_branch(f.get("fixtures")),
                   "preq": pmin_fv if fv else pmin})
    if any(x["branch_assumed"] for x in fl):
        note("Branches", "Horizontal run from the riser to the farthest fixture not given; taken as 10 m per floor", 10)
    if not any(x["wsfu"] for x in fl):
        raise ValueError("No fixtures on any floor: enter the fixtures per floor")
    fvb = any(x["fv"] for x in fl)
    unverified = sorted({FIXTURES[k]["label"] for f in floors for k, c in (f.get("fixtures") or {}).items()
                         if c and k in FIXTURES and not FIXTURES[k]["verified"] and
                         (b.get("fixture_wsfu") or {}).get(k) is None})
    if unverified:
        note("Fixture units", "Fixture unit values to check against RNPCP Table 6-5 (taken from the UPC): "
             + ", ".join(unverified), None)

    # daily demand, storage
    occ_missing = []
    occupants = 0.0
    for f in floors:
        o = f.get("occupants")
        if o is None:
            o = b.get("occupants_per_floor")
        if o is None:
            w, _ = wsfu_of(b, f.get("fixtures"))
            o = 0 if w == 0 else max(2, round(w / 3.0))
            occ_missing.append(f["name"])
        occupants += float(o)
    if occ_missing:
        note("Storage", "Occupants not given; estimated as 1 person per 3 fixture units on each floor "
             f"({occupants:g} in all), for the daily demand and storage only", occupants)
    daily_m3 = occupants * float(b.get("lpcd") or 150) / 1000.0

    nodes, pipes, pumps, valves = [], [], [], []

    def node(nid, x, z, typ="junction", **kw):
        d = {"id": nid, "type": typ, "x": round(x, 3), "y": round(z, 3)}
        if typ == "junction":
            d.update(elevation=round(z, 3), demand_lps=0.0)
        d.update(kw)
        nodes.append(d)
        return d

    def pipe(pid, a, c, L, role, **kw):
        d = {"id": pid, "from": a, "to": c, "length": round(L * (1 + fit_), 2), "diameter_mm": None,
             "roughness": C, "role": role, "vertices": [], "sized": True}
        d.update(kw)
        pipes.append(d)
        return d

    x_riser = 0.0
    design = {"category": cat, "supply": supply, "supply_label": SUPPLY_LABEL[supply], "chosen_by": chosen_by,
              "storeys": n, "height_m": round(height, 2), "roof_level_m": round(roof, 2),
              "wsfu_total": round(sum(x["wsfu"] for x in fl), 1), "flushometer": fvb,
              "peak_lps": round(hunter_lps(sum(x["wsfu"] for x in fl), fvb), 3),
              "occupants": occupants, "daily_m3": round(daily_m3, 2), "zones": [], "tanks": [],
              "pump_roles": {}, "floors": fl, "code": code}

    street = b.get("street_pressure_m")
    if street is None and b.get("street_pressure_psi") is not None:
        street = float(b["street_pressure_psi"]) * PSI
    if supply == "direct":
        if street is None:
            street = 14.0
            note("Supply", "Water main pressure at the tap not given; taken as 14 m (20 psi, 138 kPa) at peak hour. "
                 "Ask the water district for the actual pressure, or test it at the tap point.", street)
        mloss = float(b.get("meter_loss_m") if b.get("meter_loss_m") is not None else 2.0)
        boost = sorted(set(b.get("_boost_floors") or []))
        node("MAIN", -12, 0.0, "reservoir", head=round(float(street) - mloss, 3))
        if mloss:
            note("Supply", f"Water meter and corporation stop take {mloss:g} m of the main pressure at peak flow", mloss)
        node("METER", -6, 0.0, check=False)
        pipe("SERVICE", "MAIN", "METER", float(b.get("service_length_m") or 15), "service")
        design["main_pressure_m"] = float(street)
        base = "METER"
        if street - mloss > pmax:  # high main pressure: pressure-reducing valve after the meter
            node("METER-PRV", -4, 0.0, check=False)
            pset = round(pmax - oh - 2.0, 1)
            valves.append({"id": "PRV1", "from": "METER", "to": "METER-PRV", "type": "PRV", "setting_m": pset,
                           "diameter_mm": 25})
            base = "METER-PRV"
            note("Supply", f"Main pressure over {pmax:.0f} m (552 kPa): pressure-reducing valve after the meter set to "
                 f"{pset:g} m", pset)
        chain = [i for i in range(n) if i not in boost]
        if chain:
            _upfeed(node, pipe, fl, chain, base, x_riser, oh, "Z1")
            design["zones"].append({"name": "Z1", "floors": [fl[i]["name"] for i in chain],
                                    "fed_by": f"water main ({street:.1f} m, {street / PSI:.0f} psi at the tap)"})
        if boost:
            lo = float(b.get("cistern_low_level_m") if b.get("cistern_low_level_m") is not None else -1.5)
            xb = x_riser + max(x["branch"] for x in fl) + 8.0
            node("CISTERN", xb - 8, lo, "reservoir", head=lo)
            node("PUMP-S", xb - 5, lo - 1.0, check=False)
            node("PUMP-D", xb - 2, 0.0, check=False)
            pipe("SUCTION", "CISTERN", "PUMP-S", 3, "suction")
            pumps.append({"id": "BP1", "from": "PUMP-S", "to": "PUMP-D", "flow_lps": 1.0, "head_m": 20.0,
                          "role": "booster"})
            _upfeed(node, pipe, fl, boost, "PUMP-D", xb, oh, "ZB")
            design["zones"].append({"name": "ZB", "floors": [fl[i]["name"] for i in boost],
                                    "fed_by": "booster pump BP1 from a ground cistern filled from the main"})
            design["supply"] = "direct_boost"
            design["supply_label"] = SUPPLY_LABEL["direct_boost"]
            occ_b = sum(float(floors[i].get("occupants") or b.get("occupants_per_floor") or
                              max(2, round(fl[i]["wsfu"] / 3.0))) for i in boost)
            vol = occ_b * float(b.get("lpcd") or 150) / 1000.0 * code["storage_days"]
            design["tanks"].append({"id": "CISTERN", "role": "ground cistern (booster floors)", "volume_m3": round(vol, 2)})
            note("Supply", f"Ground cistern low water level {lo:g} m; filled from the main through a float valve "
                 "with an air gap", lo)
    elif supply in ("booster",):
        lo = float(b.get("cistern_low_level_m") if b.get("cistern_low_level_m") is not None else -1.5)
        node("CISTERN", -12, lo, "reservoir", head=lo)
        node("PUMP-S", -9, lo - 1.0, check=False)  # flooded suction
        node("PUMP-D", -6, 0.0, check=False)
        pipe("SUCTION", "CISTERN", "PUMP-S", 3, "suction")
        pumps.append({"id": "BP1", "from": "PUMP-S", "to": "PUMP-D", "flow_lps": 1.0, "head_m": 30.0, "role": "booster"})
        chain = list(range(n))
        _upfeed(node, pipe, fl, chain, "PUMP-D", x_riser, oh, "Z1")
        design["zones"].append({"name": "Z1", "floors": [fl[i]["name"] for i in chain], "fed_by": "booster pump BP1"})
        design["pump_roles"]["BP1"] = [f"F{i}" for i in chain]
        note("Supply", f"Ground cistern low water level {lo:g} m (below ground)", lo)
        design["tanks"].append({"id": "CISTERN", "role": "ground cistern", "volume_m3": round(daily_m3 * code["storage_days"], 2)})
    else:
        # roof tank (gravity) for roof_tank and zoned
        stg = b.get("tank_staging_m")
        depth = float(b.get("tank_depth_m") or 2.0)
        vol_roof = daily_m3 * code["storage_days"] / 3.0
        top = fl[-1]
        need_top = top["level"] + oh + top["preq"] + 3.0  # 3 m for friction in the risers
        if stg is None:
            stg_auto = max(1.0, need_top - (roof + 0.3))
            if supply == "roof_tank":
                stg = min(max(round(stg_auto * 2) / 2, 1.0), 6.0)
                note("Roof tank", f"Roof tank floor raised {stg:g} m above the roof slab (tank stand; 6 m at most), "
                     + ("so every floor gets the minimum pressure by gravity" if stg_auto <= 6.0 else
                        "floors it cannot serve by gravity get a booster pump"), stg)
            else:
                stg = 3.0
                note("Roof tank", "Roof tank floor taken 3 m above the roof slab (tank stand)", stg)
        tank_floor = roof + float(stg)
        low_head = tank_floor + 0.3
        dia = math.sqrt(4 * max(vol_roof, 0.5) / (math.pi * depth))
        node("ROOF-TANK", -6, tank_floor, "tank", elevation=round(roof, 3), staging_m=float(stg),
             diameter=round(dia, 2), min_level=0.1, init_level=0.3, max_level=depth)
        design["tanks"] += [{"id": "ROOF-TANK", "role": "roof tank", "volume_m3": round(vol_roof, 2),
                             "floor_m": round(tank_floor, 2), "diameter_m": round(dia, 2), "depth_m": depth},
                            {"id": "CISTERN", "role": "ground cistern (feeds the transfer pump)",
                             "volume_m3": round(daily_m3 * code["storage_days"] * 2 / 3, 2)}]
        note("Storage", f"Storage of {code['storage_days']:g} day(s) of demand ({daily_m3:.1f} m³/day): one third in the "
             "roof tank, two thirds in the ground cistern (usual split; adjust to the project). Pressures are "
             "checked with the roof tank at its low water level.", None)
        # which floors can be served by gravity?
        grav = [x for x in fl if low_head - (x["level"] + oh) >= x["preq"] + 2.0]
        boost = [x for x in fl if x not in grav]
        if supply == "roof_tank" and boost:
            pass  # still give the upper floors a booster
        # gravity downfeed riser with PRV zones
        node("TANK-OUT", -3, tank_floor - 0.5, check=False)
        pipe("TANK-DROP", "ROOF-TANK", "TANK-OUT", 2.0, "main")
        prev = "TANK-OUT"
        ref = low_head
        zone_idx = 1
        zfloors = []
        grav_sorted = sorted(grav, key=lambda x: -x["level"])
        pset = None
        for x in grav_sorted:
            i = x["i"]
            z_r = x["level"]
            z_out = z_r + oh
            if ref - z_out > pmax:  # static too high: a PRV above this floor
                if zfloors:
                    design["zones"].append({"name": f"Z{zone_idx}", "floors": zfloors,
                                            "fed_by": "roof tank" if zone_idx == 1 else f"PRV{zone_idx - 1}",
                                            "prv_setting_m": pset})
                zone_idx += 1
                zfloors = []
                pin = node(f"PRV{zone_idx - 1}-IN", x_riser, z_r + 0.6, check=False)
                pipe(f"R{prev}-{pin['id']}", prev, pin["id"], max(abs(_z(nodes, prev) - (z_r + 0.6)), 0.5), "riser")
                pout = node(f"PRV{zone_idx - 1}-OUT", x_riser + 0.5, z_r + 0.5, check=False)
                pset = round(oh + x["preq"] + 4.0, 1)  # pressure kept downstream of the valve
                valves.append({"id": f"PRV{zone_idx - 1}", "from": pin["id"], "to": pout["id"], "type": "PRV",
                               "setting_m": pset, "diameter_mm": 50})
                prev = pout["id"]
                ref = (z_r + 0.5) + pset
            rn = node(f"F{i}", x_riser, z_r, check=False, zone=f"Z{zone_idx}")
            pipe(f"R{i}", prev, rn["id"], max(abs(_z(nodes, prev) - z_r), 0.5), "riser")
            gn = node(f"G{i}", x_riser + x["branch"], z_out, zone=f"Z{zone_idx}",
                      min_pressure_m=round(x["preq"], 2), label=x["name"])
            pipe(f"B{i}", rn["id"], gn["id"], x["branch"] + oh, "branch", min_mm=x["min_branch"])
            prev = rn["id"]
            zfloors.append(x["name"])
        if zfloors:
            design["zones"].append({"name": f"Z{zone_idx}", "floors": zfloors,
                                    "fed_by": "roof tank" if zone_idx == 1 else f"PRV{zone_idx - 1}",
                                    "prv_setting_m": pset})
        if boost:
            xb = x_riser + max(x["branch"] for x in fl) + 8.0
            node("BOOST-S", xb - 5, tank_floor - 0.8, check=False)
            pipe("BOOST-SUC", "ROOF-TANK", "BOOST-S", 2.0, "suction")
            node("BOOST-D", xb - 2, tank_floor - 0.8, check=False)
            pumps.append({"id": "BP1", "from": "BOOST-S", "to": "BOOST-D", "flow_lps": 1.0, "head_m": 10.0,
                          "role": "booster"})
            prevb = "BOOST-D"
            for x in sorted(boost, key=lambda x: -x["level"]):
                i = x["i"]
                rn = node(f"F{i}", xb, x["level"], check=False, zone="ZB")
                pipe(f"R{i}", prevb, rn["id"], max(abs(_z(nodes, prevb) - x["level"]), 0.5), "riser")
                gn = node(f"G{i}", xb + x["branch"], x["level"] + oh, zone="ZB",
                          min_pressure_m=round(x["preq"], 2), label=x["name"])
                pipe(f"B{i}", rn["id"], gn["id"], x["branch"] + oh, "branch", min_mm=x["min_branch"])
                prevb = rn["id"]
            design["zones"].insert(0, {"name": "ZB", "floors": [x["name"] for x in sorted(boost, key=lambda x: -x["level"])],
                                       "fed_by": "booster pump BP1 from the roof tank"})
            design["pump_roles"]["BP1"] = [f"G{x['i']}" for x in boost]
        # transfer pump (cistern to roof tank), sized by hand: not part of the EPANET run
        lo = float(b.get("cistern_low_level_m") if b.get("cistern_low_level_m") is not None else -1.5)
        hrs = float(b.get("transfer_pump_hours") or 4.0)
        q_tp = max(daily_m3 / 3.0, daily_m3 * code["storage_days"] / 3.0) * 1000 / (hrs * 3600)
        d_tp = _pick_size(q_tp, vmax, 25)
        L_tp = (tank_floor + depth - lo + 10.0) * (1 + fit_)
        hf = 10.67 * L_tp * (q_tp / 1000) ** 1.852 / (C ** 1.852 * (d_tp / 1000) ** 4.87)
        h_tp = (tank_floor + depth + 0.5) - lo + hf + 3.0
        design["transfer_pump"] = {"flow_lps": round(q_tp, 3), "head_m": round(h_tp, 1), "pipe_mm": d_tp,
                                   "fill_hours": hrs, "static_m": round(tank_floor + depth + 0.5 - lo, 1),
                                   "friction_m": round(hf, 2),
                                   "power_kw": round(9.81 * q_tp / 1000 * h_tp / float(b.get("pump_efficiency") or 0.65), 2)}
        note("Transfer pump", f"Fills one third of a day's demand into the roof tank in {hrs:g} h; delivery pipe "
             f"{L_tp:.0f} m long including fittings; 3 m outlet allowance", hrs)

    # demands by Hunter's curve on the tree, then initial sizes by velocity
    _hunter_demands(nodes, pipes, pumps, valves, fl, fvb)
    by = {q["id"]: q for q in pipes}
    for q in pipes:
        qd = q.pop("_design_lps", 0.0)
        mn = q.pop("min_mm", 15)
        if q["role"] == "service":
            mn = max(mn, code["min_building_supply_mm"])
        q["diameter_mm"] = _pick_size(qd, vmax, mn)
        q["design_lps"] = round(qd, 4)
        q["min_mm"] = mn
    for pu in pumps:
        pu["flow_lps"] = round(max(pu.pop("_design_lps", 0.5), 0.2), 3)
    for v in valves:
        v["diameter_mm"] = _pick_size(v.pop("_design_lps", 0.5), vmax, 20)

    p["nodes"], p["pipes"], p["pumps"], p["valves"] = nodes, pipes, pumps, valves
    p["demand"].update(population=None, connections=None, peak_factor=1.0, min_hour_factor=0.02,
                       max_day_factor=1.0, fire_flow_lps=0.0, fire_nodes=[])
    p["criteria"].update(min_pressure_m=round(pmin, 2), max_pressure_m=round(pmax, 2), max_velocity_mps=vmax,
                         max_headloss_m_per_km=1000.0, min_velocity_mps=0.0)
    p["analysis"]["mode"] = "peak"
    if supply == "direct":
        # a pipe on the main is enlarged at most to 50 mm (or its velocity size, if larger): beyond that the
        # floor goes to the booster instead
        cap = max([50.0] + [q["diameter_mm"] for q in pipes])
        p["defaults"]["sizes_mm"] = [x for x in BUILDING_SIZES_MM if x <= cap]
    else:
        p["defaults"]["sizes_mm"] = BUILDING_SIZES_MM
    p["backdrop"] = None
    design["assumptions"] = ass + list(b.get("source", {}).get("assumptions", []))
    p["building_design"] = design
    return p


def _z(nodes, nid):
    for n in nodes:
        if n["id"] == nid:
            return n.get("elevation", n["y"])
    return 0.0


def _upfeed(node, pipe, fl, chain, base, x, oh, zone):
    prev = base
    zprev = 0.0
    for i in chain:
        f = fl[i]
        rn = node(f"F{i}", x, f["level"], check=False, zone=zone)
        pipe(f"R{i}", prev, rn["id"], max(abs(f["level"] - zprev), 0.5) + (6.0 if prev == base else 0.0), "riser")
        gn = node(f"G{i}", x + f["branch"], f["level"] + oh, zone=zone, min_pressure_m=round(f["preq"], 2),
                  label=f["name"])
        pipe(f"B{i}", rn["id"], gn["id"], f["branch"] + oh, "branch", min_mm=f["min_branch"])
        prev, zprev = rn["id"], f["level"]


def _hunter_demands(nodes, pipes, pumps, valves, fl, fv):
    """Give each link the Hunter flow of the fixture units downstream of it, and each node the
    difference, so that EPANET's pipe flows equal Hunter's flows (the network is a tree)."""
    links = pipes + pumps + valves
    src = {n["id"] for n in nodes if n["type"] in ("reservoir", "tank")}
    adj = {}
    for q in links:
        adj.setdefault(q["from"], []).append((q["to"], q))
        adj.setdefault(q["to"], []).append((q["from"], q))
    own = {f"G{x['i']}": x["wsfu"] for x in fl}
    parent, order, seen = {}, [], set(src)
    stack = list(src)
    while stack:
        u = stack.pop()
        order.append(u)
        for v, q in adj.get(u, []):
            if v not in seen:
                seen.add(v)
                parent[v] = (u, q)
                stack.append(v)
    sub = {}
    for u in reversed(order):
        sub[u] = sub.get(u, 0.0) + own.get(u, 0.0)
        if u in parent:
            pu, _q = parent[u]
            sub[pu] = sub.get(pu, 0.0) + sub[u]
    children = {}
    for v, (u, q) in parent.items():
        children.setdefault(u, []).append(v)
        q["_design_lps"] = hunter_lps(sub[v], fv)
    # Each floor's fixture group takes the Hunter flow of everything from its floor onward minus the
    # Hunter flow carried on along the riser, so every riser segment carries H(fixture units beyond it).
    for n in nodes:
        if n["type"] == "junction":
            n["demand_lps"] = 0.0
            n["wsfu_served"] = round(sub.get(n["id"], 0.0), 2)
    by_id = {n["id"]: n for n in nodes}
    for g in own:
        if g not in parent:
            continue
        f, _q = parent[g]
        onward = sum(hunter_lps(sub[c], fv) for c in children.get(f, []) if c != g)
        by_id[g]["demand_lps"] = round(max(hunter_lps(sub[f], fv) - onward, 0.0), 5)


# ---------------------------------------------------------------------------------------------- design
def design(project: dict) -> tuple[dict, dict, list[str]]:
    """Generate, then size pipes and pumps with EPANET. Returns (project, analysis result, log)."""
    from . import analysis as A
    p0 = copy.deepcopy(project)
    b0 = p0["building"]
    b0.pop("_boost_floors", None)
    cat0 = category(len(b0["storeys"]))
    sup = b0.get("supply") or "auto"
    direct = sup == "direct" or (sup == "auto" and default_supply(cat0) == "direct")
    if not direct:
        return _design_once(p0)
    # direct feed: every floor the main can reach stays on the main (pipes enlarged as needed); the
    # floors above get a cistern + booster, unless the project asks for a report only
    n = len(b0["storeys"])
    fallback = b0.get("direct_fallback") or "booster"
    probe = copy.deepcopy(p0)
    generate(probe)
    pd = probe["building_design"]
    street, mloss = pd["main_pressure_m"], float(b0.get("meter_loss_m") if b0.get("meter_loss_m") is not None else 2.0)
    oh = float(b0.get("outlet_height_m") or 1.2)
    static_need = {x["i"]: mloss + x["level"] + oh + x["preq"] for x in pd["floors"]}
    boost = sorted(i for i, v in static_need.items() if v > street) if fallback == "booster" else []
    if boost:
        boost = list(range(min(boost), n))
    while True:
        q = copy.deepcopy(p0)
        q["building"]["_boost_floors"] = boost
        p, res, log = _design_once(q)
        short = [int(g["id"][1:]) for g in res["nodes"] if g["id"].startswith("G")
                 and int(g["id"][1:]) not in boost and g["p_min"] < g["p_req"] - 1e-6]
        if not short or fallback != "booster":
            break
        top_direct = max(i for i in range(n) if i not in boost)
        boost = list(range(top_direct, n))
    # main pressure each floor needs for direct feed (friction from the floors on the main)
    gs = {int(g["id"][1:]): g for g in res["nodes"] if g["id"].startswith("G")}
    fr = [street - mloss - g["elevation"] - g["p_min"] for i, g in gs.items() if i not in boost]
    friction = max(fr) if fr else 3.0
    need = {}
    for x in pd["floors"]:
        i = x["i"]
        if i in gs and i not in boost:
            need[i] = street + gs[i]["p_req"] - gs[i]["p_min"]
        else:
            need[i] = static_need[i] + friction + 0.5 * (i - (max(fr and [k for k in gs if k not in boost]) if fr else 0))
    d = p["building_design"]
    d["main_needed_m"] = round(max(need.values()), 2)
    d["main_needed_by_floor"] = {pd["floors"][i]["name"]: round(v, 2) for i, v in sorted(need.items())}
    d["direct_fallback"] = fallback
    d["boost_floors"] = [pd["floors"][i]["name"] for i in sorted(boost) if i < len(pd["floors"])]
    res["building"] = checks(p, res)
    return p, res, log


def _design_once(project: dict, autosize: bool = True) -> tuple[dict, dict, list[str]]:
    from . import analysis as A
    p = project
    generate(p)
    d = p["building_design"]
    log: list[str] = []
    eff = float(p["building"].get("pump_efficiency") or 0.65)
    for rnd in range(8):
        # pumps: set head so the worst fixture group they serve just meets its pressure (+1 m)
        res = A.analyse(p)
        changed = False
        nodes = {x["id"]: x for x in res["nodes"]}
        for pu in p["pumps"]:
            served = [nid for nid in _downstream(p, pu["to"]) if nid.startswith("G")]
            if not served:
                continue
            margin = min(nodes[s]["p_min"] - nodes[s]["p_req"] for s in served)
            if abs(margin - 1.0) > 0.25:
                pu["head_m"] = round(max(pu["head_m"] - margin + 1.0, 2.0), 1)
                changed = True
        if not changed:
            break
    p2, sl = A.autosize(p, max_rounds=30) if autosize else (p, [])
    if sl:
        log += sl
        p = p2
        for rnd in range(6):
            res = A.analyse(p)
            nodes = {x["id"]: x for x in res["nodes"]}
            changed = False
            for pu in p["pumps"]:
                served = [nid for nid in _downstream(p, pu["to"]) if nid.startswith("G")]
                if served:
                    margin = min(nodes[s]["p_min"] - nodes[s]["p_req"] for s in served)
                    if abs(margin - 1.0) > 0.25:
                        pu["head_m"] = round(max(pu["head_m"] - margin + 1.0, 2.0), 1)
                        changed = True
            if not changed:
                break
    res = A.analyse(p)
    d = p["building_design"]
    d["pumps"] = []
    for pu in p["pumps"]:
        pr = next(x for x in res["pumps"] if x["id"] == pu["id"])
        pu["power_kw"] = None
        d["pump_roles"].setdefault(pu["id"], [])
        pu_info = {"id": pu["id"], "flow_lps": pu["flow_lps"], "head_m": pu["head_m"],
                   "gpm": round(pu["flow_lps"] / GPM, 1), "power_kw": round(9.81 * pu["flow_lps"] / 1000 * pu["head_m"] / eff, 2),
                   "operating_flow_lps": pr["flow_lps"], "operating_head_m": pr["head_gain_m"]}
        d["pumps"].append(pu_info)
    res["building"] = checks(p, res)
    return p, res, log


def _downstream(p, start):
    adj = {}
    for q in p["pipes"] + p["pumps"] + p["valves"]:
        adj.setdefault(q["from"], []).append(q["to"])
        adj.setdefault(q["to"], []).append(q["from"])
    src = {n["id"] for n in p["nodes"] if n["type"] in ("reservoir", "tank")}
    seen, stack = {start}, [start]
    # walk away from the pump's suction side
    pumps_from = {pu["from"] for pu in p["pumps"]}
    while stack:
        u = stack.pop()
        for v in adj.get(u, []):
            if v not in seen and v not in src and v not in pumps_from:
                seen.add(v)
                stack.append(v)
    return seen


def checks(p: dict, res: dict) -> dict:
    """The plumbing code design checks, as rows for the report and the app."""
    d = p["building_design"]
    code = d["code"]
    nodes = {x["id"]: x for x in res["nodes"]}
    pipes = {x["id"]: x for x in res["pipes"]}
    rows = []

    def row(item, req, got, ok, ref, verify=False):
        rows.append({"item": item, "required": req, "provided": got, "ok": ok, "ref": ref, "verify": verify})

    groups = [x for x in res["nodes"] if x["id"].startswith("G")]
    if d.get("main_pressure_m") is not None:
        street = d["main_pressure_m"]
        names = {x["i"]: x["name"] for x in d["floors"]}
        on_main = [z for z in d["zones"] if z["name"] == "Z1"]
        main_floors = set(on_main[0]["floors"]) if on_main else set()
        nb = d.get("main_needed_by_floor") or {}
        need_main = max([v for k, v in nb.items() if k in main_floors] or [0.0])
        if main_floors and nb:
            row("Main pressure at the tap, peak hour", f"≥ {need_main:.1f} m ({need_main / PSI:.0f} psi) for the floors on the main",
                f"{street:.1f} m ({street / PSI:.0f} psi)", street >= need_main - 1e-6,
                "Height to the highest fixture + friction + meter loss + 103 kPa (15 psi) at the fixture")
        if nb and len(main_floors) < len(names):
            top = max(nb.values())
            row("Main pressure for direct feed of every floor", f"{top:.1f} m ({top / PSI:.0f} psi), approx.",
                f"{street:.1f} m: " + ("booster for " + ", ".join(n for n in names.values() if n not in main_floors)
                                      if d.get("direct_fallback", "booster") == "booster" else "short"),
                d.get("direct_fallback", "booster") == "booster",
                "Floors above what the main can reach are boosted from a ground cistern")
    for g in sorted(groups, key=lambda x: -x["elevation"]):
        nm = next((n.get("label") for n in p["nodes"] if n["id"] == g["id"]), g["id"])
        fvf = g["p_req"] > kpa_to_m(code["min_pressure_kpa"]) + 0.01
        row(f"{nm}: flowing pressure at the fixtures",
            f"≥ {g['p_req']:.1f} m ({g['p_req'] * 9.80665:.0f} kPa){' flushometer' if fvf else ''}",
            f"{g['p_min']:.1f} m ({g['p_min'] * 9.80665:.0f} kPa)", g["p_min"] >= g["p_req"] - 1e-6,
            "RNPCP Ch. 6 (UPC-based): 103 kPa (15 psi) minimum" + ("; flushometer valve minimum per manufacturer" if fvf else ""),
            verify=fvf)
        row(f"{nm}: static pressure (no flow)", f"≤ {kpa_to_m(code['max_static_kpa']):.1f} m (552 kPa, 80 psi)",
            f"{g['p_max']:.1f} m", g["p_max"] <= kpa_to_m(code["max_static_kpa"]) + 1e-6,
            "RNPCP Ch. 6: pressure-reducing valve required above 552 kPa (80 psi)")
    vmax = code["max_velocity_mps"]
    worst = max(res["pipes"], key=lambda x: x["velocity"]) if res["pipes"] else None
    if worst:
        row("Highest velocity in the piping", f"≤ {vmax:g} m/s", f"{worst['velocity']:.2f} m/s in {worst['id']}",
            worst["velocity"] <= vmax + 1e-6, "Design limit used with the UPC Appendix A sizing method (editable)", verify=True)
    small = [q for q in p["pipes"] if q.get("role") == "branch" and q["diameter_mm"] < q.get("min_mm", 15)]
    row("Fixture branch sizes", "15 mm min.; 20 mm flushometer urinal; 25 mm flushometer water closet",
        "all meet" if not small else ", ".join(q["id"] for q in small), not small,
        "RNPCP Table 6-5 (UPC-based) minimum fixture branch sizes", verify=True)
    svc = [q for q in p["pipes"] if q.get("role") == "service"]
    if svc:
        row("Building supply size", f"≥ {code['min_building_supply_mm']:g} mm (3/4 in)", f"{svc[0]['diameter_mm']:g} mm",
            svc[0]["diameter_mm"] >= code["min_building_supply_mm"], "RNPCP Ch. 6 (UPC-based) minimum building supply")
    if d["supply"] != "direct":
        row("Storage", f"≥ {code['storage_days']:g} day of demand where the supply is intermittent",
            f"{sum(t['volume_m3'] for t in d['tanks']):.1f} m³ for {d['daily_m3']:.1f} m³/day",
            True, "RNPCP Ch. 6: approved storage for intermittent public supply", verify=True)
    for v in res.get("valves", []):
        row(f"{v['id']} pressure-reducing valve", f"keeps {v['setting_m']:.1f} m downstream",
            f"reduces {v['drop_static_m']:.1f} m at no flow", True, "Zone limit 552 kPa (80 psi) static")
    notes = [
        "Protect the potable supply: air gap at every tank inlet, backflow preventers where required (RNPCP Ch. 6).",
        "Provide an expansion tank or relief where a pressure-reducing valve or check valve makes a closed system.",
        "Install water hammer arrestors at quick-closing valves and flushometers.",
        "Pumps: provide a duty and a standby pump of the size shown; a pressure tank or variable speed control "
        "for booster sets.",
        "Hot water piping, fire protection (sprinklers, standpipes) and sanitary drainage are not designed here.",
    ]
    return {"rows": rows, "all_ok": all(r["ok"] for r in rows), "notes": notes}


# ------------------------------------------------------------------------------------------ from DXF
FIXTURE_PATTERNS = [
    ("urinal_flushometer", re.compile(r"\b(urinal|ur\b|uri)", re.I)),
    ("water_closet_flushometer", re.compile(r"(wc|w\.c\.?|toilet|closet).*(fv|flush\s*valve|flushometer)|flushometer", re.I)),
    ("water_closet_tank", re.compile(r"\b(wc|w\.c\.?|toilet|water\s*closet|closet|commode)\b|^wc|toilet", re.I)),
    ("lavatory", re.compile(r"\b(lav|lavatory|lavatories|wash\s*basin|basin|vanity|hand\s*sink)\b|^lav", re.I)),
    ("kitchen_sink", re.compile(r"\b(ks|k\.s\.|kitchen\s*sink|sink)\b|^sink|^ks", re.I)),
    ("shower", re.compile(r"\b(sh|shower|shwr|sho)\b|^shower", re.I)),
    ("bathtub", re.compile(r"\b(bt|tub|bath\s*tub|bathtub)\b", re.I)),
    ("laundry_tub", re.compile(r"\b(lt|laundry|laundry\s*tub)\b", re.I)),
    ("clothes_washer", re.compile(r"\b(washer|wm|washing\s*machine|cw\s*box)\b", re.I)),
    ("service_sink", re.compile(r"\b(ss|mop\s*sink|service\s*sink|janitor)\b", re.I)),
    ("hose_bibb", re.compile(r"\b(hb|hose\s*bibb?|faucet|gf)\b", re.I)),
    ("bidet", re.compile(r"\b(bidet|health\s*faucet)\b", re.I)),
    ("drinking_fountain", re.compile(r"\b(df|drinking\s*fountain)\b", re.I)),
]
ORD = {"ground": 1, "first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4,
       "fifth": 5, "5th": 5, "sixth": 6, "6th": 6, "seventh": 7, "7th": 7, "eighth": 8, "8th": 8, "ninth": 9,
       "9th": 9, "tenth": 10, "10th": 10}
FLOOR_RE = re.compile(r"\b(ground|basement|mezzanine|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|"
                      r"\d{1,2}(?:st|nd|rd|th)|typical)\s*(?:floor|flr\.?|level|storey)?\s*(?:plumbing\s*|water\s*(?:line\s*)?|"
                      r"floor\s*)?(?:layout\s*)?plan\b", re.I)
RANGE_RE = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?\s*(?:to|-|–|thru|through)\s*(\d{1,2})(?:st|nd|rd|th)?", re.I)
STOREY_RE = re.compile(r"\b(\d{1,2}|two|three|four|five|six|seven|eight|nine|ten)\s*[- ]?\s*(?:storey|story|stories|storeys)\b", re.I)
WORDN = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
LEVEL_RE = re.compile(r"\b(?:FFL|F\.F\.L\.?|FL\.?|EL\.?|ELEV\.?|LEVEL)\s*[:=]?\s*\+?\s*(-?\d+(?:\.\d+)?)", re.I)
FLOORHT_RE = re.compile(r"floor\s*(?:to|-)\s*floor\s*(?:height)?\s*[:=]?\s*(\d+(?:\.\d+)?)", re.I)


ROOFTANK_RE = re.compile(r"\b(roof\s*(?:deck\s*)?(?:water\s*)?tank|overhead\s*(?:water\s*)?tank|elevated\s*(?:water\s*)?tank|"
                         r"e\.?w\.?t\.?|o\.?h\.?t\.?)\b", re.I)
BOOST_RE = re.compile(r"\b(cistern|ground\s*(?:water\s*)?tank|underground\s*(?:water\s*)?tank|water\s*reservoir|"
                      r"booster|(?:water\s*)?pump|pressure\s*tank|hydro\s*-?\s*pneumatic|hpt|bwp)\b", re.I)
MAINTAP_RE = re.compile(r"\b(tap\s*(?:to|on|in)?\s*(?:the\s*)?(?:water\s*)?main|from\s*(?:the\s*)?(?:water\s*)?main|"
                        r"connect(?:ion)?\s*to\s*(?:the\s*)?(?:water\s*)?main|water\s*meter|wm\b|service\s*connection)", re.I)
PRESS_RE = re.compile(r"(?:pressure|press\.?)[^0-9]{0,25}(\d+(?:\.\d+)?)\s*(psi|kpa|bar|mwc|m\b)"
                      r"|(\d+(?:\.\d+)?)\s*(psi|kpa)\b", re.I)


def supply_hints(texts: list[str], block_names: list[str]) -> dict:
    """What the drawing says about the supply: a roof tank, a cistern / booster / pump, a tap on the main,
    and the main pressure if it is written ("WATER MAIN PRESSURE 25 PSI", "180 kPa")."""
    out = {"supply": None, "why": None, "pressure_m": None, "pressure_text": None, "main_tap": None}
    allt = [t for t in texts if t] + [b.replace("_", " ").replace("-", " ") for b in block_names]
    for t in allt:
        if ROOFTANK_RE.search(t):
            out["supply"], out["why"] = "roof_tank", t
            break
    if out["supply"] is None:
        for t in allt:
            m = BOOST_RE.search(t)
            if m:
                out["supply"], out["why"] = "booster", t
                break
    for t in allt:
        if MAINTAP_RE.search(t):
            out["main_tap"] = t
            break
    for t in texts:
        m = PRESS_RE.search(t or "")
        if not m:
            continue
        if m.group(3) and not re.search(r"main|supply|street|water|line|service|static|residual", t, re.I):
            continue
        v = float(m.group(1) or m.group(3))
        u = (m.group(2) or m.group(4)).lower()
        metres = {"psi": v * PSI, "kpa": v / 9.80665, "bar": v * 10.197, "mwc": v, "m": v}[u]
        if 3 <= metres <= 120:
            out["pressure_m"], out["pressure_text"] = round(metres, 2), t
            break
    return out


def classify_fixture(name: str) -> str | None:
    s = name.strip()
    if not s or len(s) > 60:
        return None
    for key, rx in FIXTURE_PATTERNS:
        if rx.search(s):
            return key
    return None


def detect(dxf_path) -> dict | None:
    """Look for a building plumbing plan in a DXF. Returns a building spec or None.

    Signs of a building: floor plan titles ("GROUND FLOOR PLAN", "2ND FLOOR PLAN", "TYPICAL FLOOR PLAN
    5TH-12TH"), "n-STOREY" in a title, and fixture blocks (WC, LAV, SHOWER, KS, UR, HB...) or fixture tags.
    Fixtures are given to the floor whose plan title is nearest below them.
    """
    from .dxfimport import _clean_text, _iter_entities, _read
    doc = _read(dxf_path)
    msp = doc.modelspace()
    texts, blocks, rects = [], [], []
    for e in _iter_entities_keep_inserts(msp):
        k = e.dxftype()
        if k == "LWPOLYLINE" and len(e) >= 4:
            pts = [(x, y) for x, y, *_ in e.get_points("xy")]
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            rects.append((min(xs), min(ys), max(xs), max(ys)))
        if k == "TEXT":
            texts.append((e.dxf.insert.x, e.dxf.insert.y, _clean_text(e.dxf.text)))
        elif k == "MTEXT":
            texts.append((e.dxf.insert.x, e.dxf.insert.y, _clean_text(e.text)))
        elif k == "INSERT":
            blocks.append((e.dxf.insert.x, e.dxf.insert.y, e.dxf.name))
    titles = []
    for x, y, t in texts:
        m = FLOOR_RE.search(t)
        if not m:
            continue
        w = m.group(1).lower()
        if w == "typical":
            r = RANGE_RE.search(t)
            if r:
                a, c = int(r.group(1)), int(r.group(2))
                titles.append({"x": x, "y": y, "floors": list(range(min(a, c), max(a, c) + 1)), "text": t})
            else:
                titles.append({"x": x, "y": y, "floors": [None], "text": t})
            continue
        if w in ("basement", "mezzanine"):
            continue
        num = ORD.get(w) or (int(re.match(r"\d+", w).group()) if re.match(r"\d+", w) else None)
        if num:
            titles.append({"x": x, "y": y, "floors": [num], "text": t})
    storey_hint = None
    for _x, _y, t in texts:
        m = STOREY_RE.search(t)
        if m:
            v = m.group(1).lower()
            storey_hint = int(v) if v.isdigit() else WORDN.get(v)
            break
    fixtures = []
    for x, y, nm in blocks:
        k = classify_fixture(nm.replace("_", " ").replace("-", " "))
        if k:
            fixtures.append((x, y, k, "block " + nm))
    if not fixtures:  # tags as text
        for x, y, t in texts:
            if len(t) <= 12:
                k = classify_fixture(t)
                if k:
                    fixtures.append((x, y, k, "tag " + t))
    if not titles and not storey_hint and len(fixtures) < 2:
        return None
    floors_known = sorted({f for t in titles for f in t["floors"] if f})
    n = max(floors_known + [storey_hint or 0, 1])
    b = new_building(n)
    counts = [dict() for _ in range(n)]
    assign_titles = [t for t in titles if t["floors"] and t["floors"][0]]
    # each title's plan outline: the large rectangle just above it (or around it)
    rects = sorted(rects, key=lambda r: -(r[2] - r[0]) * (r[3] - r[1]))[:60]
    for t in assign_titles:
        best = None
        for r in rects:
            w, h = r[2] - r[0], r[3] - r[1]
            if w <= 0 or h <= 0 or not (r[0] <= t["x"] <= r[2]):
                continue
            if t["y"] < r[1]:
                gap = r[1] - t["y"]
            elif t["y"] > r[3]:
                gap = t["y"] - r[3]
            else:
                gap = 0.0
            if gap > 0.5 * h:
                continue
            score = gap + 1e-6 * w * h
            if best is None or score < best[0]:
                best = (score, r)
        t["rect"] = best[1] if best else None
    for x, y, k, _src in fixtures:
        inside = [t for t in assign_titles if t.get("rect") and t["rect"][0] <= x <= t["rect"][2]
                  and t["rect"][1] <= y <= t["rect"][3]]
        if inside:
            t = min(inside, key=lambda t: (t["rect"][2] - t["rect"][0]) * (t["rect"][3] - t["rect"][1]))
            targets = t["floors"]
        elif assign_titles:
            def score(t):
                dy = t["y"] - y
                return math.hypot(t["x"] - x, dy) + (5 * abs(dy) if dy > 0 else 0)  # titles usually sit below
            t = min(assign_titles, key=score)
            targets = t["floors"]
        else:
            targets = [1]
        for fnum in targets:
            if 1 <= fnum <= n:
                counts[fnum - 1][k] = counts[fnum - 1].get(k, 0) + 1
    # levels near titles
    for t in assign_titles:
        best = None
        for x, y, s in texts:
            m = LEVEL_RE.search(s)
            if m and math.hypot(x - t["x"], y - t["y"]) < 0.25 * max(1.0, _extent(texts)):
                d = math.hypot(x - t["x"], y - t["y"])
                if best is None or d < best[0]:
                    best = (d, float(m.group(1)))
        if best and len(t["floors"]) == 1:
            lv = best[1]
            if abs(lv) > 200:  # drawn in mm
                lv /= 1000.0
            b["storeys"][t["floors"][0] - 1]["level_m"] = lv
    for _x, _y, s in texts:
        m = FLOORHT_RE.search(s)
        if m:
            v = float(m.group(1))
            b["floor_height_m"] = v / 1000.0 if v > 100 else v
            break
    for i, c in enumerate(counts):
        b["storeys"][i]["fixtures"] = c
    missing = [b["storeys"][i]["name"] for i in range(n) if not counts[i]]
    # floors with no fixtures found (e.g. a single typical plan): copy the nearest floor above that has some
    filled = []
    for i in range(n):
        if not counts[i]:
            src = next((counts[j] for j in list(range(i - 1, -1, -1)) + list(range(i + 1, n)) if counts[j]), None)
            if src:
                b["storeys"][i]["fixtures"] = dict(src)
                filled.append(b["storeys"][i]["name"])
    src_ass = []
    if filled:
        src_ass.append({"topic": "Fixtures", "text": "No fixtures found on the plan of " + ", ".join(filled) +
                        "; copied from the nearest floor that has them", "items": [], "value": None, "summary": ""})
    hints = supply_hints([t for *_xy, t in texts], [nm for *_xy, nm in blocks])
    sup_notes = []
    if hints["pressure_m"] is not None:
        b["street_pressure_m"] = hints["pressure_m"]
        sup_notes.append(f"Main pressure read from the drawing: \"{hints['pressure_text']}\" = {hints['pressure_m']:.1f} m.")
    if hints["supply"] and category(n) != "high-rise":
        b["supply"] = hints["supply"]
        sup_notes.append(f"Supply set to {SUPPLY_LABEL[hints['supply']].lower()}, from \"{hints['why']}\" on the drawing.")
    elif hints["supply"]:
        sup_notes.append(f"\"{hints['why']}\" found on the drawing; a high-rise uses the zoned system.")
    elif category(n) != "high-rise":
        sup_notes.append("No cistern, booster, pump or roof tank shown: fed directly from the main"
                         + (f" (\"{hints['main_tap']}\")." if hints["main_tap"] else "."))
    by_kind = {}
    for _x, _y, k, s in fixtures:
        by_kind[k] = by_kind.get(k, 0) + 1
    b["source"] = {
        "kind": "dxf-building",
        "titles": [t["text"] for t in titles], "storeys_from": "floor plan titles" if floors_known else
        ("title text" if storey_hint else "fixtures only (1 storey)"),
        "fixtures_found": by_kind, "fixtures_from": "blocks" if any(s.startswith("block") for *_, s in fixtures) else "text tags",
        "assumptions": src_ass,
        "notes": [f"Building plan recognised: {n} storey(s) from the {('floor plan titles' if floors_known else 'title text' if storey_hint else 'drawing')}"
                  f" ({category(n)}).",
                  f"{len(fixtures)} fixture(s) found ({', '.join(f'{v} {FIXTURES[k]['label'].lower()}' for k, v in sorted(by_kind.items()))})."
                  if fixtures else "No fixtures found: enter them per floor."]
        + ([f"Floors with no fixtures on their plan: {', '.join(missing)}."] if missing else []) + sup_notes,
    }
    return b


def _extent(texts):
    xs = [t[0] for t in texts] or [0]
    ys = [t[1] for t in texts] or [0]
    return max(max(xs) - min(xs), max(ys) - min(ys))


def _iter_entities_keep_inserts(msp):
    """Model space entities plus INSERTs themselves (fixture blocks are counted by their block name)."""
    for e in msp:
        yield e
        if e.dxftype() == "INSERT":
            try:
                for v in e.virtual_entities():
                    if v.dxftype() in ("TEXT", "MTEXT"):
                        yield v
            except Exception:
                continue
