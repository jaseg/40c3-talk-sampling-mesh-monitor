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
* **TDR** slides: the animation restarts every time you enter the slide. Hover the bottom left corner of the
  animation for pause / restart / speed controls.
* PDF export: open `index.html?print-pdf` in Chromium and print to PDF.

## Layout

| Path | What |
| --- | --- |
| `index.html` | All slides |
| `css/theme.css` | Dark pastel theme (colours, fonts, layouts, credit footer) |
| `js/deck.js` | reveal.js setup; starts/stops the animations with their slides |
| `js/anim/*.js` | The TDR and ETS animations, ported from their stand-alone pages |
| `tools/port_animations.py` | Re-generates `js/anim/*.js` from the stand-alone pages |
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
