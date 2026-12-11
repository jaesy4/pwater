"""Hydraulic analysis on the EPANET 2.2 engine (through WNTR's EpanetSimulator) and the checks.

Scenarios (demand-driven, Hazen-Williams):
  * peak hour   : average-day demand x peak factor        -> lowest pressures, highest velocities
  * night       : average-day demand x night factor        -> highest pressures
  * fire flow   : maximum day + fire flow at one node      -> residual pressure (when asked)
  * 24 h        : extended period with the demand pattern  -> pressures, flows, tank levels over a day
"""
from __future__ import annotations

import contextlib
import io
import math
import tempfile
from pathlib import Path

from . import model as M

LPS = 1e-3  # m3/s per L/s


class AnalysisError(RuntimeError):
    pass


def _wn(r: dict, factor: float = 1.0, extra: dict | None = None, eps: bool = False):
    import wntr
    wn = wntr.network.WaterNetworkModel()
    wn.options.hydraulic.headloss = "H-W"
    wn.options.hydraulic.demand_model = "DD"
    if eps:
        wn.options.time.duration = int(r["analysis"].get("duration_h", 24)) * 3600
        wn.options.time.hydraulic_timestep = 3600
        wn.options.time.pattern_timestep = 3600
        wn.options.time.report_timestep = 3600
        wn.add_pattern("day", list(r["pattern"]))
        wn.options.hydraulic.pattern = "day"
    else:
        wn.options.time.duration = 0
    extra = extra or {}
    for n in r["nodes"]:
        xy = (float(n["x"]), float(n["y"]))
        if n["type"] == "junction":
            q = n["demand_lps"] * factor + extra.get(n["id"], 0.0)
            wn.add_junction(n["id"], base_demand=q * LPS, elevation=float(n["elevation"]), coordinates=xy,
                            demand_pattern="day" if eps else None)
        elif n["type"] == "reservoir":
            wn.add_reservoir(n["id"], base_head=float(n["head"]), coordinates=xy)
        elif n["type"] == "tank":
            wn.add_tank(n["id"], elevation=float(n["elevation"]) + float(n.get("staging_m") or 0.0),
                        init_level=float(n["init_level"]),
                        min_level=float(n["min_level"]), max_level=float(n["max_level"]),
                        diameter=float(n["diameter"]), coordinates=xy)
    for q in r["pipes"]:
        wn.add_pipe(q["id"], q["from"], q["to"], length=float(q["length"]),
                    diameter=float(q["diameter_mm"]) / 1000.0, roughness=float(q["roughness"]),
                    minor_loss=float(q.get("minor_loss") or 0.0),
                    initial_status="CLOSED" if q.get("status") == "closed" else "OPEN")
        if q.get("vertices"):
            wn.get_link(q["id"]).vertices = [tuple(v) for v in q["vertices"]]
    for v in r.get("valves", []):
        wn.add_valve(v["id"], v["from"], v["to"], diameter=float(v.get("diameter_mm") or 50) / 1000.0,
                     valve_type=v.get("type", "PRV"), minor_loss=0.0, initial_setting=float(v["setting_m"]))
    for pu in r.get("pumps", []):
        if pu.get("power_kw"):
            wn.add_pump(pu["id"], pu["from"], pu["to"], pump_type="POWER", pump_parameter=float(pu["power_kw"]))
        else:
            cname = f"curve_{pu['id']}"
            wn.add_curve(cname, "HEAD", [(float(pu["flow_lps"]) * LPS, float(pu["head_m"]))])
            wn.add_pump(pu["id"], pu["from"], pu["to"], pump_type="HEAD", pump_parameter=cname)
    return wn


def _sim(wn):
    import wntr
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        try:
            return wntr.sim.EpanetSimulator(wn).run_sim(file_prefix=str(Path(tmp) / "net"))
        except Exception as exc:  # EPANET error codes come through as exceptions
            raise AnalysisError(f"EPANET could not solve the network: {exc}") from exc


def _single(r: dict, factor: float, extra: dict | None = None) -> dict:
    res = _sim(_wn(r, factor, extra))
    return _unpack(r, res, 0)


def _unpack(r: dict, res, row) -> dict:
    pr = res.node["pressure"]
    hd = res.node["head"]
    fl = res.link["flowrate"]
    ve = res.link["velocity"]
    hl = res.link["headloss"]
    t = pr.index[row] if isinstance(row, int) else row
    out = {"pressure": {}, "head": {}, "flow": {}, "velocity": {}, "hl_km": {}}
    for n in r["nodes"]:
        out["pressure"][n["id"]] = float(pr.at[t, n["id"]])
        out["head"][n["id"]] = float(hd.at[t, n["id"]])
    for q in r["pipes"]:
        out["flow"][q["id"]] = float(fl.at[t, q["id"]]) / LPS
        out["velocity"][q["id"]] = abs(float(ve.at[t, q["id"]]))
        out["hl_km"][q["id"]] = abs(float(hl.at[t, q["id"]])) * 1000.0
    for q in r.get("valves", []):
        out["flow"][q["id"]] = float(fl.at[t, q["id"]]) / LPS
        out["velocity"][q["id"]] = abs(float(ve.at[t, q["id"]]))
        out["hl_km"][q["id"]] = out["head"][q["from"]] - out["head"][q["to"]]  # head dropped
    for q in r.get("pumps", []):
        out["flow"][q["id"]] = float(fl.at[t, q["id"]]) / LPS
        out["velocity"][q["id"]] = 0.0
        out["hl_km"][q["id"]] = out["head"][q["to"]] - out["head"][q["from"]]  # head gain
    return out


def _check_topology(r: dict) -> None:
    errs = M.validate(r)
    if errs:
        raise AnalysisError("; ".join(errs))
    src = {n["id"] for n in r["nodes"] if n["type"] in ("reservoir", "tank")}
    bad = [c for c in M.components(r) if not (c & src)]
    if bad:
        ids = sorted(set().union(*bad))
        raise AnalysisError(f"{len(ids)} node(s) are not connected to any source: {M._group(ids)}. "
                            "Connect them, give that part a source, or delete it.")


def analyse(project: dict) -> dict:
    """Resolve assumptions, run every scenario and the checks. Returns a JSON-ready dict."""
    r = M.resolve(project)
    _check_topology(r)
    dm, cr = r["demand"], r["criteria"]
    peak = _single(r, float(dm["peak_factor"]))
    night = _single(r, float(dm["min_hour_factor"]))
    runs = {"peak": peak, "night": night}

    eps = None
    if r["analysis"].get("mode") == "eps":
        res = _sim(_wn(r, 1.0, eps=True))
        times = list(res.node["pressure"].index)
        eps = {"hours": [t / 3600 for t in times], "pressure": {}, "flow": {}, "tank_level": {}}
        for n in r["nodes"]:
            eps["pressure"][n["id"]] = [round(float(v), 3) for v in res.node["pressure"][n["id"]]]
            if n["type"] == "tank":
                eps["tank_level"][n["id"]] = eps["pressure"][n["id"]]
        for q in r["pipes"] + r["pumps"]:
            eps["flow"][q["id"]] = [round(float(v) / LPS, 4) for v in res.link["flowrate"][q["id"]]]
        eps_v = {q["id"]: max(abs(float(v)) for v in res.link["velocity"][q["id"]]) for q in r["pipes"]}
        eps_hl = {q["id"]: max(abs(float(v)) for v in res.link["headloss"][q["id"]]) * 1000 for q in r["pipes"]}

    fire = []
    ff = float(dm.get("fire_flow_lps") or 0)
    if ff > 0:
        for fid in (dm.get("fire_nodes") or [])[:10]:
            if not any(n["id"] == fid and n["type"] == "junction" for n in r["nodes"]):
                continue
            fr = _single(r, float(dm["max_day_factor"]), {fid: ff})
            jun = [n["id"] for n in r["nodes"] if n["type"] == "junction"]
            low = min(jun, key=lambda j: fr["pressure"][j])
            fire.append({"node": fid, "flow_lps": ff, "residual_m": round(fr["pressure"][fid], 2),
                         "lowest_node": low, "lowest_m": round(fr["pressure"][low], 2),
                         "ok": fr["pressure"][fid] >= cr["fire_min_pressure_m"] and fr["pressure"][low] >= 0})

    eps_dry: dict[str, float] = {}
    eps_warn = []
    if eps:
        for n in r["nodes"]:
            if n["type"] == "tank":
                lv = eps["tank_level"][n["id"]]
                for h, v in zip(eps["hours"], lv):
                    if v <= float(n["min_level"]) + 0.01:
                        eps_warn.append(f"Tank {n['id']} runs down to its minimum level at hour {h:g} of the "
                                        "24-hour run. It needs a supply into it (a reservoir with a pipe or pump) "
                                        "or more storage; pressures after that hour are not meaningful.")
                        break
        for n in r["nodes"]:
            if n["type"] == "junction":
                for h, v in zip(eps["hours"], eps["pressure"][n["id"]]):
                    if v < -50:
                        eps_dry[n["id"]] = h
                        break

    # node checks
    nodes = []
    for n in r["nodes"]:
        row = {"id": n["id"], "type": n["type"], "x": n["x"], "y": n["y"], "elevation": n.get("elevation"),
               "demand_lps": n.get("demand_lps"), "assumed": n.get("assumed", []),
               "head_peak": round(peak["head"][n["id"]], 3)}
        if n["type"] == "junction":
            pmin, pmax = peak["pressure"][n["id"]], night["pressure"][n["id"]]
            if eps:
                ok_vals = [v for v in eps["pressure"][n["id"]] if v >= -50]
                if ok_vals:
                    pmin = min(pmin, min(ok_vals))
                    pmax = max(pmax, max(ok_vals))
            row.update(peak_demand_lps=round(n["demand_lps"] * dm["peak_factor"], 4),
                       p_min=round(pmin, 2), p_max=round(pmax, 2))
            issues = []
            pmin_req = float(n.get("min_pressure_m") or cr["min_pressure_m"])
            check = n.get("check", True)
            row["p_req"] = pmin_req if check else None
            if pmin < 0:
                issues.append("negative pressure")
            elif check and pmin < pmin_req:
                issues.append("low pressure")
            if check and pmax > cr["max_pressure_m"]:
                issues.append("high pressure")
            if n["id"] in eps_dry:
                issues.append(f"no supply from hour {eps_dry[n['id']]:g}")
            row["issues"] = issues
            row["ok"] = not issues
        else:
            row["head"] = n.get("head")
            row["ok"] = True
            row["issues"] = []
        nodes.append(row)

    pipes = []
    for q in r["pipes"]:
        v = peak["velocity"][q["id"]]
        hl = peak["hl_km"][q["id"]]
        if eps:
            v, hl = max(v, eps_v[q["id"]]), max(hl, eps_hl[q["id"]])
        issues, notes = [], []
        if v > cr["max_velocity_mps"]:
            issues.append("velocity high")
        if hl > cr["max_headloss_m_per_km"]:
            issues.append("head loss high")
        if v < cr["min_velocity_mps"] and q.get("status") != "closed":
            notes.append("low velocity")
        pipes.append({"id": q["id"], "from": q["from"], "to": q["to"], "length": q["length"],
                      "diameter_mm": q["diameter_mm"], "roughness": q["roughness"], "role": q.get("role"),
                      "assumed": q.get("assumed", []), "sized": bool(q.get("sized")),
                      "flow_lps": round(peak["flow"][q["id"]], 4), "velocity": round(v, 3),
                      "hl_km": round(hl, 3), "issues": issues, "notes": notes, "ok": not issues})
    pumps = [{"id": pu["id"], "from": pu["from"], "to": pu["to"], "flow_lps": round(peak["flow"][pu["id"]], 3),
              "head_gain_m": round(peak["hl_km"][pu["id"]], 2)} for pu in r["pumps"]]
    valves = [{"id": v["id"], "from": v["from"], "to": v["to"], "type": v.get("type", "PRV"),
               "setting_m": v["setting_m"], "flow_lps": round(peak["flow"][v["id"]], 3),
               "drop_m": round(peak["hl_km"][v["id"]], 2), "drop_static_m": round(night["hl_km"][v["id"]], 2)}
              for v in r["valves"]]

    jn = [x for x in nodes if x["type"] == "junction"]
    src_hgl = max([n["head"] for n in r["nodes"] if n["type"] == "reservoir"] +
                  [n["elevation"] + n["staging_m"] + n["init_level"] for n in r["nodes"] if n["type"] == "tank"], default=0)
    jc = [x for x in jn if x.get("p_req") is not None]
    highest = max(jc, key=lambda x: x["elevation"]) if jc else None
    warnings = []
    if highest and not r["pumps"] and src_hgl - highest["elevation"] < cr["min_pressure_m"]:
        warnings.append(f"The source head ({src_hgl:.1f} m) is less than {cr['min_pressure_m']:g} m above the "
                        f"highest junction {highest['id']} ({highest['elevation']:.1f} m): no pipe size can give "
                        "enough pressure there. Raise the source (elevated tank) or add a pump.")
    warnings += eps_warn
    crit = min(jc or jn, key=lambda x: x["p_min"] - (x.get("p_req") or 0)) if jn else None
    summary = {
        "all_ok": all(x["ok"] for x in nodes) and all(x["ok"] for x in pipes) and all(f["ok"] for f in fire),
        "failing_nodes": sum(not x["ok"] for x in nodes), "failing_pipes": sum(not x["ok"] for x in pipes),
        "failing_fire": sum(not f["ok"] for f in fire),
        "critical_node": crit["id"] if crit else None, "min_pressure": crit["p_min"] if crit else None,
        "max_pressure": max((x["p_max"] for x in (jc or jn)), default=None),
        "max_velocity": max((x["velocity"] for x in pipes), default=None),
        "max_hl_km": max((x["hl_km"] for x in pipes), default=None),
        "average_lps": r["totals"]["average_lps"],
        "peak_lps": round(r["totals"]["average_lps"] * dm["peak_factor"], 4),
        "source_hgl": src_hgl,
        "assumed_values": r["totals"]["assumed_values"],
    }
    return {"resolved": r, "nodes": nodes, "pipes": pipes, "pumps": pumps, "valves": valves, "fire": fire, "eps": eps,
            "summary": summary, "warnings": warnings, "assumptions": r["assumptions"],
            "notes": r["notes_auto"], "engine": engine_name()}


def engine_name() -> str:
    try:
        import wntr
        return f"EPANET 2.2 (through WNTR {wntr.__version__})"
    except Exception:
        return "EPANET 2.2"


def _bigger(d: float, sizes=None) -> float | None:
    for s in sizes or M.STANDARD_DIAMETERS_MM:
        if s > d + 1e-6:
            return float(s)
    return None


def _path_pipes(r: dict, start: str, end_ids: set) -> list[str]:
    """Pipes on the shortest path (by length) from ``start`` to the nearest source."""
    import heapq
    adj: dict[str, list] = {}
    pipe_ids = {q["id"] for q in r["pipes"]}
    for q in r["pipes"] + r.get("valves", []):  # not through pumps: a pumped zone is fixed by the pump
        adj.setdefault(q["from"], []).append((q["to"], q))
        adj.setdefault(q["to"], []).append((q["from"], q))
    dist, prev = {start: 0.0}, {}
    h = [(0.0, start)]
    while h:
        dd, u = heapq.heappop(h)
        if u in end_ids:
            out = []
            while u in prev:
                u, qid = prev[u]
                if qid in pipe_ids:
                    out.append(qid)
            return out
        if dd > dist.get(u, math.inf):
            continue
        for v, q in adj.get(u, []):
            nd = dd + float(q.get("length") or 1.0)
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = (u, q["id"])
                heapq.heappush(h, (nd, v))
    return []


def autosize(project: dict, max_rounds: int = 60) -> tuple[dict, list[str]]:
    """Step up pipe diameters (standard sizes) until velocity, head loss and minimum pressure pass.

    Changes only pipes whose diameter was not given (or was set by an earlier auto-size), so a
    diameter you entered from the plan is never changed. Returns (project, change log).
    """
    p = M.normalise(project)
    log: list[str] = []
    locked = {q["id"] for q in p["pipes"] if q.get("diameter_mm") is not None and not q.get("sized")}
    for _ in range(max_rounds):
        res = analyse(p)
        r = res["resolved"]
        cr = r["criteria"]
        by_id = {q["id"]: q for q in p["pipes"]}
        rq = {q["id"]: q for q in r["pipes"]}
        hits = set()
        for x in res["pipes"]:
            if x["issues"] and x["id"] not in locked:
                hits.add(x["id"])
        low = [x for x in res["nodes"] if x["type"] == "junction" and
               ({"low pressure", "negative pressure"} & set(x["issues"]))]
        if low and res["warnings"] and not hits:
            break
        if low:
            worst = min(low, key=lambda x: x["p_min"] - (x.get("p_req") or 0))
            srcs = {n["id"] for n in r["nodes"] if n["type"] in ("reservoir", "tank")}
            path = [pid for pid in _path_pipes(r, worst["id"], srcs) if pid not in locked]
            hl = {x["id"]: x["hl_km"] for x in res["pipes"]}
            path.sort(key=lambda pid: -hl[pid])
            hits |= set(path[:max(1, len(path) // 4)])
        changed = False
        for pid in hits:
            cur = rq[pid]["diameter_mm"]
            nb = _bigger(cur, p["defaults"].get("sizes_mm"))
            if nb is None:
                continue
            by_id[pid]["diameter_mm"] = nb
            by_id[pid]["sized"] = True
            by_id[pid].setdefault("assumed_before", cur)
            log.append(f"{pid}: {cur:g} -> {nb:g} mm")
            changed = True
        if not changed:
            break
    return p, log
