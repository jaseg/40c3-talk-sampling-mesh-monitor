// Renders the dark-mode scans in tools/scans.html to img/dark/<name>.png at 2x.
// Baked images instead of live SVG filters: the filters are too heavy for Safari on iOS.
// Usage: node generated/slides/tools/bake_scans.js
const path = require("path"), fs = require("fs");
const { chromium } = require("playwright");
(async () => {
  const out = path.join(__dirname, "..", "img", "dark");
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 2, viewport: { width: 1920, height: 1080 } });
  await page.goto("file://" + path.join(__dirname, "scans.html"));
  await page.waitForLoadState("load");
  await page.waitForTimeout(1000);
  for (const item of await page.$$(".item")) {
    const name = await item.getAttribute("data-name");
    const el = await item.$(":scope > *");
    await el.screenshot({ path: path.join(out, name + ".png") });
    console.log(name);
  }
  await browser.close();
})();
