"""Shared steps for the command line and the app: create, import, run, write outputs."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from . import analysis as A
from . import model as M
from . import settings as S

SUFFIX = ".pwater.json"


def stem(p: Path) -> str:
    return p.name[: -len(SUFFIX)] if p.name.endswith(SUFFIX) else p.stem


def outputs(project_path: Path) -> dict:
    s = stem(project_path)
    d = project_path.parent
    return {"results": d / f"{s}.results.json", "pdf": d / f"{s}.report.pdf", "inp": d / f"{s}.inp",
            "nodes_csv": d / f"{s}.junctions.csv", "pipes_csv": d / f"{s}.pipes.csv"}


def safe_name(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in name).strip() or "Network"


def project_path_for(name: str) -> Path:
    safe = safe_name(name)
    return S.workspace() / safe / (safe + SUFFIX)


def _jsonable(o):
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if hasattr(o, "item"):
        return o.item()
    return o


def run(project_path: str | Path, autosize: bool = False, pdf: bool = True,
        prepared_by: str | None = None, checked_by: str | None = None) -> dict:
    pp = Path(project_path)
    p = M.load(pp)
    log = []
    if p.get("building"):
        from . import building as B
        p, res, log = B.design(p)
        M.save(p, pp)  # the generated riser network, so the app can show it
        res = _jsonable(res)
        res["building_design"] = _jsonable(p["building_design"])
        res["assumptions"] = p["building_design"]["assumptions"] + res["assumptions"]
        res["summary"]["all_ok"] = res["summary"]["all_ok"] and res["building"]["all_ok"]
        res["summary"]["assumed_values"] = len(p["building_design"]["assumptions"])
    else:
        if autosize:
            p, log = A.autosize(p)
            M.save(p, pp)
        res = _jsonable(A.analyse(p))
    res["autosize_log"] = log
    out = outputs(pp)
    out["results"].write_text(json.dumps(res, indent=1), encoding="utf-8")
    from .inpio import export_inp
    export_inp(p, out["inp"])
    with out["nodes_csv"].open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "type", "x_m", "y_m", "elevation_m", "avg_demand_lps", "peak_demand_lps",
                    "p_min_m", "p_max_m", "assumed", "issues"])
        for x in res["nodes"]:
            w.writerow([x["id"], x["type"], x["x"], x["y"], x["elevation"], x.get("demand_lps"),
                        x.get("peak_demand_lps"), x.get("p_min"), x.get("p_max"), " ".join(x["assumed"]),
                        "; ".join(x["issues"])])
    with out["pipes_csv"].open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "from", "to", "length_m", "diameter_mm", "C", "flow_lps", "velocity_mps", "headloss_m_per_km",
                    "assumed", "sized", "issues"])
        for x in res["pipes"]:
            w.writerow([x["id"], x["from"], x["to"], x["length"], x["diameter_mm"], x["roughness"], x["flow_lps"],
                        x["velocity"], x["hl_km"], " ".join(x["assumed"]), x["sized"], "; ".join(x["issues"])])
    if pdf:
        from .report import write_pdf
        st = S.load()
        write_pdf(res, out["pdf"], prepared_by if prepared_by is not None else st.get("prepared_by", ""),
                  checked_by if checked_by is not None else st.get("checked_by", ""))
    res["files"] = {k: str(v) for k, v in out.items() if v.exists()}
    return res


def import_file(path: str | Path, name: str | None = None, mode: str = "auto", **dxf_kw) -> dict:
    """A new project from a .dxf (a site network, or a building plumbing plan, recognised by itself)
    or an EPANET .inp. mode: "auto", "network" or "building"."""
    f = Path(path)
    if f.suffix.lower() == ".inp":
        from .inpio import import_inp
        return import_inp(f, name)
    if f.suffix.lower() != ".dxf":
        raise ValueError("Import reads .dxf or .inp. For a PDF or image plan, open the app and trace it.")
    if mode in ("auto", "building"):
        from . import building as B
        b = B.detect(f)
        if b is None and mode == "building":
            b = B.new_building(2)
            b["source"] = {"notes": ["No floor plans or fixtures recognised: enter the storeys and fixtures."]}
        if b is not None:
            p = M.new_project(name or f.stem)
            p["building"] = b
            p["source"] = {"kind": "dxf-building", "file": f.name, "notes": b["source"].get("notes", [])}
            return p
    from .dxfimport import import_dxf
    return import_dxf(f, name, **dxf_kw)


def new_building_project(name: str, storeys: int, fixtures: dict | None = None, occupancy: str = "private") -> dict:
    from . import building as B
    p = M.new_project(name)
    p["building"] = B.new_building(storeys, occupancy)
    for fl in p["building"]["storeys"]:
        fl["fixtures"] = dict(fixtures or {})
    p["source"] = {"kind": "building", "notes": []}
    return p
