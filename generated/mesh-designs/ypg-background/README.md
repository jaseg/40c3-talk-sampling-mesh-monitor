# Animated YPG mesh slide background

This continues design 6 (the "Questions?" slide) from `../README.md`, reworked from Jan's feedback:

* It uses real yanartas-pillowbox isotropic meshes (the `sfc` space-filling-curve algorithm from
  `yasec-de/yanartas-pillowbox-generator`). They are precomputed into `meshes/*.js`.
* It has a single layer, with trace:space 1:3 (the stroke width is pitch / 4).
* There is no warp and there are no keep-outs. Content sits on top and relies on contrast.
* 128 muted pulses chase along the traces, coloured by a slide-wide gradient overlay in the deck's
  accent palette (hue follows x/y position), each fading out symmetrically on both sides. The traces,
  joined end to end, form one long track. The pulses start evenly spaced along it, the whole set
  shifted by a random phase and each pulse by a small random jitter (taken modulo the track's
  length). They all move at the same speed, so the even spacing holds.

Open `index.html` in a browser. Query parameters:

* `?mesh=p14n2` (default), `p14n4`, `p10n2` or `p10n4`. The name gives the pitch in slide px
  (10 or 14 px at 1920x1080) and the number of traces per ribbon (2 or 4).
* `&pulses=128` sets the number of simultaneous pulses.
* `&demo=0` hides the demo text.
* `&still=1` draws one still frame instead of animating.

To use it in the deck, include one `meshes/<name>.js` file and `mesh-background.js`, put a
full-slide `<canvas>` behind the content, and call `meshBackground(canvas, MESHES.p14n2, {...})`.
The options (colours, alpha, speed, trail length, lifetime) are listed at the top of
`mesh-background.js`. The canvas covers its box like CSS `background-size: cover`; the demo page puts it in a fixed 16:9
slide stage, letterboxed into the window. Pass `still: true` (or `?still=1`) for a single still frame.

To regenerate the meshes (seeds are fixed, so the output is reproducible), run this from a
pillowbox-generator checkout after `uv sync`:

    uv run python /path/to/precompute.py /path/to/meshes

All four meshes take about 25 s together.

`standalone.html` is the same page with the default mesh and script inlined into one file, for viewers that cannot load the separate script files.

`preview_p14n2.mp4` is a 10 s capture of the earlier version, which had 4 randomly placed pulses.
