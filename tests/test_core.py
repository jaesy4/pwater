import json
import math

import pytest

from pwater import analysis as A
from pwater import model as M


def line_net(head=30.0, d2=None, pop=None, demand=None):
    p = M.new_project("line")
    p["nodes"] = [{"id": "R", "type": "reservoir", "x": 0, "y": 0, "head": head},
                  {"id": "A", "type": "junction", "x": 100, "y": 0, "elevation": 0, "demand_lps": demand},
                  {"id": "B", "type": "junction", "x": 200, "y": 0, "elevation": 0, "demand_lps": demand}]
    p["pipes"] = [{"id": "1", "from": "R", "to": "A", "diameter_mm": 100, "roughness": 130},
                  {"id": "2", "from": "A", "to": "B", "diameter_mm": d2, "roughness": 130}]
    p["demand"]["population"] = pop
    p["demand"]["peak_factor"] = 1.0
    return p


def hw(q_lps, d_mm, c, L):
    q, d = q_lps / 1000, d_mm / 1000
    return 10.67 * L * q ** 1.852 / (c ** 1.852 * d ** 4.87)


def test_engine_matches_hazen_williams():
    res = A.analyse(line_net(d2=50, demand=2.0))
    nodes = {n["id"]: n for n in res["nodes"]}
    expect_a = 30 - hw(4.0, 100, 130, 100)
    expect_b = expect_a - hw(2.0, 50, 130, 100)
    assert nodes["A"]["p_min"] == pytest.approx(expect_a, abs=0.05)
    assert nodes["B"]["p_min"] == pytest.approx(expect_b, abs=0.1)
    pipes = {x["id"]: x for x in res["pipes"]}
    assert pipes["1"]["flow_lps"] == pytest.approx(4.0, rel=1e-3)
    assert pipes["2"]["velocity"] == pytest.approx(0.002 / (math.pi * 0.025 ** 2), rel=1e-3)


def test_assumptions_are_listed():
    p = line_net(pop=1000)
    for n in p["nodes"]:
        n.pop("elevation", None)
        n["demand_lps"] = None
    p["nodes"][0]["head"] = None
    p["pipes"][1]["diameter_mm"] = None
    r = M.resolve(p)
    topics = [a["topic"] for a in r["assumptions"]]
    assert {"Elevation", "Source", "Diameter", "Demand"} <= set(topics)
    # dead-end pipe gets the branch default, total demand = pop x lpcd
    assert r["pipes"][1]["diameter_mm"] == M.DEFAULTS["branch_diameter_mm"]
    assert r["pipes"][1]["role"] == "branch"
    assert sum(n["demand_lps"] for n in r["nodes"] if n["type"] == "junction") == pytest.approx(1000 * 150 / 86400, rel=1e-4)
    assert r["totals"]["assumed_values"] >= 6


def test_pipe_from_source_is_a_main():
    p = line_net()
    p["pipes"][0]["diameter_mm"] = None
    p["nodes"] = p["nodes"][:2]
    p["pipes"] = p["pipes"][:1]
    r = M.resolve(p)
    assert r["pipes"][0]["role"] == "main"


def test_elevations_interpolated_when_some_given():
    p = line_net(demand=0.1)
    p["nodes"][1]["elevation"] = 10
    p["nodes"][2]["elevation"] = None
    p["nodes"].append({"id": "C", "type": "junction", "x": 300, "y": 0, "elevation": 20, "demand_lps": 0.1})
    p["pipes"].append({"id": "3", "from": "B", "to": "C", "diameter_mm": 50})
    r = M.resolve(p)
    b = next(n for n in r["nodes"] if n["id"] == "B")
    assert b["elevation"] == pytest.approx(15.0)
    assert "elevation" in b["assumed"]


def test_autosize_only_changes_assumed_pipes():
    p = line_net(d2=None, demand=6.0)
    p["pipes"][0]["diameter_mm"] = 150
    res0 = A.analyse(p)
    assert not res0["summary"]["all_ok"]
    p2, log = A.autosize(p)
    res = A.analyse(p2)
    assert res["summary"]["all_ok"], res["summary"]
    assert log and all(x.startswith("2:") for x in log)
    assert p2["pipes"][0]["diameter_mm"] == 150


def test_source_too_low_warning():
    p = line_net(head=5, demand=0.1)
    res = A.analyse(p)
    assert any("no pipe size" in w for w in res["warnings"])


def test_fire_flow_and_eps():
    p = line_net(d2=100, demand=0.5)
    p["demand"]["fire_flow_lps"] = 15
    p["demand"]["fire_nodes"] = ["B"]
    p["analysis"]["mode"] = "eps"
    res = A.analyse(p)
    assert res["fire"] and res["fire"][0]["residual_m"] < res["nodes"][2]["p_min"]
    assert len(res["eps"]["hours"]) == 25


def test_disconnected_part_is_an_error():
    p = line_net(demand=0.1)
    p["nodes"].append({"id": "X", "type": "junction", "x": 0, "y": 50})
    p["nodes"].append({"id": "Y", "type": "junction", "x": 10, "y": 50})
    p["pipes"].append({"id": "9", "from": "X", "to": "Y"})
    with pytest.raises(A.AnalysisError, match="not connected"):
        A.analyse(p)


def test_default_pattern_hits_factors():
    pat = M.default_pattern(2.5, 0.3)
    assert sum(pat) / 24 == pytest.approx(1.0, abs=0.01)
    assert max(pat) == pytest.approx(2.5, rel=0.05)


def test_results_are_json():
    res = A.analyse(line_net(demand=1.0))
    from pwater.service import _jsonable
    json.dumps(_jsonable(res))
