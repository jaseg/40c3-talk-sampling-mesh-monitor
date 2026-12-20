// Animated security-mesh slide background: a precomputed yanartas-pillowbox mesh
// (meshes/*.js) drawn dim, with a few muted pulses chasing along its traces and
// leaving fading trails behind. No keep-outs: content sits on top and relies on
// contrast.
//
//   const bg = meshBackground(canvas, MESHES.p14n2, { pulses: 4 });
//   bg.stop();
(function () {
  const DEFAULTS = {
    background: '#15111d',
    traceColor: '#2c2538',     // the mesh itself: barely above the #15111d background
    traceWidth: null,          // px at 1920x1080; null: pitch / 4 (trace:space 1:3)
    pulseColor: [126, 178, 170], // muted sage/teal, contrasting with the warm palette
    pulseAlpha: 0.55,
    pulses: 4,
    speed: [140, 260],         // px/s along the trace, at 1920x1080
    trail: 520,                // px of fading trail behind each pulse
    life: [9, 16],             // s a pulse lives before it fades and respawns elsewhere
    still: false,              // true: draw one still frame (e.g. for prefers-reduced-motion)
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

    function rand(a, b) { return a + Math.random() * (b - a); }

    function spawn(p) {
      // pick a trace weighted by length, a random place and direction on it
      let r = Math.random() * total, k = 0;
      while (r > lens[k]) { r -= lens[k]; k++; }
      p.net = k; p.pos = r; p.dir = Math.random() < 0.5 ? -1 : 1;
      p.speed = rand(o.speed[0], o.speed[1]);
      p.age = 0; p.life = rand(o.life[0], o.life[1]);
      return p;
    }
    // stagger the first pulses so they don't all appear at once
    const pulses = Array.from({ length: o.pulses }, () => {
      const p = spawn({}); p.age = -Math.random() * 4; return p;
    });

    function layout() {
      const dpr = window.devicePixelRatio || 1;
      const cw = canvas.clientWidth || W, ch = canvas.clientHeight || H;
      canvas.width = Math.round(cw * dpr); canvas.height = Math.round(ch * dpr);
      scale = Math.max(canvas.width / W, canvas.height / H); // cover
      ox = (canvas.width - W * scale) / 2; oy = (canvas.height - H * scale) / 2;
      base.width = canvas.width; base.height = canvas.height;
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

    function drawPulse(p) {
      const n = nets[p.net], len = lens[p.net];
      // envelope: fade in over 1.5 s, out over the last 2 s of its life
      const env = Math.max(0, Math.min(1, p.age / 1.5, (p.life - p.age) / 2));
      if (env <= 0) return;
      const pts = Math.round(o.trail / step), chunks = 24, per = Math.ceil(pts / chunks);
      const [r, g, bl] = o.pulseColor;
      for (let c = 0; c < chunks; c++) {
        const a = o.pulseAlpha * env * Math.pow(1 - c / chunks, 1.6);
        ctx.strokeStyle = `rgba(${r},${g},${bl},${a.toFixed(3)})`;
        ctx.lineWidth = tw * 1.1;
        ctx.beginPath();
        for (let j = 0; j <= per; j++) {
          let i = Math.round(p.pos) - p.dir * (c * per + j);
          if (i < 0 || i >= len) break; // traces end at the (hidden) exit cell
          const x = n[2 * i], y = n[2 * i + 1];
          j ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        }
        ctx.stroke();
      }
      // a soft head
      const i = Math.round(p.pos);
      if (i >= 0 && i < len) {
        ctx.fillStyle = `rgba(${r},${g},${bl},${(0.35 * env).toFixed(3)})`;
        ctx.beginPath(); ctx.arc(n[2 * i], n[2 * i + 1], tw * 2.2, 0, 2 * Math.PI); ctx.fill();
      }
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
      for (const p of pulses) {
        p.age += dt;
        if (p.age > 0) p.pos += p.dir * p.speed * dt / step;
        if (p.age > p.life || p.pos < 0 || p.pos >= lens[p.net]) { spawn(p); continue; }
        drawPulse(p);
      }
      if (!reduced && running) schedule();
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
    if (reduced) pulses.forEach((p) => { p.age = p.life / 2; });
    schedule();
    return {
      stop() {
        running = false; cancelAnimationFrame(raf); clearTimeout(timer);
        ro ? ro.disconnect() : window.removeEventListener('resize', layout);
      },
      // for rendering stills/videos: advance by dt seconds and draw
      step(dt) { last = 0; for (const p of pulses) { p.age += dt; p.pos += p.age > 0 ? p.dir * p.speed * dt / step : 0; } frame(0); },
      pulses,
    };
  }
  window.meshBackground = meshBackground;
})();
