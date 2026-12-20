"""Slide design explorations using isotropic security-mesh layouts.

Run: python3 design.py [name ...]   -> out/<name>.svg and out/<name>.png
"""
import sys, os, io
import numpy as np
import cairosvg
from PIL import Image
from scipy import ndimage
import meshgen as mg

W, H = 1920, 1080
BG = '#15111d'
FG = '#f1ecf8'
MUTED = '#a59cb5'
FONT = "'Inter Display', 'Space Grotesk', sans-serif"
PALETTE = ['#f6abc5', '#f9c5a0', '#f3e3a4', '#a8e5d2', '#a2d1f5', '#babaf5']
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')


def hex2rgb(h):
    return np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float)


def pal(t, stops=PALETTE, cyclic=True):
    cols = [hex2rgb(c) for c in stops] + ([hex2rgb(stops[0])] if cyclic else [])
    t = (t % 1.0) if cyclic else min(max(t, 0), 1)
    x = t * (len(cols) - 1)
    i = min(int(x), len(cols) - 2)
    c = cols[i] * (1 - (x - i)) + cols[i+1] * (x - i)
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in c)


def grad_defs(gid, x1=0, y1=0, x2=1, y2=0, stops=PALETTE, units='objectBoundingBox'):
    s = ''.join(f'<stop offset="{i/(len(stops)-1):.3f}" stop-color="{c}"/>' for i, c in enumerate(stops))
    return f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" gradientUnits="{units}">{s}</linearGradient>'


def svg_doc(body, defs=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{defs}</defs><rect width="{W}" height="{H}" fill="{BG}"/>{body}</svg>')


def raster(svg, scale=1.0):
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=int(W*scale), output_height=int(H*scale))
    return Image.open(io.BytesIO(png)).convert('RGBA')


def ink_mask(svg_fragment, defs=''):
    """Full-res bool mask of everything drawn by an SVG fragment (on transparent)."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><defs>{defs}</defs>'
           f'{svg_fragment}</svg>')
    a = np.asarray(raster(svg))[:, :, 3]
    return a > 8


def to_cells(free_full, cell, margin=0):
    """Coarse cell mask: a cell is usable when its whole footprint (grown by
    margin px) is free. free_full is a full-res bool array."""
    blocked = ~free_full
    if margin:
        blocked = ndimage.binary_dilation(blocked, iterations=margin)
    h, w = H // cell, W // cell
    b = blocked[:h*cell, :w*cell].reshape(h, cell, w, cell).any(axis=(1, 3))
    return ~b


def keep_largest(mask):
    lab, n = ndimage.label(mask)
    if n <= 1:
        return mask
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    return lab == (1 + np.argmax(sizes))


def arc_segments(cycles, scale, nseg=500, stroke=2.0, phase=0.0, stops=PALETTE, opacity=1.0,
                 offset=(0, 0)):
    """Draw closed traces as many short paths coloured by position along the
    trace: the colour is the TDR time axis."""
    out = []
    total = sum(len(c) for c in cycles)
    done = 0
    for c in cycles:
        n = max(4, int(nseg * len(c) / total))
        idx = np.linspace(0, len(c), n + 1).astype(int)
        for k in range(n):
            seg = c[np.arange(idx[k], idx[k+1] + 1) % len(c)] * scale + np.asarray(offset)
            t = phase + (done + idx[k]) / total
            d = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in seg)
            out.append(f'<path d="{d}" stroke="{pal(t, stops)}"/>')
        done += len(c)
    return (f'<g fill="none" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" '
            f'opacity="{opacity}">' + ''.join(out) + '</g>')


def title_block(title_lines, x, y, size, sub=None, accent=True, weight=600, spans=None):
    lh = size * 1.08
    t = ''
    for i, line in enumerate(title_lines):
        t += f'<text x="{x}" y="{y + i*lh:.0f}" font-family="{FONT}" font-weight="{weight}" font-size="{size}" fill="{FG}">{line}</text>'
    yy = y + (len(title_lines) - 1) * lh
    if sub:
        yy += size * 0.75
        t += f'<text x="{x}" y="{yy:.0f}" font-family="{FONT}" font-size="{size*0.36:.0f}" fill="{MUTED}">{sub}</text>'
    return t, yy


def save(name, svg, note=''):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + '.svg'), 'w') as f:
        f.write(svg)
    raster(svg).convert('RGB').save(os.path.join(OUT, name + '.png'))
    print('wrote', name, note)


# --------------------------------------------------------------------------
# 1. Title slide: full-bleed mesh that routes around the title lettering
def d1_title():
    cell = 18
    text = (f'<text x="120" y="300" font-family="{FONT}" font-weight="700" font-size="104" fill="#fff">Monitoring Security Meshes</text>'
            f'<text x="120" y="412" font-family="{FONT}" font-weight="700" font-size="104" fill="#fff">with Time-Domain Reflectometry</text>'
            f'<text x="122" y="500" font-family="{FONT}" font-size="38" fill="#fff">Cheap, open, picosecond-scale tamper detection</text>'
            f'<text x="122" y="640" font-family="{FONT}" font-weight="600" font-size="30" fill="#fff">jaseg · 40C3</text>')
    free = ~ink_mask(text)
    cells = keep_largest(to_cells(free, cell, margin=6))
    cyc = mg.generate(cells, seed=11, flow=1.0, edge_width=1.5, warp_amp=0.25, warp_sigma=9)
    d = mg.svg_path(cyc, cell / 2)
    defs = grad_defs('rb', 0, 1, 1, 0) + \
        '<radialGradient id="fade" cx="0.85" cy="0.9" r="0.9"><stop offset="0" stop-color="#fff" stop-opacity="1"/>' \
        '<stop offset="1" stop-color="#fff" stop-opacity="0.15"/></radialGradient>' \
        f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>'
    body = (f'<path d="{d}" fill="none" stroke="#2c2439" stroke-width="2"/>'
            f'<path d="{d}" fill="none" stroke="url(#rb)" stroke-width="2" mask="url(#m)" opacity="0.6"/>')
    body += text.replace('fill="#fff"', f'fill="{FG}"', 2).replace('font-size="38" fill="#fff"', f'font-size="38" fill="{MUTED}"').replace('fill="#fff"', f'fill="{FG}"')
    # recolour "Security Meshes" with gradient like the existing deck
    body = body.replace('>Monitoring Security Meshes<', '>Monitoring <tspan fill="url(#rbt)">Security Meshes</tspan><')
    defs += grad_defs('rbt', 0, 0, 1, 0)
    save('d1_title_mesh_around_text', svg_doc(body, defs), '(mesh conforms to title lettering)')


# --------------------------------------------------------------------------
# 2. Section divider: one trace coloured by arc length (= TDR time axis)
def d2_section():
    cell = 30
    text = (f'<text x="120" y="880" font-family="{FONT}" font-weight="600" font-size="30" letter-spacing="5" fill="#fff">PART 2</text>'
            f'<text x="116" y="980" font-family="{FONT}" font-weight="700" font-size="112" fill="#fff">Time-Domain Reflectometry</text>')
    free = ~ink_mask(text)
    cells = keep_largest(to_cells(free, cell, margin=26))
    cyc = mg.generate(cells, seed=5, flow=1.2, edge_width=1.5, warp_amp=0.3, warp_sigma=8)
    body = arc_segments(cyc, cell / 2, nseg=700, stroke=3.0, opacity=0.9)
    body += text.replace('fill="#fff">PART 2', f'fill="{MUTED}">PART 2').replace('fill="#fff"', f'fill="{FG}"')
    save('d2_section_arclength_rainbow', svg_doc(body), '(colour = distance along the single trace)')


# --------------------------------------------------------------------------
# 3. Content slide: subtle mesh texture in a corner, fading out, plus a mesh
#    strip replacing the gradient title underline
def d3_content():
    cell = 22
    # corner region: lower right triangle-ish blob, kept clear of the text column
    yy, xx = np.mgrid[0:H, 0:W]
    region = ((xx - W) ** 2 / 1300**2 + (yy - H) ** 2 / 900**2) < 1
    cells = keep_largest(to_cells(region, cell))
    cyc = mg.generate(cells, seed=21, flow=1.0, edge_width=1.5, warp_amp=0.3)
    d = mg.svg_path(cyc, cell / 2)
    defs = ('<radialGradient id="fade" cx="1" cy="1" r="1.0"><stop offset="0.2" stop-color="#fff" stop-opacity="1"/>'
            '<stop offset="0.95" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>'
            + grad_defs('rb', 0, 0, 1, 0) + grad_defs('rbs', 120, 0, 312, 0, units='userSpaceOnUse'))
    body = f'<g mask="url(#m)"><path d="{d}" fill="none" stroke="#3a3048" stroke-width="2.2"/></g>'
    # mesh strip underline: 3 coarse cells tall, 180 px wide
    sc = 8
    strip = np.ones((3, 24), bool)
    scyc = mg.generate(strip, seed=4, flow=0, warp=False, relax_iters=20)
    sd = mg.svg_path(scyc, sc / 2, offset=(120, 168))
    body += f'<path d="{sd}" fill="none" stroke="url(#rbs)" stroke-width="2"/>'
    body += f'<text x="120" y="140" font-family="{FONT}" font-weight="600" font-size="64" fill="{FG}">Designing Meshes</text>'
    bullets = ['You can design your own mesh', 'First, decide manufacturing process and material',
               'Then 3D shape and size needed', 'Then structure size and electrical layout',
               'Then mesh trace layout approach', 'Don\'t forget cabling to the outside world!']
    for i, b in enumerate(bullets):
        y = 330 + i * 72
        body += f'<circle cx="132" cy="{y-11}" r="6" fill="{pal(i/6)}"/>'
        body += f'<text x="160" y="{y}" font-family="{FONT}" font-size="34" fill="{FG}">{b}</text>'
    body += f'<text x="1800" y="1040" font-family="{FONT}" font-size="24" fill="{MUTED}" text-anchor="end">27 / 46</text>'
    save('d3_content_corner_texture', svg_doc(body, defs), '(corner texture + mesh-strip underline)')


# --------------------------------------------------------------------------
# 4. Mesh-filled lettering: traces conform to glyph outlines (no warp)
def d4_letters():
    cell = 12
    text = f'<text x="960" y="770" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="560" fill="#fff">40C3</text>'
    ink = ink_mask(text)
    cells = to_cells(ink, cell)
    cells = ndimage.binary_opening(cells)  # drop 1-cell slivers
    cyc = mg.generate(cells, seed=7, flow=1.5, edge_width=2.5, warp=False, relax_iters=30)
    body = arc_segments(cyc, cell / 2, nseg=900, stroke=2.2)
    body += (f'<text x="960" y="960" text-anchor="middle" font-family="{FONT}" font-size="34" fill="{MUTED}" '
             f'letter-spacing="2">one closed trace per glyph, routed to follow the outline</text>')
    save('d4_lettering_mesh_fill', svg_doc(body), '(each glyph is one closed trace)')


# --------------------------------------------------------------------------
# 5. Two-layer copper mesh as a full-bleed background with a clean panel
def d5_copper():
    cell = 26
    panel = (100, 330, 1060, 420)  # x, y, w, h
    free = np.ones((H, W), bool)
    x, y, w, h = panel
    free[y:y+h, x:x+w] = False
    cells = keep_largest(to_cells(free, cell, margin=30))
    body = ''
    for layer, (seed, dx, col, op, sw) in enumerate([(31, cell/4, '#6e4a36', 0.55, 3.2), (32, 0, '#d98f5f', 0.9, 2.6)]):
        cyc = mg.generate(cells, seed=seed, flow=1.0, edge_width=1.5, warp_amp=0.3)
        d = mg.svg_path(cyc, cell / 2, offset=(dx, dx))
        body += f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" opacity="{op}" stroke-linejoin="round"/>'
        if layer == 1:  # specular sheen on the top layer
            body += f'<path d="{d}" fill="none" stroke="#ffd2b0" stroke-width="0.9" opacity="0.45" transform="translate(-0.6,-0.6)"/>'
    defs = ('<radialGradient id="vig" cx="0.5" cy="0.5" r="0.75"><stop offset="0.5" stop-color="#000" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#000" stop-opacity="0.6"/></radialGradient>')
    body += f'<rect width="{W}" height="{H}" fill="url(#vig)"/>'
    body += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{BG}" fill-opacity="0.92" stroke="#d98f5f" stroke-opacity="0.35"/>'
             f'<text x="{x+60}" y="{y+150}" font-family="{FONT}" font-weight="700" font-size="84" fill="{FG}">Designing Meshes</text>'
             f'<text x="{x+62}" y="{y+230}" font-family="{FONT}" font-size="36" fill="{MUTED}">process · shape · layout · cabling</text>'
             f'<text x="{x+62}" y="{y+330}" font-family="{FONT}" font-weight="600" font-size="28" letter-spacing="4" fill="#d98f5f">PART 3</text>')
    save('d5_copper_two_layer_background', svg_doc(body, defs), '(two offset layers, copper on aubergine mask)')


# --------------------------------------------------------------------------
# 6. TDR pulse on the mesh: one bright segment travelling along the trace
#    (still frame; see mesh_pulse.html for the animated version)
def d6_pulse(html=True):
    cell = 28
    text = (f'<text x="120" y="540" font-family="{FONT}" font-weight="700" font-size="120" fill="#fff">Questions?</text>'
            f'<text x="124" y="620" font-family="{FONT}" font-size="40" fill="#fff">ashen@jaseg.de</text>')
    free = ~ink_mask(text)
    cells = keep_largest(to_cells(free, cell, margin=24))
    cyc = mg.generate(cells, seed=9, flow=1.0, edge_width=1.5, warp_amp=0.3, warp_sigma=9)
    d = mg.svg_path(cyc, cell / 2)
    pts = np.concatenate(cyc) * (cell / 2)
    L = float(np.hypot(*np.diff(np.vstack([pts, pts[:1]]), axis=0).T).sum())
    tail, at = 0.008 * L, 0.31 * L
    defs = ('<filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="6"/></filter>'
            + grad_defs('rb', 0, 0, 1, 1))
    pulse = (f'<path d="{d}" fill="none" stroke="#f9c5a0" stroke-width="10" stroke-linecap="round" '
             f'stroke-dasharray="{tail:.0f} {L-tail:.0f}" stroke-dashoffset="{-at:.0f}" filter="url(#glow)" opacity="0.9"/>'
             f'<path d="{d}" fill="none" stroke="#fff4e8" stroke-width="3" stroke-linecap="round" '
             f'stroke-dasharray="{tail:.0f} {L-tail:.0f}" stroke-dashoffset="{-at:.0f}"/>')
    base = f'<path d="{d}" fill="none" stroke="#2f2740" stroke-width="2.6"/>'
    body = base + pulse
    body += text.replace('font-size="40" fill="#fff"', f'font-size="40" fill="{MUTED}"').replace('fill="#fff"', f'fill="{FG}"')
    save('d6_questions_tdr_pulse', svg_doc(body, defs), '(still of the travelling pulse)')
    if html:
        anim = body.replace(f'stroke-dashoffset="{-at:.0f}"', 'class="pulse"')
        page = f'''<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Mesh pulse</title>
<style>
html,body{{margin:0;height:100%;background:{BG};}}
svg{{width:100vw;height:100vh;display:block}}
.pulse{{animation:run 40s linear infinite}}
@keyframes run{{from{{stroke-dashoffset:{tail:.0f}}}to{{stroke-dashoffset:{tail-L:.0f}}}}}
@media (prefers-reduced-motion: reduce){{.pulse{{animation:none;stroke-dashoffset:{-at:.0f}}}}}
</style></head><body>
<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice"><defs>{defs}</defs>{anim}</svg>
</body></html>'''
        with open(os.path.join(OUT, 'mesh_pulse.html'), 'w') as f:
            f.write(page)
        print('wrote mesh_pulse.html')


# --------------------------------------------------------------------------
# 7. Seamless tile for CSS backgrounds (mesh conforms to tile border, so
#    tiles butt together like separate mesh panels)
def d7_tile():
    cell = 24
    n = 16
    cells = np.ones((n, n), bool)
    cyc = mg.generate(cells, seed=3, flow=1.0, edge_width=1.5, warp=False, relax_iters=30)
    size = n * cell
    d = mg.svg_path(cyc, cell / 2)
    tile = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            f'<path d="{d}" fill="none" stroke="#2c2439" stroke-width="2.2"/></svg>')
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'tile_dim.svg'), 'w') as f:
        f.write(tile)
    # preview: tiled background behind a statement slide
    reps = ''.join(f'<use href="#t" x="{i*size}" y="{j*size}"/>' for i in range(W // size + 1) for j in range(H // size + 1))
    defs = f'<g id="t"><path d="{d}" fill="none" stroke="#2c2439" stroke-width="2.2"/></g>' + grad_defs('rb', 0, 0, 1, 0)
    body = reps
    body += f'<rect x="460" y="390" width="1000" height="300" rx="20" fill="{BG}"/>'
    body += (f'<text x="960" y="530" text-anchor="middle" font-family="{FONT}" font-weight="700" font-size="96" fill="url(#rb)">Isotropic Meshes</text>'
             f'<text x="960" y="610" text-anchor="middle" font-family="{FONT}" font-size="36" fill="{MUTED}">tiled panels, each one closed trace</text>')
    save('d7_tiled_panels', svg_doc(body, defs), '(tile_dim.svg is a reusable CSS background)')


ALL = dict(d1=d1_title, d2=d2_section, d3=d3_content, d4=d4_letters, d5=d5_copper, d6=d6_pulse, d7=d7_tile)

if __name__ == '__main__':
    names = sys.argv[1:] or list(ALL)
    for n in names:
        ALL[n]()
