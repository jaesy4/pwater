# pwater

Offline water distribution network analysis on the **EPANET 2.2** engine (the U.S. EPA's open-source
solver, run through WNTR). Bring in a plan, and pwater builds the network, fills every value the plan does
not give with a sensible default, flags it as **assumed**, runs EPANET and writes a PDF report that lists
each assumption. Everything runs on your computer with no internet.

> **Preliminary analysis, for review by a licensed sanitary or civil engineer.** With assumed elevations,
> source head or demands, the pressures are indicative only. Replace assumed values as real ones come in.

## Direct from the water main (version 0.3)

For 2-, 3- and 4-storey buildings the default supply is now a **tap on the water main**, with no cistern or
pump. Enter the main pressure at the tap in psi (`building.street_pressure_psi`; assumed 20 psi and flagged
when not given). pwater then works out the main pressure each floor needs: meter and corporation stop
loss (2 m default) + floor height + outlet height + pipe friction at Hunter peak flow + 103 kPa at the
fixture (172 kPa at flushometers).

- Floors the main can serve stay on the main.
- Floors it cannot reach get a **ground cistern and booster pump**. Only those floors are boosted, and the
  pump is sized for them. Set `building.direct_fallback=none` to have no booster: those floors are then
  reported as failing, with the pressure they would need.
- A main above 552 kPa (80 psi) gets a pressure-reducing valve after the meter.
- The report and the app show "Main pressure needed per floor" and which floors are fed by the main or the booster.

**What the DXF can set.** A note such as `MAIN PRESSURE 25 PSI`, `WATER SUPPLY 180 KPA` or `PRESSURE 2.0 BAR`
sets the main pressure. `ROOF TANK`, `ELEVATED WATER TANK` or `OVERHEAD TANK`
selects a roof tank. `CISTERN`, `BOOSTER`, `PUMP` or `HYDROPNEUMATIC` selects cistern + booster. If no such
text is found, the building is fed directly from the main. The import notes say what was read. Choosing a
supply system in the app or with `--supply` always overrides the drawing.

```
pwater building house.pwater.json --storeys 3 --fixtures water_closet_tank=2,lavatory=2,shower=2,kitchen_sink=1 --main-psi 25 --run
pwater building house.pwater.json --storeys 3 --main-psi 25 --no-booster --run     # direct only, report what fails
pwater building house.pwater.json --storeys 4 --supply booster --run               # cistern + booster for every floor
```

## Building plumbing (version 0.2)

Cold water supply for **2-storey, 3-storey, 4-storey and high-rise** buildings, designed with the
**Revised National Plumbing Code of the Philippines** (RNPCP, Chapter 6 Water Supply and Distribution,
which follows the Uniform Plumbing Code).

| Step | Implementation |
|---|---|
| Recognised from the DXF | Floor plan titles (`GROUND FLOOR PLAN`, `2ND FLOOR PLAN`, `TYPICAL FLOOR PLAN (5TH-12TH FLOOR)`) give the storeys; `n-STOREY` in a title also counts. Fixture blocks or tags (`WC`, `LAV`, `SH`/`SHOWER`, `KS`, `UR`, `HB`, `BT`, `LT`, flushometer `FV`) are counted on the floor whose plan they sit in. `FFL +3.00` near a title gives the level, `FLOOR TO FLOOR HEIGHT 3.20` the floor height. A site plan without these is read as a network as before. |
| Building type | 1–2 storeys: 2-storey; 3; 4; 5 storeys or 15 m and up: high-rise. |
| Supply system (auto, or set) | 2- to 4-storey: direct from the main, with a booster for the floors it cannot reach (see version 0.3); or as the DXF shows. Options: ground cistern + booster pump (upfeed); cistern + transfer pump + roof tank on a stand (up to 6 m), with a booster for floors the tank cannot serve by gravity. High-rise: roof tank, gravity zones split by pressure-reducing valves so no fixture sees more than 552 kPa (80 psi) static, booster for the top floors. |
| Demand | Water supply fixture units per floor (RNPCP Table 6-5, private or public); peak flow of every riser segment from the fixture units beyond it by Hunter's curve (flush-tank or flush-valve curve). |
| Sizing | Pipes for the velocity limit (2.4 m/s default) then for pressure; fixture branches never below 15 mm, 20 mm (flushometer urinal), 25 mm (flushometer WC); building supply at least 20 mm. Booster pump head so the worst floor gets 103 kPa (15 psi), or the flushometer minimum; transfer pump to fill the roof tank; cistern and roof tank volumes for 1 day of storage. |
| Checks | Flowing pressure at every floor, static pressure, velocity, branch and supply sizes, storage, PRV settings, in a code-check table in the report; values not confirmed against the RNPCP text are marked **verify**. |

```
pwater import building.dxf --run                         # recognised as a building by itself
pwater import building.dxf --as building --run           # force building mode
pwater building house.pwater.json --storeys 3 --fixtures water_closet_tank=2,lavatory=2,shower=2,kitchen_sink=1 --run
pwater set house.pwater.json --set building.supply=roof_tank --set building.storeys.0.fixtures.hose_bibb=2
pwater fixtures                                          # fixture types and their fixture units
```

In the app: **New → Building plumbing**, or **Import DXF** (a building plan is recognised and offered as one).
Edit the storeys and fixtures under **Project**, then **Design & run**.

Not designed: hot water, fire protection (sprinklers, standpipes), sanitary drainage and vents.

## What version 0.1 does (site networks)

| Step | Implementation |
|---|---|
| CAD plan (DXF) | Lines and polylines on the water layers become pipes; line ends and tees become junctions; crossings without a joint stay unconnected; bends stay pipe vertices. Diameter labels (`100mm`, `Ø100`, `%%c150`, `2"`, `DN100`), elevation labels (`EL 12.5`, `RL`, `GL`) and source labels (`RESERVOIR`, `TANK`, `DEEPWELL`, `PUMP`) are read. Z of 3D lines gives elevations. Units from `$INSUNITS`. Small parts that do not connect are left out (and listed). |
| PDF or image plan | Shown behind the drawing in the app. **Set scale** with two clicks on a known distance, then click along the pipes with **Pipe** (click a pipe to tee into it). Lengths come from the scale. |
| EPANET .inp | Open an existing model, analyse it with the same checks; every project also exports a `.inp` for EPANET 2.2 desktop. |
| Assumptions | Elevation (interpolated from the elevations that are given, else a flat site), source head, tank size, levels and floor height, main and branch diameters (a pipe to a dead end is a branch), Hazen-Williams C, demand from population (or connections x persons) x L/person/day (+ non-revenue water), spread by pipe length served. Each one is listed with the nodes or pipes it covers. |
| Runs | Peak hour (avg x peak factor): lowest pressures, highest velocity and head loss. Night (avg x night factor): highest pressures. Fire flow at chosen nodes on maximum day (optional). 24-hour extended period with a demand pattern, tank levels (optional). |
| Checks | Minimum and maximum pressure, maximum velocity, maximum head loss per km, fire residual pressure (all editable). Low velocity is noted. Warns when the source is too low for any pipe size to help, and when a tank runs dry in the 24-hour run. |
| Auto-size | Steps up pipe diameters through standard sizes (25 to 800 mm) until the checks pass. Only pipes whose size was not given are changed. |
| Outputs | PDF report (status, summary, assumptions, pressure and diameter plans, 24-hour charts, junction and pipe tables with assumed cells shaded, method), `.inp`, results JSON, junction and pipe CSVs. |

Not yet: valves (PRV/PSV/FCV; imported valves become short open pipes), water quality and chlorine decay,
pressure-driven demand, reading scanned plans automatically. Pumps use one duty point (flow, head).

## Windows .exe

Every push to `main` builds two programs on GitHub Actions (`.github/workflows/build-windows.yml`).
Open the repository's **Actions** tab, pick the latest "Build Windows exe" run and download the
`pwater-windows-0.3.0` artifact. Keep both files together, for example in `C:\pwater`:

* `pwater-app.exe`: double-click it. The app opens in its own window (WebView2, built into Windows 10 and 11).
* `pwater.exe`: the command line. Double-clicking it also opens the app.

Projects live in `Documents\pwater-projects`, one folder per project.

## Using the app

1. **Import DXF**, **Trace PDF / image** or **Open EPANET .inp** (or **New** to draw from scratch).
2. **Project** tab: population or service connections, L/person/day, peak factor; the defaults for values
   not given; the criteria; peak only or with the 24-hour run.
3. Click a node or pipe to give it real values. An empty box means *not given*: the default shows in orange.
4. **Run analysis**. **Results** shows the status, the assumptions and the tables; the plan is coloured by
   pressure. **Auto-size pipes** if pipes fail. **Report PDF** opens the report.

## Command line

```
pwater layers plan.dxf                                   # the layers and which are used
pwater import plan.dxf --set demand.population=1200 --run
pwater import plan.dxf -o site/site.pwater.json --layers WATER-MAIN,WATER-SERVICE --units mm
pwater set site/site.pwater.json --set nodes.J1.type=reservoir --set nodes.J1.head=45 --set pipes.P3.diameter_mm=150
pwater run site/site.pwater.json --auto-size --prepared-by "Engr. J. Cruz"
pwater export-inp site/site.pwater.json --scenario eps
pwater import model.inp --run
pwater app
```

`python examples/make_sample_dxf.py` writes `examples/sample-subdivision.dxf`, a small subdivision drawn in mm;
`python examples/make_sample_building_dxf.py` writes `sample-3storey.dxf` and `sample-highrise.dxf`.

## Install from source

```
pip install -e ".[dev,app]"
pytest -q
```
