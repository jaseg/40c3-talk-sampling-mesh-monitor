#!/usr/bin/env python3
"""Builds the TDR and ETS animations as stand-alone, self-contained HTML "slides"
(no title, no footer, step dots bottom right), with fonts and scripts inlined:

    python3 tools/build_standalone_anims.py   # -> export/tdr-animation.html, export/ets-animation.html

Keys: Right / Space / PageDown / click = next step, Left / PageUp = previous step,
F = full screen. Same 1920x1080 stage as the deck, letterboxed into the window."""
import base64, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent.parent
OUT = HERE / "export"
FONTS = [("Inter", 400, "inter-latin-400-normal", None), ("Inter", 600, "inter-latin-600-normal", None),
         ("Inter", 400, "inter-greek-400-normal", "U+0370-03FF"), ("Inter", 600, "inter-greek-600-normal", "U+0370-03FF")]

def font_css():
    out = []
    for fam, w, name, rng in FONTS:
        b64 = base64.b64encode((HERE / "vendor/fonts" / f"{name}.woff2").read_bytes()).decode()
        out.append(f'@font-face {{ font-family: "{fam}"; font-weight: {w}; font-display: block; '
                   f'src: url(data:font/woff2;base64,{b64}) format("woff2");'
                   + (f" unicode-range: {rng};" if rng else "") + " }")
    return "\n".join(out)

theme = (HERE / "css/theme.css").read_text()
root_vars = re.search(r":root \{.*?\n\}", theme, re.S).group(0)
anim_css = re.findall(r"^\.anim[^\n]*\{[^}]*\}", theme, re.M)

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
{fonts}
{root}
html, body {{ margin: 0; height: 100%; background: #09070d; overflow: hidden; }}
body {{ font-family: var(--font-body); color: var(--ink); }}
.stage {{ position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: 0 0;
  background: radial-gradient(1200px 700px at 100% 0%, rgba(195,177,245,.07), transparent 60%),
              radial-gradient(900px 600px at 0% 100%, rgba(245,169,200,.06), transparent 60%), var(--bg);
  box-sizing: border-box; padding: 64px 120px 110px; }}
{anim}
.anim {{ height: 100%; }}
.steps {{ position: absolute; right: 56px; bottom: 44px; display: flex; gap: 9px; }}
.steps i {{ display: block; width: 14px; height: 14px; border-radius: 50%; box-sizing: border-box;
  border: 2.5px solid var(--ink-dim); }}
.steps i.on {{ background: var(--lavender); border-color: var(--lavender); }}
</style>
</head>
<body>
<div class="stage">
  <div class="anim" data-anim="{kind}">
    <div class="anim-stage"><canvas></canvas></div>
{controls}  </div>
  <div class="steps" aria-hidden="true"></div>
</div>
<script>
{js}
</script>
<script>
(function () {{
  const STEPS = {steps}, KIND = "{kind}";
  const stage = document.querySelector(".stage"), root = stage.querySelector(".anim"), dots = stage.querySelector(".steps");
  let k = 1, step = 0, anim = null;
  function fit() {{
    k = Math.min(innerWidth / 1920, innerHeight / 1080);
    stage.style.transform = `scale(${{k}}) translate(-50%, -50%)`;
    if (anim) anim.resize();
  }}
  function show() {{
    dots.textContent = "";
    for (let i = 0; i < STEPS; i++) {{ const d = document.createElement("i"); if (i < step) d.className = "on"; dots.append(d); }}
    if (KIND === "ets") anim.setStage(1 + step);
    else if (step > 0) anim.play(); else {{ anim.stop(); anim.start(); }}
  }}
  const go = (d) => {{ const s = Math.max(0, Math.min(STEPS, step + d)); if (s !== step) {{ step = s; show(); }} }};
  addEventListener("keydown", (e) => {{
    if (["ArrowRight", "ArrowDown", " ", "PageDown", "Enter"].includes(e.key)) {{ e.preventDefault(); go(1); }}
    else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(e.key)) {{ e.preventDefault(); go(-1); }}
    else if (e.key === "f" || e.key === "F") document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  }});
  stage.addEventListener("click", (e) => {{ if (!e.target.closest(".anim-controls")) go(1); }});
  addEventListener("resize", fit);
  document.fonts.load("600 15px Inter").then(() => document.fonts.ready).then(() => {{
    anim = window.DeckAnimations[KIND](root, () => k);
    fit();
    if (KIND === "ets") anim.start(1); else anim.start();
    show();
  }});
}})();
</script>
</body>
</html>
"""

CONTROLS = """    <div class="anim-controls">
      <button data-ctl="play">Play</button>
      <button data-ctl="restart">Restart</button>
      <span>Speed</span><input data-ctl="speed" type="range" min="0" max="3" step="0.05" value="1"><span data-ctl="speedv">1×</span>
      <button data-ctl="speed1">1×</button>
    </div>
"""

OUT.mkdir(exist_ok=True)
for kind, title, steps, controls, out in [
        ("tdr-realtime", "Time-Domain Reflectometry (animation)", 1, CONTROLS, "tdr-animation.html"),
        ("ets", "Equivalent-Time Sampling (animation)", 3, "", "ets-animation.html")]:
    js = (HERE / "js/anim" / f"{kind}.js").read_text()
    html = PAGE.format(title=title, fonts=font_css(), root=root_vars, anim="\n".join(anim_css),
                       kind=kind, steps=steps, controls=controls, js=js)
    (OUT / out).write_text(html)
    print(OUT / out, len(html) // 1024, "KiB")
