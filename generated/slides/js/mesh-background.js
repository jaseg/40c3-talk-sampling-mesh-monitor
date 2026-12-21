// Copied from the design exploration (branch claude/project-thread-fuliw7,
// generated/mesh-designs/ypg-background). Deck change: the pixelRatio option, so the
// canvas resolution follows the deck's on-screen scale instead of the 1920x1080 slide.
//
// Animated security-mesh slide background: a precomputed yanartas-pillowbox mesh
// (meshes/*.js) drawn dim, with muted pulses chasing along its traces, each
// trailing off symmetrically on both sides. No keep-outs: content sits on top and relies on
// contrast.
//
//   const bg = meshBackground(canvas, MESHES.p14n2, { pulses: 48 });
//   bg.stop();
(function () {
  const DEFAULTS = {
    background: '#15111d',
    traceColor: '#2c2538',     // the mesh itself: barely above the #15111d background
    traceWidth: null,          // px at 1920x1080; null: pitch / 4 (trace:space 1:3)
    // the pulses' colour comes from a slide-wide gradient overlay, so hue follows x/y:
    // [x0, y0, x1, y1] in slide px and the stops (the deck's pastel accent palette)
    gradient: [0, 1080, 1920, 0],
    gradientStops: ['#f6abc5', '#f9c5a0', '#f3e3a4', '#a8e5d2', '#a2d1f5', '#babaf5'],
    pulseAlpha: 0.09,
    pulses: 48,
    speed: 60,                 // px/s along the trace, at 1920x1080
    trail: 520,                // px of fading trail per pulse, half on each side
    jitter: 0.15,              // random offset of each pulse, as a share of their spacing
    still: false,
    pixelRatio: null,          // function returning device px per canvas css px; null: devicePixelRatio              // true: draw one still frame (e.g. for prefers-reduced-motion)
  };

  function meshBackground(canvas, mesh, opts) {
    const o = Object.assign({}, DEFAULTS, opts || {});
    const W = mesh.width, H = mesh.height, step = mesh.step;
    const tw = o.traceWidth || mesh.pitch / 4;
    const nets = mesh.nets.map((a) => Float32Array.from(a, (v) => v / 2));
    const lens = nets.map((n) => n.length / 2);
    const total = lens.reduce((a, b) => a + b, 0);
    const ctx = canvas.getContext('2d');
    const base = document.createElement('canvas');
    let scale = 1, ox = 0, oy = 0, raf = 0, last = 0;
    const reduced = !!o.still;

    // All traces end to end are one long track (their ends meet at the hidden exit
    // cell). The pulses sit evenly spaced along it, the whole set shifted by a random
    // phase and each pulse by a little jitter, wrapping round modulo its length; they
    // all move at the same speed, so the spacing holds.
    const starts = [];
    lens.reduce((acc, l) => (starts.push(acc), acc + l), 0);
    const phase = Math.random() * total;
    const pulses = Array.from({ length: o.pulses }, (_, k) => ({
      pos: (phase + (k + (Math.random() * 2 - 1) * o.jitter) * total / o.pulses + total) % total,
    }));
    let age = 0;

    function locate(g) { // global point index -> [net, local index]
      let k = 0;
      while (k + 1 < starts.length && g >= starts[k + 1]) k++;
      return [k, g - starts[k]];
    }

    let tint = null;
    function layout() {
      const dpr = (o.pixelRatio && o.pixelRatio()) || window.devicePixelRatio || 1;
      const cw = canvas.clientWidth || W, ch = canvas.clientHeight || H;
      canvas.width = Math.round(cw * dpr); canvas.height = Math.round(ch * dpr);
      scale = Math.max(canvas.width / W, canvas.height / H); // cover
      ox = (canvas.width - W * scale) / 2; oy = (canvas.height - H * scale) / 2;
      base.width = canvas.width; base.height = canvas.height;
      const [x0, y0, x1, y1] = o.gradient;
      tint = ctx.createLinearGradient(x0, y0, x1, y1); // (in slide px: drawn under the slide transform)
      o.gradientStops.forEach((c, i, a) => tint.addColorStop(i / (a.length - 1), c));
      const b = base.getContext('2d');
      b.setTransform(scale, 0, 0, scale, ox, oy);
      b.strokeStyle = o.traceColor; b.lineWidth = tw;
      b.lineJoin = b.lineCap = 'round';
      for (const n of nets) {
        b.beginPath(); b.moveTo(n[0], n[1]);
        for (let i = 2; i < n.length; i += 2) b.lineTo(n[i], n[i + 1]);
        b.stroke();
      }
    }

    // All trails are drawn in a few batched strokes: each trail segment's brightness
    // falls off with its (sub-pixel) distance from the pulse's centre and is sorted
    // into one of LEVELS alpha levels; each level is one path, stroked once.
    const LEVELS = 32;
    function falloff(x) { return Math.exp(-4 * x * x) * (1 - x); } // x: 0 centre .. 1 tail
    function drawPulses(env) {
      const half = o.trail / 2;
      const paths = Array.from({ length: LEVELS }, () => new Path2D());
      for (const p of pulses) {
        const [k, i] = locate(Math.floor(p.pos));
        const n = nets[k], len = lens[k], f = p.pos - Math.floor(p.pos);
        if (i + 1 >= len) continue;
        // the centre, between points i and i + 1
        const cx = n[2 * i] + f * (n[2 * i + 2] - n[2 * i]);
        const cy = n[2 * i + 1] + f * (n[2 * i + 3] - n[2 * i + 1]);
        for (const d of [-1, 1]) {
          let px = cx, py = cy, dist = 0, lvl = -1, path = null;
          let j = d > 0 ? i + 1 : i; // first point beyond the centre this way
          let first = d > 0 ? (1 - f) * step : f * step;
          while (j >= 0 && j < len) {
            const seg = first; first = step;
            const mid = (dist + seg / 2) / half;
            if (mid >= 1) break;
            const l = Math.min(LEVELS - 1, Math.floor(falloff(mid) * LEVELS));
            if (l !== lvl) { lvl = l; path = paths[l]; path.moveTo(px, py); }
            px = n[2 * j]; py = n[2 * j + 1];
            path.lineTo(px, py);
            dist += seg; j += d;
          }
        }
      }
      // stroked with the slide-wide gradient itself, so hue follows x/y; each
      // level's brightness is its alpha
      ctx.lineWidth = tw;
      ctx.strokeStyle = tint;
      for (let l = 1; l < LEVELS; l++) {
        ctx.globalAlpha = o.pulseAlpha * env * (l + 0.5) / LEVELS;
        ctx.stroke(paths[l]);
      }
      ctx.globalAlpha = 1;
    }

    function frame(t) {
      const dt = last ? Math.min(0.1, (t - last) / 1000) : 0; last = t;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.fillStyle = o.background;
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(base, 0, 0);
      ctx.setTransform(scale, 0, 0, scale, ox, oy);
      ctx.lineJoin = 'round';
      ctx.lineCap = 'butt'; // (round caps would bead where the trail's chunks meet)
      advance(dt);
      const env = reduced ? 1 : Math.min(1, age / 1.5); // fade in on load
      drawPulses(env);
      if (!reduced && running) schedule();
    }
    function advance(dt) {
      age += dt;
      for (const p of pulses) p.pos = (p.pos + o.speed * dt / step) % total;
    }
    let running = true, timer = 0, rafSeen = false;
    function schedule() {
      raf = requestAnimationFrame((t) => { rafSeen = true; clearTimeout(timer); frame(t); });
      // (some embedded webviews never run rAF: fall back to a timer)
      if (!rafSeen) timer = setTimeout(() => { cancelAnimationFrame(raf); frame(performance.now()); }, 40);
    }

    layout();
    const ro = window.ResizeObserver ? new ResizeObserver(layout) : null;
    ro ? ro.observe(canvas) : window.addEventListener('resize', layout);
    schedule();
    return {
      stop() {
        running = false; cancelAnimationFrame(raf); clearTimeout(timer);
        ro ? ro.disconnect() : window.removeEventListener('resize', layout);
      },
      // for rendering stills/videos: advance by dt seconds and draw
      step(dt) { last = 0; advance(dt); frame(0); },
      pulses,
    };
  }
  window.meshBackground = meshBackground;
})();
