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
    });
  }

  // Number of ETS stage fragments currently shown on its slide -> stage 1..4
  function etsStage(slide) {
    return 1 + slide.querySelectorAll(".ets-steps .fragment.visible").length;
  }

  function sync() {
    const current = Reveal.getCurrentSlide();
    for (const it of instances) {
      if (it.slide === current) {
        if (it.kind === "ets") it.anim.start(etsStage(it.slide));
        else it.anim.start();
      } else {
        it.anim.stop();
      }
    }
  }

  function onFragment() {
    const current = Reveal.getCurrentSlide();
    for (const it of instances) {
      if (it.slide === current && it.kind === "ets") it.anim.setStage(etsStage(it.slide));
    }
  }

  Reveal.on("ready", () => { mountAll(); sync(); });
  Reveal.on("slidechanged", sync);
  Reveal.on("fragmentshown", onFragment);
  Reveal.on("fragmenthidden", onFragment);
  Reveal.on("resize", () => {
    for (const it of instances) if (it.slide === Reveal.getCurrentSlide()) it.anim.resize();
  });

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
    slideNumber: "c/t",
    transition: "fade",
    transitionSpeed: "fast",
    backgroundTransition: "none",
    pdfSeparateFragments: false,
    plugins: window.RevealNotes ? [RevealNotes] : [],
  });

  // For screenshots and tests
  window.deckAnimations = instances;
})();
