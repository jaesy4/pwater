import json
import threading
import urllib.request
from pathlib import Path

import pytest

from pwater import analysis as A
from pwater import model as M


def test_dxf_import(sample_dxf):
    from pwater.dxfimport import import_dxf, parse_diameter, scan
    info = scan(sample_dxf)
    assert set(info["suggested"]) == {"WATER-MAIN", "WATER-SERVICE"}
    p = import_dxf(sample_dxf, "sub")
    j = [n for n in p["nodes"] if n["type"] == "junction"]
    assert len(j) == 14 and len(p["pipes"]) == 16
    # the 150 mm tank main, read from "%%c150"
    tank = next(n for n in p["nodes"] if n["type"] == "tank")
    feed = next(q for q in p["pipes"] if tank["id"] in (q["from"], q["to"]))
    assert feed["diameter_mm"] == 150
    assert sorted(q["diameter_mm"] for q in p["pipes"]).count(50) == 4
    # lengths in metres from a millimetre drawing
    assert M.pipe_geom_length(p, feed) == pytest.approx(60.0)
    # the crossing service line is not joined, and is left out
    assert any("left out" in n for n in p["source"]["notes"])
    assert tank["elevation"] == 12.0
    assert parse_diameter('4" GI') == 100 and parse_diameter("DN200") == 200 and parse_diameter("1 1/2\"") == 40


def test_dxf_to_report(sample_dxf, tmp_path):
    from pwater import service as SV
    from pwater.dxfimport import import_dxf
    p = import_dxf(sample_dxf, "sub")
    p["demand"]["population"] = 1200
    pp = M.save(p, tmp_path / "sub.pwater.json")
    res = SV.run(pp)
    assert res["summary"]["all_ok"]
    for k in ("pdf", "inp", "results", "nodes_csv", "pipes_csv"):
        assert Path(res["files"][k]).exists()
    from pypdf import PdfReader
    text = "".join(pg.extract_text() for pg in PdfReader(res["files"]["pdf"]).pages)
    assert "Assumptions" in text and "Hazen-Williams C not given" in text and "EPANET" in text


def test_inp_round_trip(tmp_path):
    from pwater.inpio import export_inp, import_inp
    p = M.new_project("rt")
    p["nodes"] = [{"id": "R", "type": "reservoir", "x": 0, "y": 0, "head": 40},
                  {"id": "A", "type": "junction", "x": 100, "y": 0, "elevation": 5, "demand_lps": 1.5},
                  {"id": "T", "type": "tank", "x": 200, "y": 0, "elevation": 8, "staging_m": 0}]
    p["pipes"] = [{"id": "1", "from": "R", "to": "A", "diameter_mm": 100},
                  {"id": "2", "from": "A", "to": "T", "diameter_mm": 75, "vertices": [[150, 20]]}]
    p["demand"]["peak_factor"] = 1.0
    f = export_inp(p, tmp_path / "rt.inp")
    q = import_inp(f)
    a, b = A.analyse(p), A.analyse(q)
    assert a["summary"]["min_pressure"] == pytest.approx(b["summary"]["min_pressure"], abs=0.01)
    assert q["pipes"][1]["vertices"] == [[150.0, 20.0]]


def test_cli(sample_dxf, tmp_path, capsys):
    from pwater.cli import main
    pp = tmp_path / "c.pwater.json"
    assert main(["import", str(sample_dxf), "-o", str(pp), "--set", "demand.population=1500"]) == 0
    assert main(["set", str(pp), "--set", "defaults.roughness_C=120"]) == 0
    assert main(["run", str(pp), "--no-pdf"]) == 0
    out = capsys.readouterr().out
    assert "taken as 120" in out
    assert main(["export-inp", str(pp), "-o", str(tmp_path / "x.inp")]) == 0


def test_app_server(tmp_path):
    from http.server import ThreadingHTTPServer
    from pwater.app import server as AS
    srv = ThreadingHTTPServer(("127.0.0.1", 0), AS.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(base + "/")
    assert e.value.code == 403
    html = urllib.request.urlopen(base + "/?t=" + AS.TOKEN).read().decode()
    assert "<canvas" in html and AS.TOKEN in html

    def post(path, body):
        req = urllib.request.Request(base + path + "?t=" + AS.TOKEN, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req).read())

    v = post("/api/new", {"name": "App test"})
    p = v["project"]
    p["nodes"] = [{"id": "R1", "type": "reservoir", "x": 0, "y": 0, "head": None},
                  {"id": "J1", "type": "junction", "x": 50, "y": 0}]
    p["pipes"] = [{"id": "P1", "from": "R1", "to": "J1"}]
    p["demand"]["population"] = 100
    v = post("/api/run", {"path": v["path"], "project": p})
    assert v["results"]["summary"]["all_ok"] and v["pdf"]
    lst = json.loads(urllib.request.urlopen(base + "/api/projects?t=" + AS.TOKEN).read())
    assert lst["projects"][0]["ok"] is True
    srv.shutdown()


def test_backdrop_from_pdf(tmp_path):
    import base64
    from reportlab.pdfgen import canvas
    from pwater.app import server as AS
    from pwater import service as SV
    pdf = tmp_path / "plan.pdf"
    c = canvas.Canvas(str(pdf))
    c.line(10, 10, 200, 200)
    c.save()
    pp = SV.project_path_for("Trace")
    M.save(M.new_project("Trace"), pp)
    v = AS._backdrop({"path": str(pp), "filename": "plan.pdf",
                      "data": "data:application/pdf;base64," + base64.b64encode(pdf.read_bytes()).decode()})
    b = v["project"]["backdrop"]
    assert b["w"] > 1000 and (pp.parent / b["file"]).exists()
