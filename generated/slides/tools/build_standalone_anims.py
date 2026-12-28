#!/usr/bin/env python3
"""Builds the TDR and ETS animations as stand-alone, self-contained HTML "slides"
in the 40C3 style guide colours (V1.4: key colours 0/A/B on a dark ground) with Fira Sans and Fira Code
(no title, no footer, step dots bottom right), with fonts and scripts inlined:

    python3 tools/build_standalone_anims.py   # -> export/tdr-animation.html, export/ets-animation.html

Keys: Right / Space / PageDown / click = next step, Left / PageUp = previous step,
F = full screen. Same 1920x1080 stage as the deck, letterboxed into the window."""
import base64, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent.parent
OUT = HERE / "export"
FONTS = [("Fira Sans", 400, "fira-sans-latin-400-normal", None), ("Fira Sans", 600, "fira-sans-latin-600-normal", None),
         ("Fira Sans", 400, "fira-sans-greek-400-normal", "U+0370-03FF"), ("Fira Sans", 600, "fira-sans-greek-600-normal", "U+0370-03FF"),
         ("Fira Code", 400, "fira-code-latin-400-normal", None), ("Fira Code", 500, "fira-code-latin-500-normal", None),
         ("Fira Code", 400, "fira-code-greek-400-normal", "U+0370-03FF")]

# 40C3 style guide palette (sRGB): 0 #75B54B, 1 #13AEA3, 2 #999FCD, 3 #B78FBF, 4 #EB5D9D, 5 #EB6F83,
# 6 #F28931, 7 #FAB93E, 8 #7EAE83, 9 #3B5831, 10 #B69D93, 11 #584744, A #DFEED5, B #031202.
# Deck colour (as written in js/anim/*.js) -> 40C3 colour.
RECOLOR = [
    # page / stage
    ("#15111d", "#031202"), ("#f1ecf8", "#DFEED5"), ("#efe9f7", "#DFEED5"),
    # TDR drawing
    ("#8f86a3", "#7EAE83"), ("#a59bb8", "#A9C49B"), ("#221c2e", "#0B2408"), ("#5b5070", "#3B5831"),
    ("#1c3530", "#062A27"), ("#4f8a76", "#13AEA3"), ("#e8b48a", "#F28931"), ("#7a5038", "#8A4A1A"),
    ("#6e4934", "#6B3812"), ("#1b1626", "#061A05"), ("#3a3150", "#3B5831"), ("#272033", "#0F260C"),
    ("#2c2540", "#1C3A18"), ("#4a405f", "#3B5831"), ("#f8e3a1", "#FAB93E"),
    ('"249,214,140"', '"250,185,62"'),     # stimulus: 7 yellow
    ('"150,210,250"', '"19,174,163"'),     # reflections: 1 teal
    ('"245,169,200"', '"235,93,157"'),     # strobe: 4 pink
    ('"168,230,207"', '"117,181,75"'),     # trigger: 0 green
    ("rgba(248,227,161,", "rgba(250,185,62,"), ("rgba(195,177,245,", "rgba(153,159,205,"),
    ("rgba(230,236,242,", "rgba(223,238,213,"),
    # ETS plot
    ("#f5a9c8", "#EB5D9D"), ("#9fd3f5", "#13AEA3"), ("#2a2338", "#12290F"), ("#8e84a3", "#7EAE83"),
    ("#3d3450", "#3B5831"),
    # fonts: labels in Fira Sans, small print and the ETS plot in Fira Code
    ('"12px Inter, sans-serif"', '"12px \'Fira Code\', monospace"'),
    ('const FONT = "Inter, sans-serif"', 'const FONT = "\'Fira Code\', monospace"'),
    ("Inter, sans-serif", "'Fira Sans', sans-serif"),
]

def recolor(js):
    for a, b in RECOLOR:
        js = js.replace(a, b)
    targets = {b.lower() for _, b in RECOLOR}
    left = [c for c in re.findall(r"#[0-9a-f]{6}\b|Inter", js) if c not in targets]
    assert not left, f"unmapped deck colours/fonts left: {sorted(set(left))}"
    return js

def font_css():
    out = []
    for fam, w, name, rng in FONTS:
        b64 = base64.b64encode((HERE / "vendor/fonts" / f"{name}.woff2").read_bytes()).decode()
        out.append(f'@font-face {{ font-family: "{fam}"; font-weight: {w}; font-display: block; '
                   f'src: url(data:font/woff2;base64,{b64}) format("woff2");'
                   + (f" unicode-range: {rng};" if rng else "") + " }")
    return "\n".join(out)

theme = (HERE / "css/theme.css").read_text()
root_vars = """:root {
  --bg: #031202; --bg-raised: #0B2408; --ink: #DFEED5; --ink-soft: #A9C49B; --ink-dim: #7EAE83; --line: #3B5831;
  --pink: #EB5D9D; --green: #75B54B;
  --font-body: "Fira Sans", system-ui, sans-serif; --font-mono: "Fira Code", ui-monospace, monospace;
}"""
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
html, body {{ margin: 0; height: 100%; background: #010801; overflow: hidden; }}
body {{ font-family: var(--font-body); color: var(--ink); }}
.stage {{ position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: 0 0;
  background: radial-gradient(1200px 700px at 100% 0%, rgba(117,181,75,.07), transparent 60%),
              radial-gradient(900px 600px at 0% 100%, rgba(19,174,163,.05), transparent 60%), var(--bg);
  box-sizing: border-box; padding: 64px 120px 110px; }}
{anim}
.anim {{ height: 100%; }}
.steps {{ position: absolute; right: 56px; bottom: 44px; display: flex; gap: 9px; }}
.steps i {{ display: block; width: 14px; height: 14px; border-radius: 50%; box-sizing: border-box;
  border: 2.5px solid var(--ink-dim); }}
.steps i.on {{ background: var(--green); border-color: var(--green); }}
.anim .anim-controls, .anim .anim-controls button {{ font-family: var(--font-mono); }}
.anim .anim-controls input[type=range] {{ accent-color: var(--green); }}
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
  Promise.all(["600 15px 'Fira Sans'", "12px 'Fira Code'"].map((f) => document.fonts.load(f))).then(() => document.fonts.ready).then(() => {{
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
    js = recolor((HERE / "js/anim" / f"{kind}.js").read_text())
    html = PAGE.format(title=title, fonts=font_css(), root=root_vars, anim="\n".join(anim_css),
                       kind=kind, steps=steps, controls=controls, js=js)
    (OUT / out).write_text(html)
    print(OUT / out, len(html) // 1024, "KiB")
