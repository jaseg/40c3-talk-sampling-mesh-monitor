"""Etched-copper model for the tamper-mesh renders (units: mm).

A subtractively etched 1 oz trace is not a rectangle:
  * the etchant undercuts the resist, so the top is narrower than the foot
    (etch factor ~3: ~12 um undercut per side for 35 um copper), with a flared
    foot, a steep flank and a rounded top shoulder;
  * the foot edge wanders by a micron or two (resist edge roughness, grain
    boundaries in the foil), and the undercut varies along the edge;
  * there are occasional mouse bites (resist pin-holes, scratches) and spurs
    (resist residue, under-etched specks);
  * the top is micro-etched / brushed, with sub-micron relief;
  * the foil's treated underside is a field of nodules keyed into the resin.

The trace is represented as a height field H(x, y) on a 1 um grid over the
undistorted layout, plus the footprint polygon where H > 0.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, MultiPolygon
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
import contourpy

DX = 0.001          # raster pitch, mm
UNDERCUT = 0.012    # mean undercut per side at the top surface, mm


def _field(rng, shape, sigma_px, amp):
    f = gaussian_filter(rng.standard_normal(shape).astype(np.float32), sigma_px)
    return f * (amp / (f.std() + 1e-12))


class EtchedLayer:
    def __init__(self, cu_full, bounds, thickness, seed):
        rng = np.random.default_rng(seed)
        self.T = thickness
        self.x0, self.y0, x1, y1 = bounds
        xs = np.arange(self.x0, x1 + DX, DX)
        ys = np.arange(self.y0, y1 + DX, DX)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        inside = shapely.contains_xy(cu_full, X, Y)
        del X, Y
        d = (distance_transform_edt(inside) - distance_transform_edt(~inside)).astype(np.float32) * DX
        shape = d.shape

        # foot-edge wander: long-wavelength meander plus fine grain roughness
        d += _field(rng, shape, 18.0, 0.0012) + _field(rng, shape, 2.5, 0.0004)

        # mouse bites and spurs, scattered along the drawn edges
        edge = np.argwhere(np.abs(d) < 0.0015)
        edge_len_mm = len(edge) * DX * DX / 0.003
        r = np.arange(-15, 16)
        RR = (r[:, None] ** 2 + r[None, :] ** 2) * DX * DX
        for kind, rate, depth, size in (("bite", 1.2, (0.003, 0.008), (0.003, 0.007)),
                                        ("spur", 0.6, (0.002, 0.005), (0.002, 0.005))):
            n = rng.poisson(rate * edge_len_mm)
            for i, j in edge[rng.integers(0, len(edge), n)]:
                if i < 15 or j < 15 or i >= shape[0] - 16 or j >= shape[1] - 16:
                    continue
                s = rng.uniform(*size)
                bump = rng.uniform(*depth) * np.exp(-RR / (2 * s * s))
                sl = (slice(i - 15, i + 16), slice(j - 15, j + 16))
                d[sl] += bump if kind == "spur" else -bump
        self.d = d

        # flank: undercut varies along the edge; flared foot, steep flank, round shoulder
        u = UNDERCUT + _field(rng, shape, 12.0, 0.0025)
        u = np.clip(u, 0.006, 0.020)
        t = np.clip(d / u, 0.0, 1.0)
        s = t * t * (3.0 - 2.0 * t)
        H = self.T * s ** 0.7
        # micro-etched top: sub-micron relief, only where the copper is full height
        H += t ** 4 * _field(rng, shape, 1.5, 0.00025)
        H[d <= 0] = 0.0
        self.H = H.astype(np.float32)
        # treated (matte) foil side: nodular teeth keyed into the laminate, Rz ~ 4 um
        tooth = _field(rng, shape, 1.2, 0.0012) + _field(rng, shape, 4.0, 0.0006)
        self.tooth = np.clip(tooth + 0.0012, 0.0, 0.0045).astype(np.float32)

    def add_drill_burr(self, hx, hy, r, seed, height=0.004, width=0.008):
        """Copper dragged up into a ragged lip at the drill entry/exit."""
        rng = np.random.default_rng(seed)
        nx, ny = self.H.shape
        cx, cy = (hx - self.x0) / DX, (hy - self.y0) / DX
        n = int((r + width) / DX) + 2
        i0, i1 = max(int(cx) - n, 0), min(int(cx) + n, nx)
        j0, j1 = max(int(cy) - n, 0), min(int(cy) + n, ny)
        I, J = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1), indexing="ij")
        px, py = self.x0 + I * DX - hx, self.y0 + J * DX - hy
        rho = np.hypot(px, py) - r
        th = np.arctan2(py, px)
        wob = np.zeros_like(th)
        for k in range(3, 40):
            wob += rng.normal() / k * np.cos(k * th + rng.uniform(0, 2 * np.pi))
        wob = np.clip(0.5 + 0.5 * wob / np.abs(wob).max(), 0, 1)
        lip = height * wob * np.clip(1 - rho / (width * (0.5 + wob)), 0, 1) ** 2
        lip[rho < 0] = 0
        sub = self.H[i0:i1, j0:j1]
        sub += np.where(sub > 0.5 * self.T, lip, 0).astype(np.float32)

    def footprint(self):
        """Polygon(s) where copper exists (d > 0)."""
        if getattr(self, "_foot", None) is None:
            self._foot = self._footprint()
        return self._foot

    def _footprint(self):
        nx, ny = self.d.shape
        xs = self.x0 + np.arange(nx) * DX
        ys = self.y0 + np.arange(ny) * DX
        gen = contourpy.contour_generator(ys, xs, self.d, fill_type="OuterOffset")
        polys = []
        for pts, offs in zip(*gen.filled(0.0, 1e9)):
            rings = [pts[offs[k]:offs[k + 1]][:, ::-1] for k in range(len(offs) - 1)]
            p = Polygon(rings[0], rings[1:]).buffer(0)
            if p.area > 1e-8:
                polys.append(p)
        return shapely.simplify(MultiPolygon([q for p in polys for q in getattr(p, "geoms", [p])]), 0.0002)

    def tooth_depth(self, x, y):
        return map_coordinates(self.tooth, [(np.asarray(x) - self.x0) / DX, (np.asarray(y) - self.y0) / DX],
                               order=1, mode="nearest")

    def height(self, x, y):
        return map_coordinates(self.H, [(np.asarray(x) - self.x0) / DX, (np.asarray(y) - self.y0) / DX],
                               order=1, mode="nearest")
