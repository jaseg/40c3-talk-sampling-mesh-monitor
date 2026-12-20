"""Precompute full-slide isotropic meshes with the real yanartas-pillowbox generator
(space-filling-curve algorithm, `sfc.generate`) for the animated slide background.

Run from a yanartas-pillowbox-generator checkout (after `uv sync`):

    uv run python /path/to/precompute.py OUTDIR

Coordinates are generated in "mm" on a 192 x 108 area (slightly overscanned past the
slide edges, with the mesh's exit cell hidden below the bottom edge) and written in
1920 x 1080 slide pixels, resampled to an even step so the animation can index the
traces by arc length directly.
"""
import json
import sys
import time

import numpy as np
import shapely
from yanartas_pillowbox import sfc
from yanartas_pillowbox.mesh import DOWN

W, H = 192.0, 108.0  # mm; 1 mm = 10 slide px
SCALE = 10.0
STEP = 2.0  # px between resampled points
OVERSCAN = 2.0  # mm the mesh runs on past the slide edges

# name: (pitch in mm = trace + space, traces per ribbon, seed)
VARIANTS = {
    'p10n2': (1.0, 2, 'slide-a'),
    'p10n4': (1.0, 4, 'slide-b'),
    'p14n2': (1.4, 2, 'slide-c'),
    'p14n4': (1.4, 4, 'slide-d'),
}


def resample(xy, step):
    seg = np.diff(xy, axis=0)
    L = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0], np.cumsum(L)])
    t = np.arange(0, cum[-1], step)
    return np.stack([np.interp(t, cum, xy[:, 0]), np.interp(t, cum, xy[:, 1])], 1)


def main(outdir):
    for name, (pitch, traces, seed) in VARIANTS.items():
        t0 = time.time()
        c = 2 * traces * pitch
        mask = shapely.box(-OVERSCAN, -OVERSCAN, W + OVERSCAN, H + OVERSCAN)
        mesh = sfc.generate(mask, (W / 2 - c / 2, H + OVERSCAN - c), DOWN, traces, pitch, seed=seed)
        nets = [resample(np.asarray(t) * SCALE, STEP) for t in mesh.traces]
        # half-pixel integers keep the data files small
        flat = [np.round(n * 2).astype(int).ravel().tolist() for n in nets]
        meta = dict(name=name, pitch=pitch * SCALE, traces=traces, seed=seed, step=STEP,
                    width=1920, height=1080, unreached=mesh.unreached)
        with open(f'{outdir}/{name}.js', 'w') as f:
            f.write('(window.MESHES=window.MESHES||{})[%s]=%s;\n' % (
                json.dumps(name), json.dumps(dict(meta, nets=flat), separators=(',', ':'))))
        print(name, f'{time.time() - t0:.1f}s', sum(len(n) for n in nets), 'points', file=sys.stderr)


if __name__ == '__main__':
    main(sys.argv[1])
