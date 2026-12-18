# Drilled tamper-mesh renders

Photoreal Cycles renders of a drill hole through a Kimesh-style tamper mesh
(two interleaved traces, 150 µm wide, 150 µm gaps, 35 µm copper) on a 0.4 mm FR-4 board
with green LPI solder mask.

| Case | Mesh | Hole |
|---|---|---|
| `single300` | top side only | 300 µm, centred in the gap between the two traces (both traces cut to half width) |
| `double200` | both sides, bottom mesh offset by half a pitch (150 µm) | 200 µm, centred on the edge of a top-side trace (50 µm bridge left) |

Views: `top` (entry side), `section` (cut through the hole centre), `bottom` (exit side, double case).

Modelled: 3 plies of 2116-style glass cloth in translucent ochre epoxy (volume shader, filament
ends and streaks on cut faces), levelled solder mask with surface-tension rounding over the traces,
matte mask surface, ragged hole walls and a chipped, chamfered mask rim at drill entry and exit.

## Files
- `copper_etch.py` – etched-copper height field: trapezoidal flank, ragged foot, bites/spurs, nodular foil underside, drill burr
- `mesh_geom.py` – Kimesh-style layout (random DFS tree, offset contours, small outer-corner chamfers)
- `scene3.py` – Blender scene and render: `python3 scene3.py <case> <view> <out.png> [samples] [res_x]`
- `render_all.sh` – renders the four images (top and section for each case) into `renders/`

Needs `pip install bpy mapbox_earcut triangle shapely scipy` (tested with bpy 5.3.1, CPU).
