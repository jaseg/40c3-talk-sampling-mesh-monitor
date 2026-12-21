// Deck setup: reveal.js plus the canvas animations embedded on their slides.
(function () {
  "use strict";


  const deckScale = () => (Reveal.getScale ? Reveal.getScale() : 1);
  const instances = [];   // { slide, anim, kind }

  function mountAll() {
    document.querySelectorAll(".anim[data-anim]").forEach((root) => {
      const kind = root.dataset.anim;
      const factory = window.DeckAnimations && window.DeckAnimations[kind];
      if (!factory) { console.warn("animation not loaded:", kind); return; }
      const anim = factory(root, deckScale);
      instances.push({ slide: root.closest("section"), anim, kind });
      if (anim.toggle) root.querySelector("canvas").addEventListener("click", () => anim.toggle());
    });
  }

  // TDR animations start paused; the slide's one fragment (next press) or a
  // click on the drawing starts them.
  const animStarted = (slide) => slide.querySelectorAll(".anim-steps .fragment.visible").length > 0;

  // Number of ETS stage fragments currently shown on its slide -> stage 1..4
  function etsStage(slide) {
    return 1 + slide.querySelectorAll(".ets-steps .fragment.visible").length;
  }

  function sync() {
    const current = Reveal.getCurrentSlide();
    for (const it of instances) {
      if (it.slide === current) {
        if (it.kind === "ets") it.anim.start(etsStage(it.slide));
        else { it.anim.start(); if (animStarted(it.slide)) it.anim.play(); }
      } else {
        it.anim.stop();
      }
    }
  }

  function onFragment() {
    const current = Reveal.getCurrentSlide();
    for (const it of instances) {
      if (it.slide !== current) continue;
      if (it.kind === "ets") it.anim.setStage(etsStage(it.slide));
      else if (animStarted(it.slide)) it.anim.play();
      else { it.anim.stop(); it.anim.start(); }
    }
  }

  Reveal.on("ready", () => { mountAll(); sync(); });
  Reveal.on("slidechanged", sync);
  Reveal.on("fragmentshown", onFragment);
  Reveal.on("fragmenthidden", onFragment);
  Reveal.on("resize", () => {
    for (const it of instances) if (it.slide === Reveal.getCurrentSlide()) it.anim.resize();
  });

  // Preload: fetch and decode every image of the deck behind a loading screen, so that
  // later slides don't pop in over a slow connection. Gives up waiting after 60 s.
  const preloaded = [];
  (function preload() {
    const urls = new Set();
    document.querySelectorAll(".reveal img[src]").forEach(el => urls.add(el.src));
    document.querySelectorAll(".reveal image").forEach(el => {
      const u = el.getAttribute("href") || el.getAttribute("xlink:href");
      if (u) urls.add(new URL(u, document.baseURI).href);
    });
    if (!urls.size) return;
    const overlay = document.createElement("div");
    overlay.className = "preload";
    overlay.innerHTML = '<div class="preload-box"><p>Loading slides</p><div class="preload-bar"><span></span></div>' +
      '<p class="preload-count"></p></div>';
    document.body.appendChild(overlay);
    const bar = overlay.querySelector(".preload-bar span"), count = overlay.querySelector(".preload-count");
    let done = 0;
    const tick = () => {
      bar.style.width = (100 * done / urls.size) + "%";
      count.textContent = done + " / " + urls.size;
    };
    tick();
    const finish = () => { overlay.classList.add("done"); setTimeout(() => overlay.remove(), 400); };
    const timer = setTimeout(finish, 60000);
    Promise.all([...urls].map(u => {
      const im = new Image();
      preloaded.push(im);
      im.src = u;
      return im.decode().catch(() => {}).then(() => { done++; tick(); });
    })).then(() => { clearTimeout(timer); finish(); });
  })();

  Reveal.initialize({
    width: 1920,
    height: 1080,
    margin: 0,
    minScale: 0.1,
    maxScale: 4,
    center: false,
    hash: true,
    controls: false,
    progress: true,
    slideNumber: false,
    transition: "none",
    scrollActivationWidth: null,   // keep the slide view on narrow phones (no automatic scroll view)
    backgroundTransition: "none",
    pdfSeparateFragments: false,
    plugins: window.RevealNotes ? [RevealNotes] : [],
  });

  // Footer: current slide's credit, slide number and arrows in one row,
  // laid over the bottom of the scaled slide box.
  const footer = document.querySelector(".deck-footer");
  function layoutFooter() {
    if (!footer) return;
    const box = document.querySelector(".reveal .slides").getBoundingClientRect();
    const host = document.querySelector(".reveal").getBoundingClientRect();
    const k = deckScale();
    footer.style.setProperty("--k", k);
    document.querySelector(".reveal").style.setProperty("--deck-k", k);
    footer.style.left = (box.left - host.left) + "px";
    footer.style.width = box.width + "px";
    footer.style.height = (96 * k) + "px";
    footer.style.top = (box.bottom - host.top - 96 * k) + "px";
  }
  function updateFooter() {
    if (!footer) return;
    const slide = Reveal.getCurrentSlide();
    const slot = footer.querySelector(".credit-slot");
    slot.textContent = "";
    for (const c of slide.querySelectorAll(".credit")) {
      const line = document.createElement("div");
      const lbl = document.createElement("span");
      lbl.className = "lbl";
      lbl.textContent = c.classList.contains("ref") ? "Reference:" : "Image credit:";
      line.append(lbl, ...Array.from(c.childNodes, (n) => n.cloneNode(true)));
      slot.append(line);
    }
    // animation slides: one dot per step (fragment), filled once that step is shown
    const steps = footer.querySelector(".steps");
    const frags = slide.classList.contains("anim-slide") ? slide.querySelectorAll(".fragment") : [];
    steps.textContent = "";
    for (const f of frags) {
      const dot = document.createElement("i");
      if (f.classList.contains("visible")) dot.className = "on";
      steps.append(dot);
    }
    footer.querySelector(".num").textContent = (Reveal.getSlidePastCount() + 1) + " / " + Reveal.getTotalSlides();
    footer.querySelector(".prev").disabled = Reveal.isFirstSlide() && !Reveal.availableFragments().prev;
    footer.querySelector(".next").disabled = Reveal.isLastSlide() && !Reveal.availableFragments().next;
  }
  if (footer) {
    footer.querySelector(".prev").addEventListener("click", () => Reveal.prev());
    footer.querySelector(".next").addEventListener("click", () => Reveal.next());
  }
  // Remember the current slide and reopen there on reload, also where the URL
  // carries no #/slide hash. Uses whichever storage the browser allows.
  const SLIDE_KEY = "deck-40c3-tdr-slide";
  const stores = [() => window.localStorage, () => window.sessionStorage];
  function saveSlide() {
    const v = JSON.stringify(Reveal.getIndices());
    for (const st of stores) { try { st().setItem(SLIDE_KEY, v); } catch (e) { /* blocked */ } }
    try { window.name = SLIDE_KEY + "=" + v; } catch (e) { /* blocked */ }
  }
  function loadSlide() {
    for (const st of stores) { try { const v = st().getItem(SLIDE_KEY); if (v) return JSON.parse(v); } catch (e) { /* blocked */ } }
    try { if (window.name.startsWith(SLIDE_KEY + "=")) return JSON.parse(window.name.slice(SLIDE_KEY.length + 1)); } catch (e) { /* bad value */ }
    return null;
  }
  Reveal.on("ready", () => {
    const saved = !/^#\/./.test(location.hash) && loadSlide();
    if (saved && saved.h > 0) Reveal.slide(saved.h, saved.v, saved.f);
    Reveal.on("slidechanged", saveSlide);
    Reveal.on("fragmentshown", saveSlide);
    Reveal.on("fragmenthidden", saveSlide);
  });

  // Keep a margin around the slide unless the screen has (nearly) the slide's 16:9 shape,
  // so that on phones in portrait the slide doesn't touch the screen edges.
  function fitMargin() {
    const a = window.innerWidth / window.innerHeight, m = Math.abs(a / (16 / 9) - 1) > 0.08 ? 0.04 : 0;
    if (Reveal.getConfig().margin !== m) Reveal.configure({ margin: m });
  }
  Reveal.on("ready", fitMargin);
  window.addEventListener("resize", fitMargin);

  Reveal.on("ready", () => { layoutFooter(); updateFooter(); });
  Reveal.on("slidechanged", updateFooter);
  Reveal.on("fragmentshown", updateFooter);
  Reveal.on("fragmenthidden", updateFooter);
  Reveal.on("resize", layoutFooter);

  // Animated security-mesh background (from the design exploration) on the title slide
  // and the chapter title cards. Only the current slide's canvas runs; it is drawn at
  // the deck's on-screen scale. Print and reduced-motion get one still frame.
  const meshSlides = [];
  let meshLive = null;
  function meshSync() {
    if (!window.meshBackground || !window.MESHES) return;
    const cur = Reveal.getCurrentSlide();
    const hit = meshSlides.find((m) => m.slide === cur);
    if (meshLive && meshLive !== hit) {
      meshLive.bg.stop(); meshLive.bg = null; meshLive.canvas.width = meshLive.canvas.height = 1; meshLive = null;
    }
    if (hit && !hit.bg) {
      const printing = document.documentElement.classList.contains("print-pdf") || /print-pdf/.test(location.search);
      const still = printing || (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
      hit.bg = meshBackground(hit.canvas, MESHES.p14n2, {
        still,
        // monochrome pulses: the muted grey-teal from before the design's hue gradient
        gradientStops: ["rgb(112,150,148)", "rgb(112,150,148)"],
        pixelRatio: () => Math.min(2, (window.devicePixelRatio || 1) * (printing ? 1 : Reveal.getScale())),
      });
      meshLive = hit;
    }
  }
  Reveal.on("ready", () => {
    for (const slide of document.querySelectorAll(".reveal .slides section.title-slide, .reveal .slides section.section-slide, .reveal .slides section.qa-slide")) {
      const canvas = document.createElement("canvas");
      canvas.className = "mesh-bg"; canvas.setAttribute("aria-hidden", "true");
      slide.prepend(canvas);
      meshSlides.push({ slide, canvas, bg: null });
    }
    meshSync();
  });
  Reveal.on("slidechanged", meshSync);
  Reveal.on("resize", () => { if (meshLive) { meshLive.bg.stop(); meshLive.bg = null; meshLive = null; meshSync(); } });

  // For screenshots and tests
  window.deckAnimations = instances;

  // Image viewer: tap or click an image to open it full screen. Pinch or scroll to
  // zoom, drag to pan, double-tap to toggle zoom, tap the background or press Esc to close.
  // Does its own zooming, so it also works where the page itself can't be pinch-zoomed.
  (function viewer() {
    const box = document.createElement("div");
    box.className = "viewer";
    box.innerHTML = '<img alt=""><button class="viewer-close" aria-label="Close">×</button>';
    document.body.appendChild(box);
    const img = box.querySelector("img");
    let k = 1, x = 0, y = 0;
    const pts = new Map();
    let start = null, lastTap = 0, moved = false;
    const apply = () => { img.style.transform = `translate(${x}px, ${y}px) scale(${k})`; };
    const reset = () => { k = 1; x = 0; y = 0; apply(); };
    const open = (src, alt) => { img.src = src; img.alt = alt || ""; reset(); box.classList.add("open"); };
    const close = () => { box.classList.remove("open"); pts.clear(); };
    const zoomAt = (nk, cx, cy) => {
      nk = Math.min(8, Math.max(1, nk));
      const r = box.getBoundingClientRect(), ox = cx - r.width / 2, oy = cy - r.height / 2;
      x = ox - (ox - x) * nk / k; y = oy - (oy - y) * nk / k; k = nk;
      if (k === 1) { x = 0; y = 0; }
      apply();
    };
    document.querySelector(".reveal .slides").addEventListener("click", (e) => {
      const t = e.target.closest("img");
      if (t && !t.closest(".anim, .logos")) { e.preventDefault(); open(t.currentSrc || t.src, t.alt); }
    });
    box.querySelector(".viewer-close").addEventListener("click", close);
    box.addEventListener("keydown", (e) => e.stopPropagation());
    document.addEventListener("keydown", (e) => {
      if (!box.classList.contains("open")) return;
      e.stopImmediatePropagation();   // no slide navigation while the viewer is open
      if (e.key === "Escape") close();
    }, true);
    box.addEventListener("wheel", (e) => { e.preventDefault(); zoomAt(k * Math.exp(-e.deltaY / 300), e.clientX, e.clientY); },
      { passive: false });
    box.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".viewer-close")) return;
      box.setPointerCapture(e.pointerId);
      pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
      moved = false;
      start = { k, x, y, pts: new Map([...pts].map(([i, p]) => [i, { ...p }])) };
    });
    box.addEventListener("pointermove", (e) => {
      if (!pts.has(e.pointerId)) return;
      pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
      const cur = [...pts.values()], st = [...start.pts.values()];
      if (cur.length >= 2 && st.length >= 2) {
        const d0 = Math.hypot(st[0].x - st[1].x, st[0].y - st[1].y);
        const d1 = Math.hypot(cur[0].x - cur[1].x, cur[0].y - cur[1].y);
        const c0 = { x: (st[0].x + st[1].x) / 2, y: (st[0].y + st[1].y) / 2 };
        const c1 = { x: (cur[0].x + cur[1].x) / 2, y: (cur[0].y + cur[1].y) / 2 };
        k = start.k; x = start.x; y = start.y;
        zoomAt(start.k * d1 / d0, c0.x, c0.y);
        x += c1.x - c0.x; y += c1.y - c0.y; apply();
        moved = true;
      } else if (cur.length === 1 && st.length === 1) {
        const dx = cur[0].x - st[0].x, dy = cur[0].y - st[0].y;
        if (Math.hypot(dx, dy) > 6) moved = true;
        if (k > 1) { x = start.x + dx; y = start.y + dy; apply(); }
      }
    });
    const up = (e) => {
      if (!pts.has(e.pointerId)) return;
      pts.delete(e.pointerId);
      start = { k, x, y, pts: new Map([...pts].map(([i, p]) => [i, { ...p }])) };
      if (pts.size || moved || e.type === "pointercancel") return;
      const now = Date.now();
      if (now - lastTap < 300) { zoomAt(k > 1 ? 1 : 2.5, e.clientX, e.clientY); lastTap = 0; }
      else {
        lastTap = now;
        const onImg = e.target === img;
        setTimeout(() => { if (lastTap === now && !onImg && k === 1) close(); }, 300);
      }
    };
    box.addEventListener("pointerup", up);
    box.addEventListener("pointercancel", up);
  })();
})();
