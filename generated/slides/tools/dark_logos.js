// Dark-mode versions of the BMFTR, TU Darmstadt and Prototype Fund logos for the title and Q&A slides:
// drops the white background, turns the black artwork into the deck's ink colour and
// crops the viewBox to the artwork. Run after tools/convert_bmftr.sh:
//   node tools/dark_logos.js
const fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const here = path.join(__dirname, "..");
const INK = "#f1ecf8";
const jobs = [
  { src: "img/logos/bmftr.svg", out: "img/logos/bmftr-dark.svg", fix: (s) => s
      .replace(/<path[^>]*fill="rgb\(100%, 100%, 100%\)"[^>]*\/>/, "")   // white background
      // flag stripe: the real flag colours' lightness kept in order (black L* 0, red #DD0000
      // L* 46, gold #FFCE00 L* 85), mapped onto L* 25..94 so the black stripe stays visible
      // on the dark slide: black -> L* 25, red -> L* 57, gold -> L* 83
      .replace(/(<path[^>]*fill=")rgb\(13\.729858%, 12\.159729%, 12\.548828%\)("[^>]*d="M 56\.144531 53\.894531)/, "$1#3b3b3b$2")
      .replace(/rgb\(13\.729858%, 12\.159729%, 12\.548828%\)/g, INK)    // rest of the near-black artwork
      .replace(/rgb\(56\.864929%, 56\.079102%, 56\.274414%\)/g, "#898989")
      .replace(/rgb\(78\.431702%, 78\.039551%, 78\.137207%\)/g, "#d0d0d0") },
  { src: "../../tuda_logo_RGB.svg", out: "img/logos/tuda-dark.svg", fix: (s) => s
      .replace(/<polygon class="cls-2"[^>]*\/>/, "")                     // white background
      .replace(".cls-1{fill:#000;}", `.cls-1{fill:${INK};}`) },
  { src: "../../PTF_Banner_Dunkel_EN.svg", out: "img/logos/ptf-dark.svg", fix: (s) => s
      .replace(/<rect class="cls-6"[^>]*\/>/, "") },                      // black banner background
];
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  for (const j of jobs) {
    let s = j.fix(fs.readFileSync(path.join(here, j.src), "utf8"));
    await p.setContent(s);
    const bb = await p.evaluate(() => { const r = document.querySelector("svg").getBBox(); return [r.x, r.y, r.width, r.height]; });
    const pad = 0.5, [x, y, w, h] = [bb[0] - pad, bb[1] - pad, bb[2] + 2 * pad, bb[3] + 2 * pad];
    s = s.replace(/<svg([^>]*?)\s(?:width|height)="[^"]*"/g, "<svg$1").replace(/<svg([^>]*?)\s(?:width|height)="[^"]*"/g, "<svg$1")
         .replace(/viewBox="[^"]*"/, `viewBox="${x.toFixed(2)} ${y.toFixed(2)} ${w.toFixed(2)} ${h.toFixed(2)}"`);
    fs.writeFileSync(path.join(here, j.out), s);
    console.log(j.out, bb.map((v) => v.toFixed(1)).join(" "));
  }
  await b.close();
})();
