// Renders tools/tdr-build.js (first frame, no legend) to img/tdr-build.png
// with a transparent background. Usage: node tools/render_tdr_build.js
const path = require("path");
const { chromium } = require("playwright");
const here = __dirname;
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 3, viewport: { width: 1300, height: 800 } });
  // A file page, so that theme.css can load the vendored Inter font.
  const tmp = path.join(require("os").tmpdir(), "render_tdr_build.html");
  require("fs").writeFileSync(tmp, `<!DOCTYPE html><link rel="stylesheet" href="file://${path.join(here, "..", "css", "theme.css")}">
    <body style="margin:0;background:transparent">
    <div id="r" data-static="1"><div class="anim-stage" style="width:1200px;height:600px"><canvas></canvas></div>
    <div style="display:none"><button data-ctl="play"></button><button data-ctl="restart"></button>
    <input data-ctl="speed" type="range" min="0" max="3" step="0.05" value="1"><span data-ctl="speedv"></span><button data-ctl="speed1"></button></div></div>
    <script src="file://${path.join(here, "tdr-build.js")}"></script>`);
  await page.goto("file://" + tmp);
  const url = await page.evaluate(async () => {
    await Promise.all(["600 15px Inter", "12px Inter", "600 12px Inter"].map(f => document.fonts.load(f)));
    const root = document.getElementById("r");
    const a = window.DeckAnimations["tdr-build"](root, () => 1);
    a.start(); a.renderAt(0);
    const u = root.querySelector("canvas").toDataURL("image/png"); a.stop(); return u;
  });
  require("fs").writeFileSync(path.join(here, "..", "img", "tdr-build.png"), Buffer.from(url.split(",")[1], "base64"));
  await browser.close();
})();
