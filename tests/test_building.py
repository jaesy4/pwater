import pytest

from pwater import building as B
from pwater import model as M


def make(n, fixtures, supply="auto", **kw):
    p = M.new_project(f"b{n}")
    b = B.new_building(n)
    for f in b["storeys"]:
        f["fixtures"] = dict(fixtures)
    b["supply"] = supply
    b.update(kw)
    p["building"] = b
    return p


FX = {"water_closet_tank": 2, "lavatory": 2, "shower": 2, "kitchen_sink": 1}


def test_hunter_curve_points():
    gpm = lambda w, fv=False: B.hunter_lps(w, fv) / B.GPM
    assert gpm(10) == pytest.approx(14.6)
    assert gpm(100) == pytest.approx(43.5)
    assert gpm(100, True) == pytest.approx(67.5)
    assert gpm(1000) == pytest.approx(208.0)
    assert gpm(15) == pytest.approx(17.5)   # between 14 and 16
    assert gpm(3, True) == pytest.approx(6.5)  # below 5 WSFU the tank curve is used


def test_fixture_units():
    b = B.new_building(1)
    assert B.wsfu_of(b, FX)[0] == 2 * 3 + 2 * 1 + 2 * 2 + 2
    b["occupancy"] = "public"
    assert B.wsfu_of(b, FX)[0] == 2 * 5 + 2 * 2 + 2 * 4 + 4
    assert B.wsfu_of(b, {"water_closet_flushometer": 1})[1] is True


@pytest.mark.parametrize("n,cat,supply,kw", [
    (2, "2-storey", "direct", {"street_pressure_psi": 40}),
    (3, "3-storey", "direct", {"street_pressure_psi": 40}),
    (4, "4-storey", "direct", {"street_pressure_psi": 50}),
    (3, "3-storey", "direct_boost", {}),           # default 20 psi main: floors that fail get a booster
    (3, "3-storey", "booster", {"supply": "booster"}),
    (4, "4-storey", "roof_tank", {"supply": "roof_tank"}),
    (12, "high-rise", "zoned", {})])
def test_supply_by_category(n, cat, supply, kw):
    p, res, _ = B.design(make(n, FX, **kw))
    d = p["building_design"]
    assert d["category"] == cat and d["supply"] == supply
    assert res["building"]["all_ok"], [r for r in res["building"]["rows"] if not r["ok"]]
    groups = [x for x in res["nodes"] if x["id"].startswith("G")]
    assert len(groups) == n
    assert all(g["p_min"] >= g["p_req"] - 1e-6 for g in groups)


def test_riser_flows_follow_hunter():
    p, res, _ = B.design(make(3, FX))
    pipes = {x["id"]: x for x in res["pipes"]}
    w = B.wsfu_of(p["building"], FX)[0]
    # the riser into the ground floor carries all three floors, the top riser one floor
    assert pipes["R0"]["flow_lps"] == pytest.approx(B.hunter_lps(3 * w), rel=1e-3)
    assert pipes["R2"]["flow_lps"] == pytest.approx(B.hunter_lps(w), rel=1e-3)


def test_highrise_gets_prv_zones():
    p, res, _ = B.design(make(25, FX))
    d = p["building_design"]
    assert p["valves"], "a 25-storey building needs pressure-reducing valves"
    assert any(z["name"] == "ZB" for z in d["zones"])
    pmax = B.kpa_to_m(552)
    assert all(x["p_max"] <= pmax + 1e-6 for x in res["nodes"] if x["id"].startswith("G"))
    assert res["building"]["all_ok"]


def test_flushometer_floor_needs_higher_pressure():
    p, res, _ = B.design(make(3, {"water_closet_flushometer": 4, "lavatory": 4}, occupancy="public"))
    g = [x for x in res["nodes"] if x["id"].startswith("G")]
    assert all(x["p_req"] == pytest.approx(B.kpa_to_m(172), abs=0.01) for x in g)
    b0 = next(q for q in p["pipes"] if q["id"] == "B0")
    assert b0["diameter_mm"] >= 25


def test_direct_supply_with_low_main_fails():
    p, res, _ = B.design(make(3, FX, supply="direct", street_pressure_m=12, direct_fallback="none"))
    assert not res["building"]["all_ok"]
    assert p["building_design"]["main_needed_m"] > 12


def test_direct_is_default_and_boosts_only_failing_floors():
    p, res, _ = B.design(make(3, FX, street_pressure_psi=25))
    d = p["building_design"]
    assert d["supply"] == "direct_boost"
    need = d["main_needed_by_floor"]
    have = 25 * B.PSI - p["building"]["meter_loss_m"]
    # floors the main can serve stay on the main; at least the top floor is boosted
    assert need["Ground floor"] < 25 * B.PSI and need["3rd floor"] > have - 1
    assert res["building"]["all_ok"]


def test_high_main_pressure_gets_prv():
    p, res, _ = B.design(make(2, FX, street_pressure_psi=100))
    assert p["valves"] and res["building"]["all_ok"]


def test_supply_hints_from_dxf_text():
    h = B.supply_hints(["WATER SERVICE CONNECTION FROM MAIN, 25 PSI"], [])
    assert h["pressure_m"] == pytest.approx(25 * B.PSI, abs=0.01)
    assert B.supply_hints(["MIN. PRESSURE 180 kPa"], [])["pressure_m"] == pytest.approx(B.kpa_to_m(180), abs=0.01)
    assert B.supply_hints(["GROUND CISTERN", "BOOSTER PUMP W/ PRESSURE TANK"], [])["supply"] == "booster"
    assert B.supply_hints(["ELEVATED WATER TANK"], [])["supply"] == "roof_tank"


def test_detect_three_storey(tmp_path):
    import subprocess, sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, str(root / "examples" / "make_sample_building_dxf.py"), str(tmp_path)], check=True,
                   capture_output=True)
    b = B.detect(tmp_path / "sample-3storey.dxf")
    assert len(b["storeys"]) == 3
    assert b["storeys"][0]["fixtures"] == {"water_closet_tank": 2, "lavatory": 2, "shower": 2, "kitchen_sink": 1,
                                           "hose_bibb": 1}
    assert b["storeys"][2]["level_m"] == 6.0
    assert b["street_pressure_m"] == pytest.approx(25 * B.PSI, abs=0.01)   # read from the note on the drawing
    assert b["supply"] == "auto"
    hr = B.detect(tmp_path / "sample-highrise.dxf")
    assert len(hr["storeys"]) == 12 and hr["floor_height_m"] == 3.2
    assert hr["storeys"][7]["fixtures"]["shower"] == 4
    from pwater import service as SV
    p = SV.import_file(tmp_path / "sample-highrise.dxf")
    assert p["building"] and B.category(len(p["building"]["storeys"])) == "high-rise"


def test_site_plan_is_not_a_building(sample_dxf):
    assert B.detect(sample_dxf) is None


def test_building_report(tmp_path):
    from pathlib import Path
    from pypdf import PdfReader
    from pwater import service as SV
    pp = M.save(make(4, FX, supply="roof_tank"), tmp_path / "b4.pwater.json")
    res = SV.run(pp)
    text = "".join(pg.extract_text() for pg in PdfReader(res["files"]["pdf"]).pages)
    assert "Revised National Plumbing Code" in text and "Riser diagrams" in text and "transfer" in text
    assert Path(res["files"]["inp"]).exists()
