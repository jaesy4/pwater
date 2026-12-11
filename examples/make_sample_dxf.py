"""Write examples/sample-subdivision.dxf: a small subdivision water layout drawn in millimetres.

A 150 mm main from an elevated tank runs along the access road, a loop of 100 mm mains goes round
the blocks, 50 mm dead-end branches serve the cul-de-sacs. Some elevations are labelled, some not.
"""
import sys
from pathlib import Path

import ezdxf

out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("sample-subdivision.dxf"))
doc = ezdxf.new("R2010")
doc.header["$INSUNITS"] = 4  # millimetres
doc.layers.add("WATER-MAIN", color=5)
doc.layers.add("WATER-SERVICE", color=4)
doc.layers.add("ROAD", color=8)
doc.layers.add("TEXT", color=7)
msp = doc.modelspace()
mm = 1000.0


def line(pts, layer):
    msp.add_lwpolyline([(x * mm, y * mm) for x, y in pts], dxfattribs={"layer": layer})


def text(s, x, y, h=1.5):
    msp.add_text(s, dxfattribs={"layer": "TEXT", "height": h * mm}).set_placement((x * mm, y * mm))


# road outlines (ignored: not a water layer)
line([(-20, -6), (420, -6)], "ROAD")
line([(-20, 6), (420, 6)], "ROAD")
# tank feed main with a bend
line([(-60, 0), (-30, 0), (0, 0)], "WATER-MAIN")
text("ELEVATED TANK", -75, 4)
text("%%c150 HDPE", -45, 1.5)
# loop: 0,0 -> 400,0 -> 400,240 -> 0,240 -> 0,0 with cross main at x=200
line([(0, 0), (200, 0)], "WATER-MAIN")
line([(200, 0), (400, 0)], "WATER-MAIN")
line([(400, 0), (400, 120), (400, 240)], "WATER-MAIN")
line([(400, 240), (200, 240)], "WATER-MAIN")
line([(200, 240), (0, 240)], "WATER-MAIN")
line([(0, 240), (0, 0)], "WATER-MAIN")
line([(200, 0), (200, 240)], "WATER-MAIN")
for x, y in ((50, 1.5), (150, 1.5), (250, 1.5), (350, 1.5), (402, 60), (402, 180), (250, 241.5), (350, 241.5), (150, 241.5), (50, 241.5), (2, 120), (202, 60), (202, 180)):
    text("100mm PVC", x, y)
# dead-end branches (T into the middle of mains)
line([(100, 0), (100, -80)], "WATER-SERVICE")
line([(300, 240), (300, 320)], "WATER-SERVICE")
line([(400, 120), (480, 120)], "WATER-SERVICE")
line([(100, 240), (100, 300), (60, 330)], "WATER-SERVICE")
for x, y in ((101, -40), (301, 280), (440, 121.5), (101, 280)):
    text('2" PVC', x, y)
# a crossing that is NOT a connection: service line crosses the cross main without a joint
line([(150, 120), (260, 120)], "WATER-SERVICE")
line([(150, 120), (150, 60)], "WATER-SERVICE")
text("Ø50", 230, 121.5)
text("Ø50", 151, 90)
# elevations
for s, x, y in (("EL. 12.0", -62, -3), ("EL 10.5", 2, -3), ("EL 9.8", 402, -3), ("EL 14.2", 402, 243),
                ("EL 15.0", 2, 243), ("EL 8.0", 101, -83), ("EL 16.5", 301, 323)):
    text(s, x, y, 1.2)
doc.saveas(out)
print(out)
