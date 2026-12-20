"""Isotropic security-mesh generator for slide design elements.

Builds a closed, non-self-intersecting trace that fills an arbitrary mask, in the
style of the YPG/pillowbox meshes: a uniform random spanning tree (Wilson's
algorithm) on a coarse grid is traced around to get a Hamiltonian cycle on a 2x
finer grid. That cycle is then optionally warped by a smooth noise field,
relaxed with short-range repulsion so neighbouring traces keep an even pitch,
and corner-rounded with Chaikin subdivision.

All coordinates are in fine-grid units; multiply by `pitch` for pixels.
"""
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree


def wilson_ust(mask, rng):
    """Uniform spanning forest over True cells of mask (one tree per component).
    Returns list of ((i0,j0),(i1,j1)) tree edges. mask indexed [y, x]."""
    h, w = mask.shape
    cells = list(zip(*np.nonzero(mask)))
    in_tree = np.zeros_like(mask, dtype=bool)
    nxt = {}
    edges = []
    labels, n = ndimage.label(mask)
    roots = set()
    for k in range(1, n + 1):
        ys, xs = np.nonzero(labels == k)
        r = rng.integers(len(ys))
        in_tree[ys[r], xs[r]] = True
        roots.add((ys[r], xs[r]))
    order = rng.permutation(len(cells))
    dirs = ((0, 1), (0, -1), (1, 0), (-1, 0))
    for idx in order:
        start = cells[idx]
        u = start
        while not in_tree[u]:
            while True:
                d = dirs[rng.integers(4)]
                v = (u[0] + d[0], u[1] + d[1])
                if 0 <= v[0] < h and 0 <= v[1] < w and mask[v]:
                    break
            nxt[u] = v
            u = v
        u = start
        while not in_tree[u]:
            in_tree[u] = True
            edges.append((u, nxt[u]))
            u = nxt[u]
    return edges


def flow_field(mask, rng, sigma=6.0, edge_width=4.0):
    """Preferred trace direction per coarse cell (radians). Smoothly varying
    random orientation in the interior, blended to run parallel to the mask
    outline near its edges so traces follow outlines like YPG meshes do."""
    h, w = mask.shape
    # random orientation field as a smoothed doubled-angle vector field
    a = ndimage.gaussian_filter(rng.standard_normal((h, w)), sigma)
    b = ndimage.gaussian_filter(rng.standard_normal((h, w)), sigma)
    # boundary tangent from distance field (pad: slide edges count as outline)
    dist = ndimage.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
    gy, gx = np.gradient(ndimage.gaussian_filter(dist, 1.0))
    tang = np.arctan2(gx, -gy)  # gradient rotated 90 deg
    wgt = np.exp(-(dist - 1) / edge_width)
    s = np.hypot(a, b).mean()
    ca = (1 - wgt) * a / s + wgt * 2 * np.cos(2 * tang)
    sa = (1 - wgt) * b / s + wgt * 2 * np.sin(2 * tang)
    return 0.5 * np.arctan2(sa, ca)


def flow_tree(mask, rng, theta, strength=2.0):
    """Minimum spanning forest with random edge weights biased towards edges
    aligned with theta. Aligned branches become long parallel hairpins."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import minimum_spanning_tree
    h, w = mask.shape
    idx = np.arange(h * w).reshape(h, w)
    rows, cols, wts = [], [], []
    for dy, dx, trig in ((0, 1, np.sin), (1, 0, np.cos)):
        m = mask[:h-dy, :w-dx] & mask[dy:, dx:]
        t = 0.5 * (theta[:h-dy, :w-dx] + theta[dy:, dx:])
        mis = trig(t[m]) ** 2  # 0 when the edge is aligned with the field
        rows.append(idx[:h-dy, :w-dx][m]); cols.append(idx[dy:, dx:][m])
        wts.append(0.05 + rng.random(m.sum()) + strength * mis)
    g = coo_matrix((np.concatenate(wts), (np.concatenate(rows), np.concatenate(cols))),
                   shape=(h * w, h * w))
    t = minimum_spanning_tree(g).tocoo()
    return [((r // w, r % w), (c // w, c % w)) for r, c in zip(t.row, t.col)]


def tree_to_cycles(mask, edges):
    """Trace around the spanning forest. Returns list of (N,2) arrays of fine-grid
    (x, y) points forming closed cycles."""
    adj = {}

    def add(a, b):
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    def rem(a, b):
        adj[a].discard(b)
        adj[b].discard(a)

    for y, x in zip(*np.nonzero(mask)):
        a, b, c, d = (2*x, 2*y), (2*x+1, 2*y), (2*x+1, 2*y+1), (2*x, 2*y+1)
        add(a, b); add(b, c); add(c, d); add(d, a)
    for (y0, x0), (y1, x1) in edges:
        if y0 == y1:  # horizontal tree edge
            x = min(x0, x1); y = y0
            rem((2*x+1, 2*y), (2*x+1, 2*y+1))
            rem((2*x+2, 2*y), (2*x+2, 2*y+1))
            add((2*x+1, 2*y), (2*x+2, 2*y))
            add((2*x+1, 2*y+1), (2*x+2, 2*y+1))
        else:
            y = min(y0, y1); x = x0
            rem((2*x, 2*y+1), (2*x+1, 2*y+1))
            rem((2*x, 2*y+2), (2*x+1, 2*y+2))
            add((2*x, 2*y+1), (2*x, 2*y+2))
            add((2*x+1, 2*y+1), (2*x+1, 2*y+2))
    seen = set()
    cycles = []
    for s in adj:
        if s in seen:
            continue
        cyc = [s]; seen.add(s)
        prev, cur = None, s
        while True:
            nb = [p for p in adj[cur] if p != prev]
            n = nb[0]
            if n == s:
                break
            cyc.append(n); seen.add(n)
            prev, cur = cur, n
        cycles.append(np.array(cyc, dtype=float))
    return cycles


def drop_collinear(c):
    d1 = c - np.roll(c, 1, 0)
    d2 = np.roll(c, -1, 0) - c
    cross = d1[:, 0]*d2[:, 1] - d1[:, 1]*d2[:, 0]
    return c[np.abs(cross) > 1e-9]


def resample(c, step):
    seg = np.roll(c, -1, 0) - c
    L = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0], np.cumsum(L)])
    total = cum[-1]
    n = max(8, int(round(total / step)))
    t = np.linspace(0, total, n, endpoint=False)
    k = np.searchsorted(cum, t, side='right') - 1
    f = ((t - cum[k]) / np.maximum(L[k], 1e-12))[:, None]
    return c[k] + seg[k] * f


def chaikin(c, n=2):
    for _ in range(n):
        q = 0.75*c + 0.25*np.roll(c, -1, 0)
        r = 0.25*c + 0.75*np.roll(c, -1, 0)
        c = np.empty((2*len(c), 2)); c[0::2] = q; c[1::2] = r
    return c


def noise_warp(cycles, shape_fine, rng, sigma=10, amp=0.35):
    """Smooth displacement field. amp is the max field gradient (keep < 0.5 to
    avoid crossings)."""
    h, w = shape_fine
    fields = []
    for _ in range(2):
        f = ndimage.gaussian_filter(rng.standard_normal((h+3, w+3)), sigma, mode='wrap')
        gy, gx = np.gradient(f)
        f *= amp / max(np.abs(gx).max(), np.abs(gy).max())
        fields.append(f)
    out = []
    for c in cycles:
        coords = [c[:, 1], c[:, 0]]
        dx = ndimage.map_coordinates(fields[0], coords, order=1)
        dy = ndimage.map_coordinates(fields[1], coords, order=1)
        out.append(c + np.stack([dx, dy], 1))
    return out


def relax(cycles, iters=60, radius=1.0, step=0.25, smooth=0.3, skip=2):
    """Short-range repulsion between non-adjacent points plus Laplacian
    smoothing, to even out trace pitch and make the layout look organic."""
    sizes = [len(c) for c in cycles]
    offs = np.concatenate([[0], np.cumsum(sizes)])
    P = np.concatenate(cycles)
    cid = np.repeat(np.arange(len(cycles)), sizes)
    pos = np.concatenate([np.arange(s) for s in sizes])
    sz = np.repeat(sizes, sizes)
    prv = np.concatenate([o + (np.arange(s) - 1) % s for o, s in zip(offs, sizes)])
    nxt = np.concatenate([o + (np.arange(s) + 1) % s for o, s in zip(offs, sizes)])
    P0 = P.copy()
    for _ in range(iters):
        tree = cKDTree(P)
        pairs = tree.query_pairs(radius, output_type='ndarray')
        i, j = pairs[:, 0], pairs[:, 1]
        dpos = np.abs(pos[i] - pos[j]); dpos = np.minimum(dpos, sz[i] - dpos)
        keep = (cid[i] != cid[j]) | (dpos > skip)
        i, j = i[keep], j[keep]
        d = P[i] - P[j]
        dist = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)
        f = ((radius - dist) / dist)[:, None] * d
        F = np.zeros_like(P)
        np.add.at(F, i, f); np.add.at(F, j, -f)
        lap = 0.5*(P[prv] + P[nxt]) - P
        dP = step*F + smooth*lap
        n = np.hypot(dP[:, 0], dP[:, 1])[:, None]
        P = P + dP * np.minimum(1, 0.08 / np.maximum(n, 1e-9))  # cap per-step move
        P += 0.02*(P0 - P)  # weak tether keeps the overall layout in place
    return [P[a:b] for a, b in zip(offs[:-1], offs[1:])]


def generate(mask, seed=0, flow=0.0, flow_sigma=6.0, edge_width=4.0, warp=True, relax_iters=40, warp_sigma=10, warp_amp=0.35,
             rounding=2):
    """mask: bool array [y, x] of coarse cells. Returns list of closed (N,2)
    polylines in fine units (fine grid = 2x coarse)."""
    rng = np.random.default_rng(seed)
    if flow > 0:
        theta = flow_field(mask, rng, flow_sigma, edge_width)
        edges = flow_tree(mask, rng, theta, flow)
    else:
        edges = wilson_ust(mask, rng)
    cycles = [drop_collinear(c) for c in tree_to_cycles(mask, edges)]
    cycles = [c + 0.5 for c in cycles]  # centre traces in fine cells
    if relax_iters:
        cycles = [resample(c, 0.34) for c in cycles]
        cycles = relax(cycles, iters=relax_iters)
    else:
        cycles = [resample(c, 0.5) for c in cycles]
    if warp:
        # applied last: a displacement field with gradient < 1 is injective,
        # so it cannot introduce crossings
        cycles = noise_warp(cycles, (2*mask.shape[0], 2*mask.shape[1]), rng,
                            warp_sigma, warp_amp)
    return [chaikin(c, rounding) for c in cycles]


def simplify(c, tol=0.03):
    """Greedy decimation for smaller SVGs: repeatedly drop points whose
    removal moves the curve by less than tol (in input units)."""
    keep = np.ones(len(c), bool)
    for _ in range(4):
        idx = np.nonzero(keep)[0]
        if len(idx) < 8:
            break
        p, a, b = c[idx], c[np.roll(idx, 1)], c[np.roll(idx, -1)]
        ab = b - a
        n = np.maximum(np.hypot(ab[:, 0], ab[:, 1]), 1e-9)
        dev = np.abs(ab[:, 0]*(p - a)[:, 1] - ab[:, 1]*(p - a)[:, 0]) / n
        cand = dev < tol
        cand[1::2] = False  # never drop two neighbours in one pass
        keep[idx[cand]] = False
    return c[keep]


def svg_path(cycles, scale, offset=(0, 0), prec=1):
    parts = []
    for c in cycles:
        p = simplify(c*scale, tol=0.12) + np.asarray(offset)
        s = 'M' + ' L'.join(f'{x:.{prec}f} {y:.{prec}f}' for x, y in p) + 'Z'
        parts.append(s)
    return ' '.join(parts)
