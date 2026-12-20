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
    footer.querySelector(".num").textContent = (Reveal.getSlidePastCount() + 1) + " / " + Reveal.getTotalSlides();
    footer.querySelector(".prev").disabled = Reveal.isFirstSlide() && !Reveal.availableFragments().prev;
    footer.querySelector(".next").disabled = Reveal.isLastSlide() && !Reveal.availableFragments().next;
  }
  if (footer) {
    footer.querySelector(".prev").addEventListener("click", () => Reveal.prev());
    footer.querySelector(".next").addEventListener("click", () => Reveal.next());
  }
  Reveal.on("ready", () => { layoutFooter(); updateFooter(); });
  Reveal.on("slidechanged", updateFooter);
  Reveal.on("fragmentshown", updateFooter);
  Reveal.on("fragmenthidden", updateFooter);
  Reveal.on("resize", layoutFooter);

  // For screenshots and tests
  window.deckAnimations = instances;
})();
