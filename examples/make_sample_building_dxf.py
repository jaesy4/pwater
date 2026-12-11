"""Write sample plumbing plans of buildings, drawn in millimetres:

  examples/sample-3storey.dxf   PROPOSED 3-STOREY RESIDENTIAL BUILDING: three floor plans side by side,
                                fixtures as blocks (WC, LAV, SHOWER, KS, HB)
  examples/sample-highrise.dxf  12-storey: ground floor plan and a TYPICAL FLOOR PLAN (2ND-12TH FLOOR)
                                with fixture tags as text (WC, LAV, SH, KS)
"""
import sys
from pathlib import Path

import ezdxf

here = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent


def new():
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    for name, size in (("WC", 700), ("LAV", 500), ("SHOWER", 900), ("KS", 600), ("HB", 150)):
        blk = doc.blocks.new(name=name)
        blk.add_lwpolyline([(0, 0), (size, 0), (size, size), (0, size)], close=True)
    for layer in ("A-WALL", "P-FIXTURE", "P-WATER", "TEXT"):
        doc.layers.add(layer)
    return doc


def plan(msp, ox, oy, title, level, w=12000, h=9000):
    msp.add_lwpolyline([(ox, oy), (ox + w, oy), (ox + w, oy + h), (ox, oy + h)], close=True, dxfattribs={"layer": "A-WALL"})
    msp.add_text(title, dxfattribs={"layer": "TEXT", "height": 400}).set_placement((ox + 2000, oy - 1200))
    msp.add_text(f"FFL +{level:.2f}", dxfattribs={"layer": "TEXT", "height": 250}).set_placement((ox + 2000, oy - 1800))


def fixture(msp, name, x, y):
    msp.add_blockref(name, (x, y), dxfattribs={"layer": "P-FIXTURE"})


# --- 3-storey residence
doc = new()
msp = doc.modelspace()
msp.add_text("PROPOSED 3-STOREY RESIDENTIAL BUILDING", dxfattribs={"layer": "TEXT", "height": 600}).set_placement((0, 14000))
for k, (title, lvl) in enumerate((("GROUND FLOOR PLAN", 0.0), ("SECOND FLOOR PLAN", 3.0), ("THIRD FLOOR PLAN", 6.0))):
    ox = k * 18000
    plan(msp, ox, 0, title, lvl)
    # toilet and bath x2, kitchen on the ground floor, hose bibb outside
    for t in range(2):
        fixture(msp, "WC", ox + 1000 + t * 4000, 7500)
        fixture(msp, "LAV", ox + 2000 + t * 4000, 7500)
        fixture(msp, "SHOWER", ox + 1000 + t * 4000, 6000)
    if k == 0:
        fixture(msp, "KS", ox + 9000, 1000)
        fixture(msp, "HB", ox + 11800, 200)
    else:
        fixture(msp, "LAV", ox + 9000, 1000)
    msp.add_line((ox + 500, 500), (ox + 1500, 7000), dxfattribs={"layer": "P-WATER"})
msp.add_text("WATER SERVICE: TAP ON EXISTING WATER MAIN, MAIN PRESSURE 25 PSI",
             dxfattribs={"layer": "TEXT", "height": 250}).set_placement((0, -3000))
doc.saveas(here / "sample-3storey.dxf")

# --- 12-storey with a typical floor
doc = new()
msp = doc.modelspace()
msp.add_text("PROPOSED 12-STOREY CONDOMINIUM", dxfattribs={"layer": "TEXT", "height": 600}).set_placement((0, 14000))
msp.add_text("FLOOR TO FLOOR HEIGHT 3.20", dxfattribs={"layer": "TEXT", "height": 300}).set_placement((0, 13000))
plan(msp, 0, 0, "GROUND FLOOR PLAN", 0.0)
for t, (tag, x, y) in enumerate((("WC", 1000, 7500), ("LAV", 2000, 7500), ("WC", 5000, 7500), ("LAV", 6000, 7500),
                                  ("KS", 9000, 1000), ("HB", 11500, 300), ("HB", 300, 300))):
    msp.add_text(tag, dxfattribs={"layer": "P-FIXTURE", "height": 200}).set_placement((x, y))
plan(msp, 18000, 0, "TYPICAL FLOOR PLAN (2ND - 12TH FLOOR)", 3.2)
for u in range(4):  # four units per floor
    bx = 18000 + u * 3000
    for tag, dx, dy in (("WC", 200, 7500), ("LAV", 1000, 7500), ("SH", 200, 6500), ("KS", 1000, 1000)):
        msp.add_text(tag, dxfattribs={"layer": "P-FIXTURE", "height": 200}).set_placement((bx + dx, dy))
doc.saveas(here / "sample-highrise.dxf")
print(here / "sample-3storey.dxf", here / "sample-highrise.dxf")
