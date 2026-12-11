"""EPANET .inp files: export a project (for EPANET 2.2 desktop or any other EPANET program) and
import an existing .inp into a project."""
from __future__ import annotations

from pathlib import Path

from . import model as M
from .analysis import _wn


def export_inp(project: dict, path: str | Path, scenario: str = "peak") -> Path:
    """Write the resolved network. scenario: "peak" (peak-hour demands, single period), "average"
    or "eps" (average demands with the 24 h pattern)."""
    import wntr
    r = M.resolve(project)
    if scenario == "eps":
        wn = _wn(r, 1.0, eps=True)
    else:
        wn = _wn(r, float(r["demand"]["peak_factor"]) if scenario == "peak" else 1.0)
    wn.name = r["name"]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wntr.network.write_inpfile(wn, str(path), units="LPS", version=2.2)
    return path


def import_inp(path: str | Path, name: str | None = None) -> dict:
    """Read an EPANET .inp. Every value in the file counts as given (none is flagged as assumed)."""
    import wntr
    wn = wntr.network.WaterNetworkModel(str(path))
    p = M.new_project(name or wn.name or Path(path).stem)
    for nid, n in wn.nodes():
        x, y = n.coordinates if n.coordinates else (0.0, 0.0)
        row = {"id": nid, "x": float(x), "y": float(y)}
        if n.node_type == "Junction":
            q = sum(d.base_value for d in n.demand_timeseries_list) if n.demand_timeseries_list else 0.0
            row.update(type="junction", elevation=float(n.elevation), demand_lps=round(q * 1000.0, 6))
        elif n.node_type == "Reservoir":
            row.update(type="reservoir", head=float(n.base_head))
        else:
            row.update(type="tank", elevation=float(n.elevation), staging_m=0.0, init_level=float(n.init_level),
                       min_level=float(n.min_level), max_level=float(n.max_level), diameter=float(n.diameter))
        p["nodes"].append(row)
    for lid, l in wn.links():
        if l.link_type == "Pipe":
            p["pipes"].append({"id": lid, "from": l.start_node_name, "to": l.end_node_name,
                               "length": float(l.length), "diameter_mm": round(float(l.diameter) * 1000, 2),
                               "roughness": float(l.roughness), "minor_loss": float(l.minor_loss),
                               "status": "closed" if str(l.initial_status).upper() == "CLOSED" else "open",
                               "vertices": [list(v) for v in (l.vertices or [])]})
        elif l.link_type == "Pump":
            row = {"id": lid, "from": l.start_node_name, "to": l.end_node_name}
            if l.pump_type == "POWER":
                row["power_kw"] = float(l.power) / 1000.0
            else:
                pts = l.get_pump_curve().points
                mid = pts[len(pts) // 2]
                row.update(flow_lps=float(mid[0]) * 1000.0, head_m=float(mid[1]))
            p["pumps"].append(row)
        else:  # valves become open pipes of the same size (noted)
            p["pipes"].append({"id": lid, "from": l.start_node_name, "to": l.end_node_name, "length": 1.0,
                               "diameter_mm": round(float(l.diameter) * 1000, 2), "roughness": 140.0,
                               "vertices": []})
            p.setdefault("import_notes", []).append(f"Valve {lid} read as a short open pipe.")
    p["demand"]["population"] = None
    p["demand"]["peak_factor"] = 1.0
    p["demand"]["min_hour_factor"] = 1.0
    p["source"] = {"kind": "inp", "file": Path(path).name,
                   "notes": ["Imported from EPANET: demands are used as given (peak and night factors set to 1; "
                             "change them under Demand if the file holds average-day demands)."]}
    return p
