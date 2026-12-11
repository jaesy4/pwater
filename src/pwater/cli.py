"""Command line: pwater new | import | run | set | export-inp | app | selftest."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from . import model as M
from . import service as SV


def _set(p: dict, assignments: list[str]) -> dict:
    """--set demand.population=1200 --set nodes.J4.elevation=12.5 --set pipes.P3.diameter_mm=150"""
    for a in assignments or []:
        key, _, raw = a.partition("=")
        try:
            val = json.loads(raw)
        except json.JSONDecodeError:
            val = raw
        parts = key.split(".")
        if parts[0] in ("nodes", "pipes", "pumps", "valves") and len(parts) == 3:
            item = next((x for x in p[parts[0]] if x["id"] == parts[1]), None)
            if item is None:
                raise SystemExit(f"No {parts[0][:-1]} {parts[1]}")
            item[parts[2]] = val
        else:
            cur = p
            for k in parts[:-1]:
                cur = cur[int(k)] if isinstance(cur, list) else cur.setdefault(k, {})
            if isinstance(cur, list):
                cur[int(parts[-1])] = val
            else:
                cur[parts[-1]] = val
    return p


def _print_summary(res: dict) -> None:
    sm = res["summary"]
    bd = res.get("building_design")
    if bd:
        print(f"{bd['category']} building, {bd['storeys']} storeys, {bd['height_m']:g} m: {bd['supply_label']}")
        print(f"  {bd['wsfu_total']:g} fixture units, peak {bd['peak_lps']:.2f} L/s"
              f" ({bd['peak_lps'] / 0.0630902:.0f} gpm), {bd['daily_m3']:g} m3/day")
        if bd.get("main_pressure_m") is not None:
            print(f"  main at the tap {bd['main_pressure_m']:.1f} m ({bd['main_pressure_m'] / 0.70307:.0f} psi)")
        for fl, m in (bd.get("main_needed_by_floor") or {}).items():
            fed = "booster" if fl in (bd.get("boost_floors") or []) else "main"
            print(f"    {fl}: needs {m:.1f} m ({m / 0.70307:.0f} psi) at the main -> fed by {fed}")
        for z in bd["zones"]:
            print(f"  zone {z['name']}: {', '.join(z['floors'])} <- {z['fed_by']}")
        for pu in bd.get("pumps", []):
            print(f"  pump {pu['id']}: {pu['flow_lps']:.2f} L/s at {pu['head_m']:.1f} m, about {pu['power_kw']:.2f} kW")
        if bd.get("transfer_pump"):
            t = bd["transfer_pump"]
            print(f"  transfer pump: {t['flow_lps']:.2f} L/s at {t['head_m']:.1f} m, about {t['power_kw']:.2f} kW")
        for t in bd["tanks"]:
            print(f"  {t['role']}: {t['volume_m3']:.1f} m3")
        for r in res["building"]["rows"]:
            if not r["ok"]:
                print(f"  FAILS: {r['item']}: {r['provided']} (needs {r['required']})")
    print(("ALL CHECKS PASS" if sm["all_ok"] else
           f"OUTSIDE CRITERIA: {sm['failing_nodes']} junction(s), {sm['failing_pipes']} pipe(s), "
           f"{sm.get('failing_fire', 0)} fire check(s)"))
    print((f"  demand avg {sm['average_lps']:.3f} L/s, peak {sm['peak_lps']:.3f} L/s; " if not bd else "  ") +
          f"pressure {sm['min_pressure']:.2f} m (at {sm['critical_node']}) to {sm['max_pressure']:.2f} m; "
          f"velocity up to {sm['max_velocity']:.2f} m/s")
    print(f"  {sm['assumed_values']} assumption(s):")
    for a in res["assumptions"]:
        print(f"   - {a['text']}" + (f" [{a['summary']}]" if a["summary"] else ""))
    for w in res["warnings"]:
        print(f"  WARNING: {w}")
    if res.get("autosize_log"):
        print("  auto-size: " + "; ".join(res["autosize_log"]))
    for k, v in res.get("files", {}).items():
        print(f"  {k}: {v}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pwater", description=f"pwater {__version__}: water network analysis "
                                 "on the EPANET 2.2 engine. With no command, opens the app.")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("new", help="empty project")
    s.add_argument("project")
    s.add_argument("--name")
    s = sub.add_parser("import", help="new project from a DXF plan or an EPANET .inp")
    s.add_argument("file")
    s.add_argument("-o", "--project", help="project file to write (default: in the workspace)")
    s.add_argument("--name")
    s.add_argument("--layers", help="comma-separated DXF layers holding the pipes (default: water-looking layers)")
    s.add_argument("--units", help="drawing units: mm, cm, m, ft, in, or metres per unit (default: from the file)")
    s.add_argument("--snap", type=float, default=0.25, help="snap tolerance in metres (default 0.25)")
    s.add_argument("--keep-all", action="store_true", help="keep parts of the drawing not connected to the main network")
    s.add_argument("--as", dest="mode", choices=["auto", "network", "building"], default="auto",
                   help="read the DXF as a site network or a building plumbing plan (default: recognise it)")
    s.add_argument("--set", action="append", default=[])
    s.add_argument("--run", action="store_true")
    s = sub.add_parser("building", help="new building plumbing project (2-, 3-, 4-storey or high-rise)")
    s.add_argument("project")
    s.add_argument("--name")
    s.add_argument("--storeys", type=int, required=True)
    s.add_argument("--fixtures", default="", help="per floor, e.g. water_closet_tank=2,lavatory=2,shower=2,kitchen_sink=1")
    s.add_argument("--public", action="store_true", help="public fixture units (offices, schools, malls)")
    s.add_argument("--main-psi", type=float, help="water main pressure at the tap, psi (default: assumed 20 psi)")
    s.add_argument("--supply", choices=["auto", "direct", "booster", "roof_tank", "zoned"],
                   help="auto (default): tap on the main for 2-4 storeys, zoned for high-rise")
    s.add_argument("--no-booster", action="store_true",
                   help="direct feed only: report floors the main cannot reach instead of boosting them")
    s.add_argument("--set", action="append", default=[])
    s.add_argument("--run", action="store_true")
    sub.add_parser("fixtures", help="list the fixture types and their fixture units")
    s = sub.add_parser("layers", help="list a DXF's layers")
    s.add_argument("file")
    s = sub.add_parser("set", help="change values: --set demand.population=1200 --set nodes.J1.type=reservoir")
    s.add_argument("project")
    s.add_argument("--set", action="append", default=[], required=True)
    s = sub.add_parser("run", help="analyse; writes results JSON, PDF report, .inp and CSV next to the project")
    s.add_argument("project")
    s.add_argument("--auto-size", action="store_true", help="step up assumed pipe sizes until the checks pass")
    s.add_argument("--no-pdf", action="store_true")
    s.add_argument("--prepared-by")
    s.add_argument("--checked-by")
    s = sub.add_parser("export-inp", help="write an EPANET .inp file")
    s.add_argument("project")
    s.add_argument("-o", "--out")
    s.add_argument("--scenario", choices=["peak", "average", "eps"], default="peak")
    s = sub.add_parser("app", help="open the app")
    s.add_argument("--no-browser", action="store_true")
    s.add_argument("--port", type=int, default=0)
    sub.add_parser("selftest", help="check that the app page and libraries are inside this program")
    sub.add_parser("version")
    a = ap.parse_args(argv)

    try:
        if a.cmd in (None, "app"):
            from .app.server import main as app_main
            return app_main(open_browser=not getattr(a, "no_browser", False), port=getattr(a, "port", 0))
        if a.cmd == "version":
            print(__version__)
        elif a.cmd == "selftest":
            from .app.server import selftest
            return selftest()
        elif a.cmd == "new":
            p = M.new_project(a.name or SV.stem(Path(a.project)))
            print(M.save(p, a.project))
        elif a.cmd == "layers":
            from .dxfimport import scan
            info = scan(a.file)
            print(f"units: {info['units']}")
            for l in info["layers"]:
                print(f"  {'*' if l['name'] in info['suggested'] else ' '} {l['name']:<30} lines {l['lines']:>5}  texts {l['texts']:>5}")
            print("* = used by default")
        elif a.cmd == "fixtures":
            from .building import FIXTURES
            print(f"{'name':<26}{'fixture':<34}{'WSFU private/public':<22}")
            for k, v in FIXTURES.items():
                print(f"{k:<26}{v['label']:<34}{v['wsfu'][0]:g} / {v['wsfu'][1]:g}{'' if v['verified'] else '   (verify)'}")
        elif a.cmd == "building":
            fx = {}
            for part in filter(None, a.fixtures.split(",")):
                k, _, v = part.partition("=")
                fx[k.strip()] = float(v)
            p = SV.new_building_project(a.name or SV.stem(Path(a.project)), a.storeys, fx,
                                        "public" if a.public else "private")
            if a.main_psi is not None:
                p["building"]["street_pressure_psi"] = a.main_psi
            if a.supply:
                p["building"]["supply"] = a.supply
            if a.no_booster:
                p["building"]["direct_fallback"] = "none"
            _set(p, a.set)
            M.save(p, a.project)
            print(f"{a.project}: {a.storeys} storeys")
            if a.run:
                _print_summary(SV.run(a.project))
        elif a.cmd == "import":
            units = a.units
            try:
                units = float(units) if units else None
            except ValueError:
                pass
            p = SV.import_file(a.file, a.name, a.mode, layers=a.layers.split(",") if a.layers else None,
                               units=units or a.units, snap_m=a.snap, keep="all" if a.keep_all else "largest")
            _set(p, a.set)
            out = Path(a.project) if a.project else SV.project_path_for(p["name"])
            M.save(p, out)
            if p.get("building"):
                from .building import category
                print(f"{out}: building plan, {len(p['building']['storeys'])} storeys "
                      f"({category(len(p['building']['storeys']))})")
            else:
                print(f"{out}: {sum(n['type'] == 'junction' for n in p['nodes'])} junctions, {len(p['pipes'])} pipes")
            for n_ in p.get("source", {}).get("notes", []):
                print("  - " + n_)
            if a.run:
                _print_summary(SV.run(out))
        elif a.cmd == "set":
            p = _set(M.load(a.project), a.set)
            M.save(p, a.project)
            print("saved")
        elif a.cmd == "run":
            _print_summary(SV.run(a.project, autosize=a.auto_size, pdf=not a.no_pdf,
                                  prepared_by=a.prepared_by, checked_by=a.checked_by))
        elif a.cmd == "export-inp":
            from .inpio import export_inp
            pp = Path(a.project)
            print(export_inp(M.load(pp), a.out or SV.outputs(pp)["inp"], a.scenario))
        return 0
    except Exception as exc:  # friendly message on the command line
        if a.cmd in ("run", "import", "set", "export-inp") and not isinstance(exc, SystemExit):
            print(f"error: {exc}", file=sys.stderr)
            return 1
        raise


if __name__ == "__main__":
    sys.exit(main())
