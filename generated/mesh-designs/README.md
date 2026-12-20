# Isotropic security mesh as a slide design element

Exploration of using YPG/pillowbox-style isotropic mesh layouts as backgrounds and
texture in the 40C3 deck. Everything is generated; nothing outside `generated/` is
touched.

![contact sheet](out/contact_sheet.png)

## Variants

| file | idea |
|---|---|
| `d1_title_mesh_around_text` | Title slide. Full-bleed dim mesh that routes *around* the title lettering (keep-out built from the rendered text), with the deck's rainbow gradient fading in towards the lower right. Shows off "conforms to outlines" without saying it. |
| `d2_section_arclength_rainbow` | Section divider. The whole slide is one closed trace, coloured by distance along the trace. The colour is literally the TDR time axis, so this works as a visual for "one long wire". |
| `d3_content_corner_texture` | Normal content slide. Very low-contrast mesh in the lower-right corner, fading out radially; the rainbow title underline is replaced by a tiny 3-cell mesh strip. |
| `d4_lettering_mesh_fill` | "40C3" where each glyph is filled with one closed trace that follows the glyph outline (no warp, so outlines stay crisp). |
| `d5_copper_two_layer_background` | Two offset copper layers on aubergine "solder mask" around a clean text panel. Most literal / PCB-like variant. |
| `d6_questions_tdr_pulse` + `mesh_pulse.html` | Closing slide with a glowing pulse travelling along the mesh trace. The HTML version animates it with CSS `stroke-dashoffset` (40 s per loop, respects `prefers-reduced-motion`). |
| `d7_tiled_panels` + `tile_dim.svg` | Square mesh tile whose trace hugs the tile border, so tiling looks like separate mesh panels. `tile_dim.svg` can be used directly as a CSS `background-image`. |

Each variant has an `.svg` (vector, drop into the HTML deck) and a 1920×1080 `.png` preview.

## Generator

`meshgen.py` builds a closed, non-crossing trace that fills any cell mask:

1. Spanning tree on a coarse grid. Either a uniform spanning tree (Wilson's algorithm,
   very maze-like), or a minimum spanning tree with random weights biased towards a
   smooth direction field that runs parallel to the mask outline near its edges
   (`flow>0`). The biased one gives the long parallel meanders and outline-following
   rings of the YPG meshes.
2. Walk around the tree on a 2× finer grid to get one Hamiltonian cycle per mask component.
3. Relax with short-range repulsion + Laplacian smoothing to even out trace pitch.
4. Optional smooth noise warp (gradient < 1, so it can't create crossings).
5. Chaikin corner rounding, then decimation for compact SVG paths.

This is a quick stand-in for the simulated-annealing approach of the real YPG tool, tuned for looks, not for manufacturability.

`design.py` renders the variants. Run `python3 design.py [d1 d2 ...]` (needs numpy, scipy, cairosvg, Pillow). Previews use Inter Display because Space Grotesk was not available here; the real deck's font will make the keep-out shapes in d1/d2/d6 slightly different, so regenerate them with the real font installed.
