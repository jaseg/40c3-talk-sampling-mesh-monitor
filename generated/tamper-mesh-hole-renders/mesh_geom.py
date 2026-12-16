"""Kimesh-style tamper mesh geometry (units: mm).

Kimesh grows a randomised depth-first spanning tree over a square grid and
routes N parallel traces around the tree's outline.  Each trace is therefore
an offset contour of the tree skeleton.  With 2 traces at 150/150 um the
conductors sit at +-0.15 and +-0.45 mm from the skeleton and the cell size is
4 x 0.3 = 1.2 mm, giving a uniform 300 um pitch everywhere, also across cell
boundaries.  Convex corners are 45-degree chamfered with constant spacing
(Minkowski sum with an octagon); concave corners are square.
"""
import math, random
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union

TRACE_W = 0.150
PITCH = 0.300
CELL = 4 * PITCH            # 1.2 mm
OFFSETS = {"A": 0.45, "B": 0.15}   # contour distance from skeleton


def kimesh_tree(nx, ny, randomness=0.5, seed=7):
    """Randomised DFS spanning tree (Kimesh: 'DFS where all checks are random')."""
    rng = random.Random(seed)
    start = (nx // 2, 0)
    seen = {start}
    edges = []
    stack = [(start, (0, 1))]
    while stack:
        (c, heading) = stack[-1]
        fwd = heading
        left = (-heading[1], heading[0])
        right = (heading[1], -heading[0])
        order = [fwd, left, right]
        if rng.random() < randomness:
            rng.shuffle(order)
        else:
            if rng.random() < 0.5:
                order = [fwd, right, left]
        order.append((-heading[0], -heading[1]))
        for d in order:
            n = (c[0] + d[0], c[1] + d[1])
            if 0 <= n[0] < nx and 0 <= n[1] < ny and n not in seen:
                seen.add(n)
                edges.append((c, n))
                stack.append((n, d))
                break
        else:
            stack.pop()
    return edges


def octagon(r):
    """Regular octagon with inradius r, flat sides on the axes."""
    R = r / math.cos(math.pi / 8)
    return [(R * math.cos(math.pi / 8 + k * math.pi / 4),
             R * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


def minkowski_skeleton(edges, r, origin=(0.0, 0.0)):
    """Union over tree edges of segment (+) octagon(r)."""
    oc = octagon(r)
    parts = []
    for a, b in edges:
        ax, ay = origin[0] + (a[0] + 0.5) * CELL, origin[1] + (a[1] + 0.5) * CELL
        bx, by = origin[0] + (b[0] + 0.5) * CELL, origin[1] + (b[1] + 0.5) * CELL
        pts = [(ax + u, ay + v) for u, v in oc] + [(bx + u, by + v) for u, v in oc]
        parts.append(Polygon(pts).convex_hull)
    return unary_union(parts)


CHAMFER = 0.10   # 45-degree chamfer leg on each conductor's centreline at outer corners (mm)


def contour_traces(edges, origin=(0.0, 0.0), chamfer=CHAMFER):
    """Copper polygons for traces A and B. Each conductor's centreline is the boundary
    of the square (mitred) offset of the tree skeleton. Outer (convex) corners get a
    small 45-degree chamfer by opening the region (erode square, dilate bevelled);
    inner corners stay square. The centreline is then widened to 150 um."""
    from shapely.geometry import MultiLineString
    segs = [((origin[0] + (a[0] + .5) * CELL, origin[1] + (a[1] + .5) * CELL),
             (origin[0] + (b[0] + .5) * CELL, origin[1] + (b[1] + .5) * CELL)) for a, b in edges]
    skel = MultiLineString(segs)
    out = {}
    hw = TRACE_W / 2
    for name, d in OFFSETS.items():
        region = skel.buffer(d, cap_style="square", join_style="mitre")
        region = region.buffer(-chamfer, join_style="mitre").buffer(chamfer, join_style="bevel")
        out[name] = region.boundary.buffer(hw, cap_style="flat", join_style="mitre", mitre_limit=3.0)
    return out


def polys(g):
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    return [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon) and p.area > 1e-9]


def find_hole_site(edges, origin=(0.0, 0.0), want=(None, None)):
    """Pick a cell on a straight horizontal run (neighbours left and right, nothing
    above/below) near the requested position; return the gap centre between
    conductors at -0.45 and -0.15 (i.e. 0.30 below the skeleton)."""
    adj = {}
    for a, b in edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    cands = []
    for c, ns in adj.items():
        l, r = (c[0] - 1, c[1]), (c[0] + 1, c[1])
        if ns == {l, r} and len(adj.get(l, ())) >= 1 and len(adj.get(r, ())) >= 1:
            cands.append(c)
    tx, ty = want
    cands.sort(key=lambda c: (c[0] - tx) ** 2 + (c[1] - ty) ** 2)
    c = cands[0]
    cx = origin[0] + (c[0] + 0.5) * CELL
    cy = origin[1] + (c[1] + 0.5) * CELL
    return c, (cx, cy - 0.30)
