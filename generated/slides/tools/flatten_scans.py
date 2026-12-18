#!/usr/bin/env python3
"""Flatten scanned-page SVGs into PNGs for the slides.

Some scans are Inkscape SVGs with an embedded bitmap plus highlight rectangles
that use mix-blend-mode (multiply / overlay). Browsers render these
inconsistently when the SVG is used as an <img>, and the dithered scans alias
badly when scaled down with nearest-neighbour sampling. This script composites
them onto white with the blend maths done explicitly, crops them, and
downsamples with a Lanczos filter.

Run from the repository root:  python3 generated/slides/tools/flatten_scans.py
"""
import base64, html, io, os, re, subprocess, tempfile
import numpy as np
from PIL import Image

OUT = "generated/slides/img/"


def embedded_png(svg):
    m = re.search(r'xlink:href="data:image/png;base64,([^"]+)"', svg)
    data = re.sub(r"\s", "", html.unescape(m.group(1)))
    return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGBA")


def on_white(im):
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    return np.asarray(bg.convert("RGB")).astype(float) / 255


def overlay(b, c):
    return np.where(b < 0.5, 2 * b * c, 1 - 2 * (1 - b) * (1 - c))


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255).round().astype("uint8")).save(OUT + name)


def pal_membrane():
    svg = open("pal-membrane.svg").read()
    im = embedded_png(svg)
    W, H = 939, 1350                     # SVG user units
    a = on_white(im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im)
    # Highlight: multiply yellow, then overlay black, then overlay white (as in the SVG)
    x0, y0 = round(520.88751 - 210.09706), round(574.13483 - 50.314506)
    w, h = round(190.71918), round(87.370461)
    r = a[y0:y0 + h, x0:x0 + w] * np.array([1.0, 1.0, 0.0])
    a[y0:y0 + h, x0:x0 + w] = overlay(overlay(r, 0.0), 1.0)
    save(a, "pal-membrane.png")


def pal_membrane_figure():
    """Only the figure, so it can be shown large."""
    im = Image.open(OUT + "pal-membrane.png")
    im.crop((0, 40, 939, 670)).save(OUT + "pal-membrane-figure.png")


def tek_clip_line():
    """Strobe pulse generator detail. The SVG is rendered by Chromium at the
    scan's native resolution (smooth image scaling), then cropped and
    downsampled with Lanczos so the dithered scan doesn't alias."""
    native_w = 3720                      # width of the embedded scan, px
    with tempfile.TemporaryDirectory() as d:
        png = os.path.join(d, "tek.png")
        subprocess.run(["node", os.path.join(os.path.dirname(__file__), "render_svg.js"),
                        "tek-clip-line.svg", png, str(native_w), "white"], check=True)
        im = Image.open(png).convert("RGB")
    k = native_w / 595.2                 # px per SVG unit
    crop = im.crop((int(15 * k), int(250 * k), int(500 * k), int(460 * k)))
    w = 2400
    crop.resize((w, round(crop.height * w / crop.width)), Image.LANCZOS).save(OUT + "tek-clip-line-strobe.png")


def trim_page(name, pad=40, threshold=200):
    """Crop a scanned drawing page to its ink, so the drawing can be shown large."""
    im = Image.open(name).convert("L")
    a = np.asarray(im)
    ys, xs = np.where(a < threshold)
    # ignore isolated specks: use the 0.2 / 99.8 percentiles of ink positions
    x0, x1 = np.percentile(xs, [0.2, 99.8]).astype(int)
    y0, y1 = np.percentile(ys, [0.2, 99.8]).astype(int)
    box = (max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))
    Image.open(name).convert("RGB").crop(box).save(OUT + name.replace(".png", "-trim.png"))


if __name__ == "__main__":
    pal_membrane()
    pal_membrane_figure()
    tek_clip_line()
    for page in ("US112705-drawings-page-1.png", "US3610808-drawings-page-4.png", "US3772674-drawings-page-3.png"):
        trim_page(page)
