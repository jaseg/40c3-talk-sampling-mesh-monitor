# 40C3 talk slides

Slide deck for *Monitoring Security Meshes with Time-Domain Reflectometry*, built from `outline.md` with
[reveal.js](https://revealjs.com) 6.

Open `index.html` in a browser. Everything (reveal.js, fonts, animations) is vendored, so the deck works offline
straight from a checkout. Images are referenced from the repository root (`../../`), so keep this directory at
`generated/slides/`.

## Presenting

* `→` / `Space` / clicker: next, `←`: previous, `S`: speaker view, `F`: fullscreen, `Esc`: overview.
* **Equivalent-time sampling** slide: the next three presses step the animation through its stages (repeating
  signal → one sample per period → equivalent-time zoom). The fourth press goes to the next slide.
* **TDR** slides: the animation waits on the slide. The next press (or a click on the animation) starts it; the
  press after that goes to the next slide. Hover the bottom left corner of the animation for play / restart /
  speed controls. Transitions between slides are instant.
* On opening, the deck preloads all images behind a short loading screen.
* Tap or click an image to view it full screen: pinch or scroll to zoom, drag to pan, double-tap to toggle zoom,
  tap the background or press `Esc` to close.
* PDF export: open `index.html?print-pdf` in Chromium and print to PDF.

## Layout

| Path | What |
| --- | --- |
| `index.html` | All slides |
| `css/theme.css` | Dark pastel theme (colours, fonts, layouts, credit footer) |
| `js/deck.js` | reveal.js setup; starts/stops the animations with their slides |
| `img/logos/*.svg`, `tools/convert_bmftr.sh`, `tools/dark_logos.js` | BMFTR logo converted from the EPS in the repo root; dark-mode BMFTR, TU Darmstadt and Prototype Fund logos (background dropped, black turned to ink, cropped). The other logos are used straight from the repo root |
| `tools/export_pdf.js`, `export/slides-non-public-mockup.pdf` | Static PDF export (no animations, "Non-Public Mockup" watermark): the script writes one JPEG per slide, then `PIL` joins them into the PDF |
| `tools/build_standalone_anims.py`, `export/tdr-animation.html`, `export/ets-animation.html` | The two animations as self-contained single-file pages in the 40C3 style guide colours with Fira Sans / Fira Code (fonts and scripts inlined), no title or footer, step dots bottom right; Right/Space/click = next step, Left = back, F = full screen |
| `js/mesh-background.js`, `js/mesh/p14n2.js` | Animated security-mesh background of the title, chapter and Q&A slides, copied from `generated/mesh-designs/ypg-background` on branch `claude/project-thread-fuliw7` (only change: a `pixelRatio` option). Only the current slide's canvas animates; print and reduced-motion get a still frame |
| `js/anim/*.js` | The TDR and ETS animations, ported from their stand-alone pages |

| `img/` | Images derived from the repository's originals (see below) |
| `tools/port_animations.py` | Re-generates `js/anim/tdr-realtime.js`, `tdr-principle.js` and `ets.js` from the stand-alone pages |
| `tools/flatten_scans.py` | Flattens and crops the scanned figures (PAL membrane, Tektronix clip line, trimmed patent pages) |
| `tools/dark_svgs.py` | Makes dark-mode copies of the pulse generator, routing and plot SVGs (fonts embedded) |
| `tools/tdr-build.js` | Hand-edited variant of `tdr-principle.js`: the static "How to Build a TDR" diagram (FPGA, differential signals and mesh) |
| `tools/render_tdr_build.js` | Renders `tools/tdr-build.js` to `img/tdr-build.png` |
| `tools/scans.html`, `tools/bake_scans.js` | Source and renderer of the dark-mode scans in `img/dark/` |
| `tools/make_qr.py` | Generates the QR codes in `img/qr/` (needs `segno`) |
| `tools/render_svg.js` | Playwright helper used by `flatten_scans.py` to rasterise SVGs at high resolution |
| `vendor/` | reveal.js (MIT) and Inter / Space Grotesk fonts (OFL) |

## Updating the animations

The animations are maintained as stand-alone pages on the `claude/tdr-animation` and
`claude/equivalent-time-sampling` branches. To pull in a new version:

```sh
git fetch origin claude/tdr-animation claude/equivalent-time-sampling
git show origin/claude/tdr-animation:generated/tdr-animation/tdr_realtime.html  > /tmp/tdr_realtime.html
git show origin/claude/tdr-animation:generated/tdr-animation/tdr_animation.html > /tmp/tdr_animation.html
git show origin/claude/equivalent-time-sampling:generated/equivalent-time-sampling/ets_40c3.html > /tmp/ets_40c3.html
python3 generated/slides/tools/port_animations.py \
    --tdr-realtime /tmp/tdr_realtime.html --tdr-principle /tmp/tdr_animation.html \
    --ets /tmp/ets_40c3.html --out generated/slides/js/anim
```

The script recolours the animations to the deck palette, scopes them to their slide, and leaves the keyboard to
reveal.js.

`tools/tdr-build.js` is not generated: port changes to it by hand, then run
`node generated/slides/tools/render_tdr_build.js` and trim the transparent border of `img/tdr-build.png`.

## Regenerating the derived images

```sh
python3 generated/slides/tools/flatten_scans.py
python3 generated/slides/tools/dark_svgs.py
```

Scans are shown in dark mode as pre-rendered images in `img/dark/` (live SVG filters were too heavy for Safari on
iOS). Their source is `tools/scans.html`: the original scans with the `scan-dark` / `scan-dark-paper` SVG filters
(yellow marker highlights are kept as light highlights with dark text) and a thin outline. After changing a scan or
its size on the slide, update `tools/scans.html` and run `node generated/slides/tools/bake_scans.js`.

Both scripts read the originals from the repository root and write to `generated/slides/img/`. `flatten_scans.py` needs
Pillow, numpy and Node with Playwright.
