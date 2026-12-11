"""The app: a small local server (127.0.0.1 only, token-protected) and a one-page UI in a native window.

Everything runs on this computer with no internet: plan import (DXF, EPANET .inp, PDF or image to
trace), editing, EPANET analysis, PDF report.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .. import __version__
from .. import model as M
from .. import service as SV
from .. import settings as S

TOKEN = secrets.token_urlsafe(24)
_last_ping = [0.0]
_lock = threading.Lock()
UPLOADS = Path(tempfile.gettempdir()) / "pwater-uploads"


def _ui() -> str:
    from .ui_html import UI
    from ..building import FIXTURES
    fx = {k: {"label": v["label"], "wsfu": v["wsfu"], "verified": v["verified"]} for k, v in FIXTURES.items()}
    return (UI.replace("__TOKEN__", TOKEN).replace("__VERSION__", __version__)
            .replace("__FIXTURES__", json.dumps(fx)))


def _pp(path: str) -> Path:
    p = Path(path).expanduser()
    if not p.is_absolute():
        p = S.workspace() / p
    return p


def list_projects() -> list[dict]:
    out = []
    for f in sorted(S.workspace().rglob("*" + SV.SUFFIX), key=lambda q: -q.stat().st_mtime):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        res = SV.outputs(f)["results"]
        ok = None
        if res.exists() and res.stat().st_mtime >= f.stat().st_mtime - 1:
            try:
                ok = json.loads(res.read_text(encoding="utf-8"))["summary"]["all_ok"]
            except (OSError, json.JSONDecodeError, KeyError):
                ok = None
        out.append({"path": str(f), "name": d.get("name", SV.stem(f)), "modified": f.stat().st_mtime,
                    "nodes": len(d.get("nodes", [])), "pipes": len(d.get("pipes", [])), "ok": ok})
    return out


def project_view(path: str) -> dict:
    pp = _pp(path)
    p = M.load(pp)
    out = SV.outputs(pp)
    results = None
    if out["results"].exists() and out["results"].stat().st_mtime >= pp.stat().st_mtime - 1:
        try:
            results = json.loads(out["results"].read_text(encoding="utf-8"))
            results.pop("resolved", None)
        except (OSError, json.JSONDecodeError):
            results = None
    try:
        r = M.resolve(p)
        preview = {"assumptions": r["assumptions"], "totals": r["totals"],
                   "resolved_nodes": {n["id"]: {k: n.get(k) for k in ("elevation", "demand_lps", "head", "staging_m",
                                                                     "diameter", "init_level", "min_level",
                                                                     "max_level")} for n in r["nodes"]},
                   "resolved_pipes": {q["id"]: {k: q.get(k) for k in ("length", "diameter_mm", "roughness", "role")}
                                      for q in r["pipes"]}}
    except Exception as exc:
        preview = {"error": str(exc)}
    return {"path": str(pp), "project": p, "results": results, "preview": preview,
            "pdf": str(out["pdf"]) if out["pdf"].exists() else None,
            "inp": str(out["inp"]) if out["inp"].exists() else None,
            "errors": M.validate(p) if p["nodes"] else []}


def _save_upload(body: dict) -> Path:
    UPLOADS.mkdir(parents=True, exist_ok=True)
    name = Path(body["filename"]).name
    f = UPLOADS / (secrets.token_hex(4) + "-" + name)
    f.write_bytes(base64.b64decode(body["data"].split(",")[-1]))
    return f


def _backdrop(body: dict) -> dict:
    pp = _pp(body["path"])
    src = _save_upload(body)
    folder = pp.parent
    page = int(body.get("page") or 1)
    if src.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(str(src))
        if not (1 <= page <= len(pdf)):
            raise ValueError(f"The PDF has {len(pdf)} page(s)")
        pg = pdf[page - 1]
        w_pt = pg.get_width()
        scale = min(4.0, 6000 / max(w_pt, pg.get_height()))
        img = pg.render(scale=scale).to_pil()
        out = folder / f"{SV.stem(pp)}.backdrop.png"
        img.save(out)
        w, h = img.size
        pdf.close()
    else:
        out = folder / f"{SV.stem(pp)}.backdrop{src.suffix.lower()}"
        out.write_bytes(src.read_bytes())
        w, h = _image_size(out)
    src.unlink(missing_ok=True)
    p = M.load(pp)
    p["backdrop"] = {"file": out.name, "w": w, "h": h, "m_per_px": 0.05, "x0": 0.0, "y0": 0.0,
                     "calibrated": False, "opacity": 0.6, "source": body["filename"], "page": page}
    M.save(p, pp)
    return project_view(str(pp))


def _image_size(f: Path) -> tuple[int, int]:
    try:
        from PIL import Image
        with Image.open(f) as im:
            return im.size
    except Exception:
        data = f.read_bytes()
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        raise ValueError("Use a PNG, JPG or PDF plan")


def open_path(path: str) -> None:
    if os.name == "nt":
        os.startfile(path)  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def _allowed_file(path: str) -> Path:
    p = Path(path).resolve()
    ws = S.workspace().resolve()
    if ws not in p.parents and p != ws:
        raise PermissionError("Only files in the pwater workspace can be opened")
    return p


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _authorised(self, q) -> bool:
        return (q.get("t", [""])[0] == TOKEN) or self.headers.get("X-Token") == TOKEN

    def _json(self, obj, code=200):
        data = json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if not self._authorised(q):
            self.send_response(403)
            self.end_headers()
            return
        try:
            if u.path == "/":
                data = _ui().encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if u.path == "/api/projects":
                return self._json({"projects": list_projects(), "workspace": str(S.workspace()),
                                   "settings": S.load(), "version": __version__})
            if u.path == "/api/project":
                return self._json(project_view(q["path"][0]))
            if u.path == "/api/file":
                f = _allowed_file(q["path"][0])
                data = f.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            return self._json({"error": "not found"}, 404)
        except Exception as exc:
            return self._json({"error": str(exc)}, 400)

    def do_POST(self):
        u = urlparse(self.path)
        if not self._authorised(parse_qs(u.query)):
            return self._json({"error": "forbidden"}, 403)
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
            if u.path == "/api/ping":
                _last_ping[0] = time.time()
                return self._json({"ok": True})
            with _lock:
                if u.path == "/api/new":
                    name = (body.get("name") or "Water network").strip()
                    pp = SV.project_path_for(name)
                    if pp.exists():
                        raise ValueError(f"A project named {name} already exists")
                    if body.get("kind") == "building":
                        p = SV.new_building_project(name, int(body.get("storeys") or 2), {},
                                                    body.get("occupancy") or "private")
                    else:
                        p = M.new_project(name)
                    M.save(p, pp)
                    return self._json(project_view(str(pp)))
                if u.path == "/api/save":
                    pp = _pp(body["path"])
                    M.save(M.normalise(body["project"]), pp)
                    return self._json(project_view(str(pp)))
                if u.path == "/api/run":
                    pp = _pp(body["path"])
                    if body.get("project"):
                        M.save(M.normalise(body["project"]), pp)
                    res = SV.run(pp, autosize=bool(body.get("autosize")), pdf=True)
                    v = project_view(str(pp))
                    v["autosize_log"] = res.get("autosize_log", [])
                    return self._json(v)
                if u.path == "/api/dxf-scan":
                    from ..dxfimport import scan
                    f = _save_upload(body)
                    info = scan(f)
                    info["upload"] = str(f)
                    from ..building import category, detect
                    try:
                        b = detect(f)
                    except Exception:
                        b = None
                    info["building"] = None if b is None else {
                        "storeys": len(b["storeys"]), "category": category(len(b["storeys"])),
                        "notes": b["source"].get("notes", [])}
                    return self._json(info)
                if u.path == "/api/dxf-import":
                    f = Path(body["upload"])
                    if f.parent != UPLOADS:
                        raise PermissionError("bad upload")
                    units = body.get("units") or None
                    if units and units not in ("mm", "cm", "m", "ft", "in", "km"):
                        units = float(units)
                    name = (body.get("name") or f.stem.split("-", 1)[-1]).strip()
                    p = SV.import_file(f, name, body.get("mode") or "auto", layers=body.get("layers") or None,
                                       units=units, snap_m=float(body.get("snap") or 0.25),
                                       keep="all" if body.get("keep_all") else "largest")
                    p["source"]["file"] = f.name.split("-", 1)[-1]
                    pp = SV.project_path_for(name)
                    if pp.exists():
                        pp = pp.with_name(SV.safe_name(name) + "-" + time.strftime("%H%M%S") + SV.SUFFIX)
                    M.save(p, pp)
                    return self._json(project_view(str(pp)))
                if u.path == "/api/inp-import":
                    from ..inpio import import_inp
                    f = _save_upload(body)
                    p = import_inp(f, Path(body["filename"]).stem)
                    pp = SV.project_path_for(p["name"])
                    if pp.exists():
                        pp = pp.with_name(SV.safe_name(p["name"]) + "-" + time.strftime("%H%M%S") + SV.SUFFIX)
                    M.save(p, pp)
                    return self._json(project_view(str(pp)))
                if u.path == "/api/backdrop":
                    return self._json(_backdrop(body))
                if u.path == "/api/delete-project":
                    pp = _allowed_file(body["path"])
                    trash = pp.parent / "_deleted"
                    trash.mkdir(exist_ok=True)
                    pp.rename(trash / (pp.name + f".{int(time.time())}"))
                    return self._json({"ok": True})
            if u.path == "/api/open":
                target = body.get("path") or str(S.workspace())
                p = Path(target)
                if p.is_file():
                    p = _allowed_file(target)
                open_path(str(p))
                return self._json({"ok": True})
            if u.path == "/api/settings":
                st = S.load()
                for k in ("workspace", "prepared_by", "checked_by"):
                    if body.get(k) is not None:
                        st[k] = str(body[k]).strip()
                S.save(st)
                return self._json({"ok": True, "workspace": str(S.workspace())})
            if u.path == "/api/quit":
                threading.Thread(target=lambda: (time.sleep(0.3), os._exit(0)), daemon=True).start()
                return self._json({"ok": True})
            return self._json({"error": "not found"}, 404)
        except Exception as exc:
            return self._json({"error": str(exc), "trace": traceback.format_exc(limit=3)}, 400)


def _open_window(url: str) -> None:
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            if not base:
                continue
            edge = Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"
            if edge.exists():
                prof = S.DIR / "window"
                prof.mkdir(parents=True, exist_ok=True)
                subprocess.Popen([str(edge), f"--app={url}", f"--user-data-dir={prof}", "--window-size=1440,900",
                                  "--no-first-run"])
                return
    webbrowser.open(url)


def _watchdog():
    while True:
        time.sleep(5)
        if _last_ping[0] and time.time() - _last_ping[0] > 45:
            os._exit(0)


def _native_window(url: str) -> bool:
    try:
        import webview
    except Exception:
        return False
    try:
        webview.create_window(f"pwater {__version__} — water network analysis (EPANET)", url,
                              width=1440, height=900, min_size=(1100, 700))
        webview.start(gui="edgechromium" if os.name == "nt" else None, private_mode=False,
                      storage_path=str(S.DIR / "webview"))
        return True
    except Exception:
        return False


def selftest() -> int:
    from .ui_html import UI
    assert "<canvas" in UI and len(UI) > 10000
    try:
        import webview  # noqa: F401
        native = "yes"
    except Exception as exc:
        native = f"no ({exc})"
    from reportlab import Version
    from ..analysis import engine_name
    # a two-pipe network through the real EPANET engine
    from ..analysis import analyse
    p = M.new_project("selftest")
    p["nodes"] = [{"id": "R", "type": "reservoir", "x": 0, "y": 0, "head": 30},
                  {"id": "A", "type": "junction", "x": 100, "y": 0}, {"id": "B", "type": "junction", "x": 200, "y": 0}]
    p["pipes"] = [{"id": "1", "from": "R", "to": "A"}, {"id": "2", "from": "A", "to": "B"}]
    sm = analyse(p)["summary"]
    print(f"pwater {__version__}: app page OK ({len(UI)} bytes), native window library: {native}, "
          f"reportlab {Version}, engine {engine_name()}: solved OK (min pressure {sm['min_pressure']:.2f} m)")
    return 0


def main(open_browser: bool = True, port: int = 0) -> int:
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={TOKEN}"
    if sys.stdout:
        try:
            print(f"pwater {__version__} is running at {url}\nClose the app window to quit.", flush=True)
        except (OSError, ValueError):
            pass
    if not open_browser:
        threading.Thread(target=_watchdog, daemon=True).start()
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        return 0
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    if _native_window(url):
        srv.shutdown()
        return 0
    threading.Thread(target=_watchdog, daemon=True).start()
    _open_window(url)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    return 0
