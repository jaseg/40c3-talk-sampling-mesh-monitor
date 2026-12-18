"""Photoreal macro render of a drilled Kimesh-style tamper mesh. Units: mm. Blender 5 / Cycles.

Stackup (0.40 mm finished): LPI mask / 35 um Cu (mesh L1) / 0.33 mm FR-4 core (3 plies of
2116-style glass cloth in ochre epoxy) / 35 um Cu (L2 mesh, double case only) / LPI mask.

Cases
  single300  one mesh layer (top), 300 um hole centred in the gap between the two traces
  double200  mesh on both sides, bottom layer offset by half a pitch (150 um),
             200 um hole centred on the edge of a top-layer trace

usage: python3 scene3.py <single300|double200> <top|section|bottom> <out.png> [samples] [res_x]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
import mapbox_earcut as earcut
import triangle as tr
import shapely
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from scipy.ndimage import gaussian_filter, map_coordinates
from mathutils import Vector
from mesh_geom import kimesh_tree, contour_traces, find_hole_site, polys
from copper_etch import EtchedLayer

case, view, out = sys.argv[1], sys.argv[2], sys.argv[3]
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 128
RESX = int(sys.argv[5]) if len(sys.argv) > 5 else 1800

CORE = 0.330
CU_T = 0.035
EPS = 0.0002                     # tiny air gaps so no faces coincide
DOUBLE = case == "double200"
HOLE_D = 0.200 if DOUBLE else 0.300

# solder mask (LPI) levelling model
T_FIELD = 0.022    # mask thickness on bare laminate far from copper
K_LEVEL = 0.85     # how much of the copper step survives levelling
SIGMA = 0.016      # lateral levelling length (surface tension), mm
T_EDGE = 0.010     # minimum thickness over copper shoulders (edge coverage spec ~8-10 um)

# ---------------------------------------------------------------- 2D geometry
edges = kimesh_tree(9, 9, 0.5, seed=7)
_, (hx, gap_y) = find_hole_site(edges, want=(4, 4))
# gap_y is the centre of the gap between the conductors at skeleton-0.45 and skeleton-0.15.
# The upper of those two conductors spans gap_y+0.075 .. gap_y+0.225, so its lower edge is at gap_y+0.075.
hy = gap_y + (0.075 if DOUBLE else 0.0)
R = HOLE_D / 2


def ragged_circle(r0, amp, seed, chip=0.0, n=720):
    """Drilled outline: radius r0 plus band-limited roughness; chip>0 adds one-sided
    breakout (only ever enlarges the hole), as when the drill flakes the mask."""
    rng = np.random.default_rng(seed)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.full(n, r0)
    rough = np.zeros(n)
    for k in range(3, 90):
        rough += rng.normal() / k ** 1.3 * np.cos(k * th + rng.uniform(0, 2 * np.pi))
    rough /= np.abs(rough).max()
    r += amp * rough
    if chip:
        br = np.zeros(n)
        for k in range(2, 16):
            br += rng.normal() / k ** 1.1 * np.cos(k * th + rng.uniform(0, 2 * np.pi))
        br = (br - br.min()) / (br.max() - br.min())
        r += chip * br ** 2.2
    return Polygon(np.column_stack([hx + r * np.cos(th), hy + r * np.sin(th)])), (th, r)


hole_fr4, _ = ragged_circle(R, 0.0025, 11)
hole_cu_t, _ = ragged_circle(R + 0.001, 0.0020, 12)
hole_cu_b, _ = ragged_circle(R + 0.001, 0.0020, 13)
hole_mask_t, rm_t = ragged_circle(R + 0.003, 0.003, 14, chip=0.014)   # entry side: flaked mask
hole_mask_b, rm_b = ragged_circle(R + 0.003, 0.003, 15, chip=0.012)   # exit side: breakout

CROP = 1.6
region = box(hx - CROP, hy - CROP, hx + CROP, hy + CROP)
if view == "section":
    region = region.intersection(box(hx, hy - CROP, hx + CROP, hy + CROP))
big = box(hx - CROP - 0.2, hy - CROP - 0.2, hx + CROP + 0.2, hy + CROP + 0.2)


def mesh_layer(origin):
    t = contour_traces(edges, origin)
    return unary_union([t["A"], t["B"]]).intersection(big)


cu_top_full = mesh_layer((0.0, 0.0))
cu_bot_full = mesh_layer((0.15, 0.15)) if DOUBLE else None   # half-pitch offset, other side

# etched copper: trapezoidal flanks, ragged foot, bites/spurs, drill burr at the hole rim
cu_top = EtchedLayer(cu_top_full, big.bounds, CU_T, seed=31)
cu_top.add_drill_burr(hx, hy, R + 0.001, seed=32)
cu_bot = None
if DOUBLE:
    cu_bot = EtchedLayer(cu_bot_full, big.bounds, CU_T, seed=33)
    cu_bot.add_drill_burr(hx, hy, R + 0.001, seed=34, height=0.003)

# ---------------------------------------------------------------- mesh helpers
def new_object(name, verts, faces, mats, materials, smooth=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    me.polygons.foreach_set("material_index", list(mats))
    if smooth is not None:
        me.polygons.foreach_set("use_smooth", list(smooth))
    for m in materials:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def extrude(geom, z0, z1, name, materials, m_side, cap_mat):
    """Prism over 2D polygons, outward normals. cap_mat(x, y, is_top) -> material index."""
    verts, faces, mats = [], [], []
    for poly in polys(geom):
        poly = shapely.geometry.polygon.orient(poly, 1.0)
        rings = [list(poly.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in poly.interiors]
        flat = np.array([pt for r in rings for pt in r], dtype=np.float64)
        ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        tris = earcut.triangulate_float64(flat, ends).reshape(-1, 3)
        base, n = len(verts), len(flat)
        verts += [(x, y, z0) for x, y in flat] + [(x, y, z1) for x, y in flat]
        for a, b, c in tris:
            pa, pb, pc = flat[a], flat[b], flat[c]
            if (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0]) < 0:
                b, c = c, b
            cx, cy = (pa + pb + pc) / 3
            faces.append((base + n + a, base + n + b, base + n + c)); mats.append(cap_mat(cx, cy, True))
            faces.append((base + c, base + b, base + a)); mats.append(cap_mat(cx, cy, False))
        off = 0
        for r in rings:
            m = len(r)
            for i in range(m):
                a, b = off + i, off + (i + 1) % m
                faces.append((base + a, base + b, base + n + b, base + n + a)); mats.append(m_side)
            off += m
    return new_object(name, verts, faces, mats, materials)


def chamfer_height(x, y, rm, seed):
    """Mask surface height of the ragged ~40-55 deg chamfer left where the drill flaked
    the cured mask off the hole rim (measured from the laminate)."""
    th = np.mod(np.arctan2(y - hy, x - hx), 2 * np.pi)
    redge = np.interp(th, rm[0], rm[1], period=2 * np.pi)
    d = np.hypot(x - hx, y - hy) - redge
    rng = np.random.default_rng(seed)
    wob = np.zeros_like(th)
    for kk in range(4, 70):
        wob += rng.normal() / kk ** 0.8 * np.cos(kk * th + rng.uniform(0, 2 * np.pi))
    wob = 0.5 + 0.5 * wob / np.abs(wob).max()
    lip = 0.003 + 0.006 * wob                    # thickness left at the very rim
    return lip + d * (0.8 + 0.6 * wob)


def scraped_mask_hole(cu, hole_poly, rm, seed):
    """Where the chamfer cuts down to the copper, the mask is gone completely: the
    drill scrapes it off cleanly, leaving no film. Returns the mask's opening."""
    if cu is None:
        return hole_poly
    import contourpy
    w = R + 0.10
    g = np.arange(-w, w, 0.001)
    X, Y = np.meshgrid(hx + g, hy + g, indexing="ij")
    f = chamfer_height(X, Y, rm, seed) - (cu.height(X, Y) + 0.002)
    gen = contourpy.contour_generator(hy + g, hx + g, f, fill_type="OuterOffset")
    cleared = [Polygon(p[o[0]:o[1]][:, ::-1]) for p, o in zip(*gen.filled(-1e9, 0.0))]
    cleared = unary_union([c.buffer(0) for c in cleared if len(c.exterior.coords) > 3])
    out = unary_union([hole_poly, cleared]).buffer(0.0003).buffer(-0.0003)
    return max(polys(out), key=lambda p: p.area) if not isinstance(out, Polygon) else out


def mask_solid(cu, hole_poly, rm, z_base, sign, name, materials, seed):
    """Conformal LPI mask as a closed solid. Top surface is a levelled liquid film:
    S = smoothmax(T_FIELD + K*blur(copper height), copper height + T_EDGE),
    then a ragged ~45 deg chamfer where the drill flaked the cured mask off the hole rim."""
    keep = region.difference(hole_poly)
    dx = 0.002
    x0, y0, x1, y1 = big.bounds
    xs = np.arange(x0, x1 + dx, dx); ys = np.arange(y0, y1 + dx, dx)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    h = cu.height(X, Y).astype(np.float64) if cu is not None else np.zeros_like(X)
    b = gaussian_filter(h, SIGMA / dx)
    a1 = T_FIELD + K_LEVEL * b
    a2 = h + T_EDGE
    k = 0.004
    S = 0.5 * (a1 + a2 + np.sqrt((a1 - a2) ** 2 + k * k))
    S = gaussian_filter(S, 0.004 / dx)          # surface tension rounds the crease
    if cu is not None:   # never thinner than ~4 um over a copper shoulder
        from scipy.ndimage import maximum_filter
        S = np.maximum(S, maximum_filter(h, size=5) + 0.65 * T_EDGE)

    def surf(P):
        Sv = map_coordinates(S, [(P[:, 0] - x0) / dx, (P[:, 1] - y0) / dx], order=1)
        hv = map_coordinates(h, [(P[:, 0] - x0) / dx, (P[:, 1] - y0) / dx], order=0)
        cham = chamfer_height(P[:, 0], P[:, 1], rm, seed)
        lo = hv + 0.0015
        return np.maximum(np.minimum(Sv, cham), np.minimum(Sv, lo))

    verts2, segs, holes = [], [], []
    for poly in polys(keep):
        for ring in [poly.exterior] + list(poly.interiors):
            c = list(ring.coords)[:-1]
            s = len(verts2)
            verts2 += c
            segs += [(s + i, s + (i + 1) % len(c)) for i in range(len(c))]
        for ring in poly.interiors:
            holes.append((hx, hy))
    # Steiner rings along the copper flanks, so the mask follows each shoulder
    if cu is not None:
        foot = cu.footprint()
        kb = keep.buffer(-0.0005)
        for k in (-0.016, -0.011, -0.007, -0.0035, -0.001, 0.002, 0.006):
            off = foot.buffer(k)
            P = np.array([pt for p in polys(off) for r in [p.exterior] + list(p.interiors)
                          for pt in list(shapely.segmentize(r, 0.004).coords)[:-1]])
            if len(P):
                P = P[shapely.contains_xy(kb, P[:, 0], P[:, 1])]
                verts2 += [tuple(p) for p in P]
    # Steiner rings just outside the ragged rim so the chamfer is resolved finely
    th = rm[0][::2]; rr = rm[1][::2]
    nseg = len(verts2)
    for dr in np.arange(0.0015, 0.030, 0.0015):
        P = np.column_stack([hx + (rr + dr) * np.cos(th), hy + (rr + dr) * np.sin(th)])
        P = P[shapely.contains_xy(keep.buffer(-0.0005), P[:, 0], P[:, 1])]
        verts2 += [tuple(p) for p in P]
    A = {"vertices": np.array(verts2), "segments": np.array(segs)}
    if holes:
        A["holes"] = np.array(holes)
    T = tr.triangulate(A, "pq25a0.000012")
    V2 = T["vertices"]; F = T["triangles"]
    # refine the rim further so the chamfer is resolved
    pa, pb, pc = V2[F[:, 0]], V2[F[:, 1]], V2[F[:, 2]]
    cr = (pb[:, 0] - pa[:, 0]) * (pc[:, 1] - pa[:, 1]) - (pb[:, 1] - pa[:, 1]) * (pc[:, 0] - pa[:, 0])
    F[cr < 0] = F[cr < 0][:, [0, 2, 1]]
    Sv = surf(V2)
    n = len(V2)
    top = np.column_stack([V2, z_base + sign * Sv])
    bot = np.column_stack([V2, np.full(n, z_base + sign * EPS * 1.5)])
    verts = np.vstack([top, bot])

    from collections import Counter
    de = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    und = Counter(map(tuple, np.sort(de, axis=1)))
    bnd = [tuple(e) for e in de if und[tuple(sorted(e))] == 1]

    faces, mats, smooth = [], [], []
    up = sign > 0
    for a, b_, c in F:
        faces.append((a, b_, c) if up else (a, c, b_)); mats.append(0); smooth.append(True)
    for a, b_, c in F:
        faces.append((n + a, n + c, n + b_) if up else (n + a, n + b_, n + c)); mats.append(1); smooth.append(False)
    for a, b_ in bnd:
        q = (n + a, n + b_, b_, a) if up else (n + b_, n + a, a, b_)
        faces.append(q); mats.append(2); smooth.append(False)
    return new_object(name, verts, faces, mats, materials, smooth)

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.unit_settings.system = "METRIC"; scn.unit_settings.scale_length = 0.001
scn.render.engine = "CYCLES"


def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(nd)
    return m, nt, nt.nodes["Material Output"]


class E:
    """Tiny expression builder over shader Math nodes."""
    nt = None

    def __init__(self, s):
        self.s = s

    @staticmethod
    def c(v):
        return v if isinstance(v, E) else E(float(v))

    @staticmethod
    def op(o, *args):
        nd = E.nt.nodes.new("ShaderNodeMath"); nd.operation = o
        for i, a in enumerate(args):
            if isinstance(a, E):
                if isinstance(a.s, float):
                    nd.inputs[i].default_value = a.s
                else:
                    E.nt.links.new(a.s, nd.inputs[i])
            else:
                nd.inputs[i].default_value = float(a)
        return E(nd.outputs[0])

    def __add__(s, o): return E.op("ADD", s, o)
    def __radd__(s, o): return E.op("ADD", o, s)
    def __sub__(s, o): return E.op("SUBTRACT", s, o)
    def __rsub__(s, o): return E.op("SUBTRACT", o, s)
    def __mul__(s, o): return E.op("MULTIPLY", s, o)
    def __rmul__(s, o): return E.op("MULTIPLY", o, s)
    def __truediv__(s, o): return E.op("DIVIDE", s, o)


def ef(o, *a): return E.op(o, *a)


def smoothstep(x, e0, e1):
    nd = E.nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type = "SMOOTHSTEP"
    E.nt.links.new(x.s, nd.inputs["Value"])
    nd.inputs["From Min"].default_value = e0; nd.inputs["From Max"].default_value = e1
    return E(nd.outputs["Result"])


def vec(a, b, c):
    nd = E.nt.nodes.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((a, b, c)):
        if isinstance(v, E) and not isinstance(v.s, float):
            E.nt.links.new(v.s, nd.inputs[i])
        else:
            nd.inputs[i].default_value = float(v.s if isinstance(v, E) else v)
    return nd.outputs[0]


def noise(v, scale, detail=2.0):
    nd = E.nt.nodes.new("ShaderNodeTexNoise"); nd.noise_dimensions = "3D"
    E.nt.links.new(v, nd.inputs["Vector"])
    nd.inputs["Scale"].default_value = scale; nd.inputs["Detail"].default_value = detail
    return E(nd.outputs["Fac"])


def voronoi_f1(v, scale):
    nd = E.nt.nodes.new("ShaderNodeTexVoronoi"); nd.voronoi_dimensions = "2D"
    nd.inputs["Scale"].default_value = scale
    nd.inputs["Randomness"].default_value = 0.85
    E.nt.links.new(v, nd.inputs["Vector"])
    return E(nd.outputs["Distance"])


# 2116-style cloth: yarns ~0.33 mm wide, 0.046 mm thick, ~0.43 mm pitch, E-glass filaments ~7 um
PITCH, YARN_W, YARN_T, PLIES = 0.43, 0.33, 0.046, 3
FIL = 0.0075   # filament spacing (mm)


def weave(nt, filaments):
    """Returns (glass, fibre) E-expressions in object space.
    glass: 0..1 yarn occupancy. fibre: 0..1 filament structure inside yarns
    (round dots on end faces, parallel streaks along the yarn)."""
    E.nt = nt
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sp.inputs[0])
    X, Y, Z = E(sp.outputs[0]), E(sp.outputs[1]), E(sp.outputs[2])
    crimp = 0.5 * YARN_T
    g_all, f_all = None, None
    for k in range(PLIES):
        zc = CORE * (k + 0.5) / PLIES
        ox, oy = 0.137 * k, 0.291 * k
        x, y = X + ox, Y + oy
        for dirn in ("warp", "weft"):
            u, w = (x, y) if dirn == "warp" else (y, x)        # u along the yarn, w across
            j = ef("FLOOR", w / PITCH + 0.5)
            dw = w - j * PITCH
            sgn = 1.0 if dirn == "warp" else -1.0
            zy = zc + sgn * crimp * ef("COSINE", u * (math.pi / PITCH) + j * math.pi)
            dz = Z - zy
            # lenticular yarn cross-section
            e = ef("POWER", ef("ABSOLUTE", dw / (0.5 * YARN_W)), 2.0) + ef("POWER", ef("ABSOLUTE", dz / (0.5 * YARN_T)), 2.0)
            g = smoothstep(e, 1.0, 0.82)
            # long-side texture: filaments run along u -> streaky noise, varying along the yarn
            st = noise(vec(u * 4.0, dw * 160.0, dz * 160.0 + 3.1 * k + (0 if sgn > 0 else 9.0)), 1.0, 3.0)
            f = st
            if filaments:
                d = voronoi_f1(vec(dw / FIL + 17.0 * k + (0 if sgn > 0 else 41.0), dz / FIL, 0.0), 1.0)
                dots = smoothstep(d, 0.48, 0.30)                  # round filament sections
                f = dots * 0.7 + st * 0.3
            gf = g * f
            g_all = g if g_all is None else ef("MAXIMUM", g_all, g)
            f_all = gf if f_all is None else ef("MAXIMUM", f_all, gf)
    return g_all, f_all


def fr4_volume(nt, out):
    g, f = weave(nt, filaments=False)
    E.nt = nt
    ab = nt.nodes.new("ShaderNodeVolumeAbsorption")
    ab.inputs["Color"].default_value = (0.80, 0.68, 0.34, 1)      # olive-ochre / amber epoxy
    ab.inputs["Density"].default_value = float(os.environ.get("FABS", "2.5"))
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (0.90, 0.85, 0.62, 1)
    vs.inputs["Anisotropy"].default_value = 0.6
    dens = float(os.environ.get("FSCAT", "10.0")) + g * 14.0 + f * 18.0
    nt.links.new(dens.s, vs.inputs["Density"])
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(ab.outputs[0], add.inputs[0]); nt.links.new(vs.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Volume"])


def bump_from(nt, h, strength, dist):
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = dist
    nt.links.new(h.s, bp.inputs["Height"])
    return bp.outputs["Normal"]


def noise_bump(nt, scale, strength, dist, stretch=(1, 1, 1), detail=6.0):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = dist
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    return bp.outputs["Normal"]


def principled(nt, color=(1, 1, 1), rough=0.3, ior=1.5, trans=1.0, metal=0.0, normal=None):
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Transmission Weight"].default_value = trans
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["IOR"].default_value = ior
    if normal is not None:
        nt.links.new(normal, p.inputs["Normal"])
    return p


# --- FR-4 cut faces (drilled wall, section face): fractured glass filament ends in epoxy
m_fr4_cut, nt, o = mat("fr4_cut")
g, f = weave(nt, filaments=True)
E.nt = nt
p = principled(nt, rough=0.35, ior=1.55)
rough = 0.22 + g * 0.35 + f * 0.25
nt.links.new(rough.s, p.inputs["Roughness"])
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
mix.inputs["A"].default_value = (0.94, 0.90, 0.70, 1)      # epoxy: clear
mix.inputs["B"].default_value = (0.97, 0.96, 0.88, 1)       # glass ends: whiter
nt.links.new(f.s, mix.inputs["Factor"])
nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
tc2 = nt.nodes.new("ShaderNodeTexCoord")
nz = noise(tc2.outputs["Object"], 300.0, 6.0)
h = f * 1.0 + nz * 0.6
nt.links.new(bump_from(nt, h, 0.35, 0.003), p.inputs["Normal"])
nt.links.new(p.outputs[0], o.inputs["Surface"])
fr4_volume(nt, o)

# --- FR-4 faces under the mask: index matched -> pass straight through
m_fr4_if, nt, o = mat("fr4_interface")
nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], o.inputs["Surface"])
fr4_volume(nt, o)

# --- FR-4 top/bottom exposed where the drill flaked the mask off: resin-rich, satin
m_fr4_skin, nt, o = mat("fr4_skin")
nt.links.new(principled(nt, rough=0.3, ior=1.55, normal=noise_bump(nt, 250.0, 0.25, 0.002)).outputs[0], o.inputs["Surface"])
fr4_volume(nt, o)


# --- solder mask: matte LPI. Translucent green, satin-matte surface (filler + matting agent)
def mask_volume(nt, out):
    ab = nt.nodes.new("ShaderNodeVolumeAbsorption")
    ab.inputs["Color"].default_value = (0.04, 0.58, 0.14, 1)
    ab.inputs["Density"].default_value = float(os.environ.get("MABS", "65"))
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (0.10, 0.72, 0.20, 1); vs.inputs["Density"].default_value = float(os.environ.get("MSCAT", "25"))
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(ab.outputs[0], add.inputs[0]); nt.links.new(vs.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Volume"])


m_mask_top, nt, o = mat("mask_surface")
nb = noise_bump(nt, 45.0, 0.10, 0.0015, detail=3.0)          # orange peel
p = principled(nt, rough=0.45, ior=1.50)
p.inputs["Specular IOR Level"].default_value = float(os.environ.get("MASKSPEC", "0.3"))   # filled, matted LPI reflects less
bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.15
bp2.inputs["Distance"].default_value = 0.0006
tc3 = nt.nodes.new("ShaderNodeTexCoord")
E.nt = nt
nt.links.new(noise(tc3.outputs["Object"], 900.0, 4.0).s, bp2.inputs["Height"])   # matting-agent micro roughness
nt.links.new(nb, bp2.inputs["Normal"])
nt.links.new(bp2.outputs[0], p.inputs["Normal"])
nt.links.new(p.outputs[0], o.inputs["Surface"])
mask_volume(nt, o)
m_mask_if, nt, o = mat("mask_interface")
nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], o.inputs["Surface"])
mask_volume(nt, o)
m_mask_cut, nt, o = mat("mask_cut")
nt.links.new(principled(nt, rough=0.55, ior=1.50, normal=noise_bump(nt, 400.0, 0.4, 0.002)).outputs[0], o.inputs["Surface"])
mask_volume(nt, o)

# --- copper
m_cu_body, nt, o = mat("cu_under_mask")    # micro-etched for mask adhesion: matte, slightly darkened
nt.links.new(principled(nt, (0.86, 0.47, 0.30), 0.58, trans=0.0, metal=1.0,
                        normal=noise_bump(nt, 1500.0, 0.25, 0.002)).outputs[0], o.inputs["Surface"])
m_cu_cut, nt, o = mat("cu_cut")
nt.links.new(principled(nt, (0.97, 0.54, 0.32), 0.30, trans=0.0, metal=1.0,
                        normal=noise_bump(nt, 1200.0, 0.4, 0.003, stretch=(1, 1, 10))).outputs[0], o.inputs["Surface"])

# ---------------------------------------------------------------- build objects
fr4_keep = region.difference(hole_fr4)
hole_mask_t = scraped_mask_hole(cu_top, hole_mask_t, rm_t, 21)
hole_mask_b = scraped_mask_hole(cu_bot, hole_mask_b, rm_b, 22)
mt_c = hole_mask_t.buffer(0.0005); mb_c = hole_mask_b.buffer(0.0005)


def fr4_cap(x, y, top):
    inside = (mt_c if top else mb_c).contains(Point(x, y))
    cu = cu_top_full if top else cu_bot_full
    bare = inside and (cu is None or not cu.contains(Point(x, y)))
    return 2 if bare else 0


extrude(fr4_keep, 0.0, CORE, "fr4_core", [m_fr4_if, m_fr4_cut, m_fr4_skin], 1, fr4_cap)


# copper reaches 1 um past the mask's section plane so its cut face is not buried in the mask volume
cu_region = region if view != "section" else box(hx - 0.001, hy - CROP, hx + CROP, hy + CROP)


def copper_solid(layer, hole_poly, z_base, sign, name):
    """Etched trace as a closed solid: flat foil-side base, top = etched height field.
    Etched edges taper to a ~0.2 um skirt; drilled and sectioned edges are full-height cut faces."""
    from collections import Counter
    foot = layer.footprint()
    keepc = foot.intersection(cu_region.difference(hole_poly))
    verts2, segs = [], []
    for poly in polys(keepc):
        for ring in [poly.exterior] + list(poly.interiors):
            c = list(shapely.segmentize(ring, 0.003).coords)[:-1]
            st = len(verts2)
            verts2 += c
            segs += [(st + i, st + (i + 1) % len(c)) for i in range(len(c))]
    # Steiner rings following the foot edge, so the flank profile is resolved
    for k in (0.0008, 0.002, 0.0035, 0.0055, 0.008, 0.011, 0.015, 0.020):
        inset = foot.buffer(-k)
        P = np.array([pt for p in polys(inset) for r in [p.exterior] + list(p.interiors)
                      for pt in list(shapely.segmentize(r, 0.003).coords)[:-1]])
        if len(P):
            P = P[shapely.contains_xy(keepc.buffer(-0.0004), P[:, 0], P[:, 1])]
            verts2 += [tuple(p) for p in P]
    A = {"vertices": np.array(verts2), "segments": np.array(segs)}
    T = tr.triangulate(A, "pq20a0.00005")
    V2 = T["vertices"]; F = T["triangles"]
    cen = V2[F].mean(axis=1)
    F = F[shapely.contains_xy(keepc, cen[:, 0], cen[:, 1])]
    pa, pb, pc = V2[F[:, 0]], V2[F[:, 1]], V2[F[:, 2]]
    cr = (pb[:, 0] - pa[:, 0]) * (pc[:, 1] - pa[:, 1]) - (pb[:, 1] - pa[:, 1]) * (pc[:, 0] - pa[:, 0])
    F[cr < 0] = F[cr < 0][:, [0, 2, 1]]
    Hv = np.maximum(layer.height(V2[:, 0], V2[:, 1]), 0.0002)
    n = len(V2)
    top = np.column_stack([V2, z_base + sign * Hv])
    bot = np.column_stack([V2, z_base - sign * layer.tooth_depth(V2[:, 0], V2[:, 1])])   # nodular foil underside
    verts = np.vstack([top, bot])
    de = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    und = Counter(map(tuple, np.sort(de, axis=1)))
    bnd = [tuple(e) for e in de if und[tuple(sorted(e))] == 1]
    up = sign > 0
    faces, mats, smooth = [], [], []
    for a, b_, c in F:
        faces.append((a, b_, c) if up else (a, c, b_)); mats.append(0); smooth.append(True)
    for a, b_, c in F:
        faces.append((n + a, n + c, n + b_) if up else (n + a, n + b_, n + c)); mats.append(0); smooth.append(False)
    for a, b_ in bnd:
        q = (n + a, n + b_, b_, a) if up else (n + b_, n + a, a, b_)
        faces.append(q); mats.append(1 if min(Hv[a], Hv[b_]) > 0.5 * CU_T else 0); smooth.append(False)
    return new_object(name, verts, faces, mats, [m_cu_body, m_cu_cut], smooth)


copper_solid(cu_top, hole_cu_t, CORE + EPS, +1, "cu_L1")
mask_solid(cu_top, hole_mask_t, rm_t, CORE + EPS, +1, "mask_top", [m_mask_top, m_mask_if, m_mask_cut], 21)
if DOUBLE:
    copper_solid(cu_bot, hole_cu_b, -EPS, -1, "cu_L2")
mask_solid(cu_bot, hole_mask_b, rm_b, -EPS, -1, "mask_bot", [m_mask_top, m_mask_if, m_mask_cut], 22)

# bench surface well below the board (board on standoffs)
m_bench, nt, o = mat("bench")
nt.links.new(principled(nt, (0.035, 0.037, 0.042), 0.7, trans=0.0).outputs[0], o.inputs["Surface"])
bz = -1.2 if view != "bottom" else 1.6
bpy.ops.mesh.primitive_plane_add(size=300, location=(hx, hy, bz))
bpy.context.active_object.data.materials.append(m_bench)

# ---------------------------------------------------------------- world & lights
world = bpy.data.worlds.new("w"); scn.world = world; world.use_nodes = True
wn = world.node_tree
tc = wn.nodes.new("ShaderNodeTexCoord"); sep = wn.nodes.new("ShaderNodeSeparateXYZ")
wn.links.new(tc.outputs["Generated"], sep.inputs[0])
wr = wn.nodes.new("ShaderNodeValToRGB")
# light tent: bright, even dome overhead, dimmer towards the horizon
wr.color_ramp.elements[0].color = (0.15, 0.15, 0.16, 1)
wr.color_ramp.elements[1].color = (1.0, 0.99, 0.97, 1)
wr.color_ramp.elements[1].position = 0.6
zflip = wn.nodes.new("ShaderNodeMath"); zflip.operation = "MULTIPLY"
zflip.inputs[1].default_value = -1.0 if view == "bottom" else 1.0      # tent on the side being viewed
wn.links.new(sep.outputs["Z"], zflip.inputs[0])
wn.links.new(zflip.outputs[0], wr.inputs["Fac"])
wn.nodes["Background"].inputs["Strength"].default_value = float(os.environ.get("WORLD", "1.2"))

sgn_v = -1 if view == "bottom" else 1
surf_z = CORE + 0.045 if view != "bottom" else -0.045
LS = float(os.environ.get("LIGHT", "0.8"))


def area(name, loc, size, energy, color=(1, 1, 1)):
    L = bpy.data.lights.new(name, "AREA"); L.energy = energy * LS; L.color = color; L.size = size
    o = bpy.data.objects.new(name, L); scn.collection.objects.link(o)
    o.location = loc; o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (Vector((hx, hy, surf_z)) - Vector(loc)).to_track_quat("-Z", "Y")
    return o


area("key", (hx - 30, hy - 40, 45 * sgn_v), 40, 12000, (1.0, 0.96, 0.90))
area("fill", (hx + 45, hy - 10, 25 * sgn_v), 30, 1800, (0.82, 0.88, 1.0))
area("rim", (hx + 10, hy + 45, 20 * sgn_v), 25, 5000)
area("top", (hx, hy, 60 * sgn_v), 60, 1500)

# ---------------------------------------------------------------- camera
cam = bpy.data.cameras.new("cam"); cam.lens = 100; cam.sensor_width = 36
cam.clip_start = 0.05; cam.clip_end = 500
co = bpy.data.objects.new("cam", cam); scn.collection.objects.link(co); scn.camera = co
dist_tb = 2.9 if HOLE_D > 0.25 else 2.4
if view == "top":
    target = Vector((hx, hy, surf_z))
    az, el, dist = math.radians(-110), math.radians(42), dist_tb
elif view == "bottom":
    target = Vector((hx, hy, surf_z))
    az, el, dist = math.radians(-110), math.radians(-42), dist_tb
else:
    target = Vector((hx, hy, CORE * 0.5))
    az, el, dist = math.radians(-150), math.radians(20), 3.2
target += Vector((float(os.environ.get("TX", "0")), float(os.environ.get("TY", "0")), float(os.environ.get("TZ", "0"))))
cam.lens = 100 * float(os.environ.get("ZOOM", "1"))      # close-up checks
co.location = target + dist * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
# Black flag over the part of the tent that the mask mirrors into the lens, so the mask keeps
# its body colour instead of showing a pale reflection of the dome.
refl = Vector((-math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), math.sin(el)))
if view == "bottom":
    refl = Vector((-math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), -math.sin(el)))
dotn = wn.nodes.new("ShaderNodeVectorMath"); dotn.operation = "DOT_PRODUCT"
wn.links.new(tc.outputs["Generated"], dotn.inputs[0]); dotn.inputs[1].default_value = tuple(refl)
flag_deg = float(os.environ.get("FLAG", "0"))   # 0 = no flag (default)
fm = wn.nodes.new("ShaderNodeMapRange"); fm.interpolation_type = "SMOOTHSTEP"
fm.inputs["From Min"].default_value = math.cos(math.radians(flag_deg + 12))
fm.inputs["From Max"].default_value = math.cos(math.radians(flag_deg))
wn.links.new(dotn.outputs["Value"], fm.inputs["Value"])
fmix = wn.nodes.new("ShaderNodeMix"); fmix.data_type = "RGBA"
wn.links.new(fm.outputs["Result"], fmix.inputs["Factor"])
wn.links.new(wr.outputs["Color"], fmix.inputs["A"])
fmix.inputs["B"].default_value = (0.02, 0.02, 0.02, 1)
if flag_deg <= 0:
    fm.mute = True; fmix.inputs["Factor"].default_value = 0.0
    wn.links.remove(fmix.inputs["Factor"].links[0])
wn.links.new(fmix.outputs["Result"], wn.nodes["Background"].inputs["Color"])
co.rotation_mode = "QUATERNION"
co.rotation_quaternion = (target - co.location).to_track_quat("-Z", "Y")
fl = co.location + (co.location - target).normalized() * 30 + Vector((0, 0, 18 * sgn_v))
area("front", tuple(fl), 30, 3500 if view != "section" else 10000, (1.0, 0.98, 0.95))
cam.dof.use_dof = True
cam.dof.focus_distance = (target - co.location).length
cam.dof.aperture_fstop = 90.0

# ---------------------------------------------------------------- render settings
c = scn.cycles
c.device = "CPU"; c.samples = SAMPLES; c.use_denoising = True
c.max_bounces = 64; c.diffuse_bounces = 8; c.glossy_bounces = 8
c.transmission_bounces = 16; c.volume_bounces = int(os.environ.get("VBOUNCE", "48")); c.transparent_max_bounces = 32
c.caustics_reflective = False; c.caustics_refractive = True
c.volume_step_rate = float(os.environ.get("VSTEP", "1.0"))
c.volume_max_steps = 2048
scn.render.resolution_x = RESX; scn.render.resolution_y = int(RESX * 2 / 3)
scn.view_settings.view_transform = "AgX"
looks = scn.view_settings.bl_rna.properties["look"].enum_items.keys()
want = os.environ.get("LOOK", "Medium High Contrast")
for lk in looks:
    if lk.endswith(want):
        scn.view_settings.look = lk
scn.view_settings.exposure = float(os.environ.get("EXPO", "0.4"))
scn.render.image_settings.file_format = "PNG"; scn.render.filepath = out
import time; print("BUILD", time.process_time())
if os.environ.get("SAVEBLEND"): bpy.ops.wm.save_as_mainfile(filepath=os.environ["SAVEBLEND"])
bpy.ops.render.render(write_still=True)
print("hole", hx, hy, "wrote", out)
