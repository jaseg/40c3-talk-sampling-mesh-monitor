#!/usr/bin/env python3
"""Dark-mode copies of the light diagrams and plots used on the slides.

* Diagrams (Inkscape): black lines and labels become light, white boxes take
  the box colour of tdr_routing_dark.svg, pastel fills become dark tints.
  Inter is embedded, since an SVG used as an <img> can't load web fonts.
* Plots (Matplotlib): transparent background, light axes and labels, data
  colours from the deck palette.

Run from the repository root:  python3 generated/slides/tools/dark_svgs.py
"""
import base64
import re

OUT = "generated/slides/img/"
FONTS = "generated/slides/vendor/fonts/"

INK = "#e8e6e3"        # line / label colour of tdr_routing_dark.svg
BOX = "#1f2329"        # box fill of tdr_routing_dark.svg
SOFT = "#c9c0d8"       # deck --ink-soft
GRID = "#3a3150"       # deck --line
PINK, PEACH, SKY = "#f5a9c8", "#f9c3a0", "#9fd3f5"


def font_css():
    faces = []
    for weight in (400, 600):
        for subset in ("latin", "greek"):
            data = base64.b64encode(open(f"{FONTS}inter-{subset}-{weight}-normal.woff2", "rb").read()).decode()
            faces.append(f"@font-face{{font-family:Inter;font-weight:{weight};"
                         f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "".join(faces)


def embed_fonts(s):
    s = re.sub(r"font-family:(?:'Inter 24pt'|'Source Sans Pro'|Inter)", "font-family:Inter", s)
    s = re.sub(r"-inkscape-font-specification:[^;\"]*;?", "", s)
    return re.sub(r"(<svg\b[^>]*>)", lambda m: m.group(1) + f"<style>{font_css()}</style>", s, count=1)


def recolor(s, mapping):
    for a, b in mapping.items():
        s = re.sub(a, b, s, flags=re.I)
    return s


def pulse_gen():
    s = open("pulse_gen_discrete.svg").read()
    s = recolor(s, {
        r"stroke:#000000": f"stroke:{INK}",
        r"stop-color:#000000": f"stop-color:{INK}",
        r"stroke:#1a1612": f"stroke:{INK}",
        r"fill:#ffffff": f"fill:{BOX}",
        r"stroke:#f9f9f9": f"stroke:{BOX}",
        r"stroke:#0000ff": f"stroke:{SKY}",
        r"stroke:#cccccc": "stroke:#5b5070",
        r"stroke:#999999": "stroke:#8e84a3",
        r"fill:#fff6d5": "fill:#3a3424",     # butter tint
        r"fill:#ffd5d5": "fill:#3d2630",     # pink tint
        r"fill:#e3d7f4": "fill:#2e2740",     # lavender tint
    })
    # Labels have no fill of their own: give the root the light ink, as tdr_routing_dark.svg does
    s = re.sub(r"<svg\b", f'<svg style="fill:{INK}"', s, count=1)
    open(OUT + "pulse_gen_discrete_dark.svg", "w").write(embed_fonts(s))


def routing():
    s = open("tdr_routing_dark.svg").read()
    open(OUT + "tdr_routing_dark.svg", "w").write(embed_fonts(s))


def plot(name, extra):
    s = open(name).read()
    m = dict(extra)  # specific recolourings first, before the generic black/grey ones
    m.update({
        r"fill: ?#ffffff": "fill: none",
        r"stroke: ?#000000": f"stroke: {SOFT}",
        r"stroke: ?#b0b0b0": f"stroke: {GRID}",
    })
    s = recolor(s, m)
    # Glyphs (tick labels, axis labels) inherit their fill from the root
    s = re.sub(r"<svg\b", f'<svg fill="{SOFT}"', s, count=1)
    open(OUT + name.replace(".svg", "_dark.svg"), "w").write(s)


if __name__ == "__main__":
    pulse_gen()
    routing()
    plot("full_plot_term.svg", {
        r"(stroke|fill): ?#005c94": rf"\1: {SKY}",
        r"(stroke|fill): ?#ff6600": rf"\1: {PEACH}",
        r"(stroke|fill): ?#b50000": rf"\1: {PINK}",
    })
    # Before attack (black) in sky, after attack (red) in pink, both more opaque on the dark background
    plot("fig_drill_mod_shape_new.svg", {
        r"stroke: ?#000000; stroke-opacity: ?0\.3": f"stroke: {SKY}; stroke-opacity: 0.6",
        r"stroke: ?#ff0000; stroke-opacity: ?0\.3": f"stroke: {PINK}; stroke-opacity: 0.6",
        r"(stroke|fill): ?#ff0000": rf"\1: {PINK}",
    })
