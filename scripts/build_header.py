#!/usr/bin/env python3
"""Build assets/header.svg: the animated banner at the top of the profile.

Noir and brass, matching jsa-masterchief.github.io. A lens sweeps across the
headline and reveals a second one underneath it - "I build AI systems"
becomes "I play tabla" - the same idea as the portfolio's hero.

Everything is self-contained: the font is embedded (GitHub serves README
images through a proxy that blocks external fonts), and the animation is
plain SVG/CSS, so no JavaScript is involved.

    python scripts/build_header.py
"""
import base64
import io
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def font(style):
    path = os.path.join(ROOT, "assets", "fonts", f"instrument-serif-{style}.woff2")
    return base64.b64encode(io.open(path, "rb").read()).decode("ascii")


W, H = 1200, 420
BG, INK, INK2, INK3, BRASS = "#09090b", "#ece7dd", "#a39e94", "#6d695f", "#c9a45c"
PERIOD = 600          # the terrain repeats every 600px, so a -600px drift loops seamlessly


def ridge(row, rows):
    """One ridgeline: a periodic wave built only from harmonics of PERIOD."""
    z = row / (rows - 1)
    base = 292 + 128 * (0.35 * z + 0.65 * z * z)     # kept below the headline
    amp = 8 + 58 * z ** 1.3
    pts = []
    for x in range(0, 3 * PERIOD + 1, 8):
        u = x / PERIOD * 2 * math.pi
        h = (0.55 * max(0.0, math.sin(u + row * 0.9)) ** 3
             + 0.25 * (0.5 + 0.5 * math.sin(2 * u + row * 1.7))
             + 0.12 * (0.5 + 0.5 * math.sin(3 * u - row * 0.6)))
        pts.append((x, base - h * amp))
    line = "M" + " L".join(f"{x},{y:.1f}" for x, y in pts)
    fill = line + f" L{3 * PERIOD},{H + 4} L0,{H + 4} Z"
    alpha = 0.10 + 0.55 * z ** 1.2
    return fill, line, alpha


def terrain():
    rows = 9
    out = []
    for r in range(rows):
        fill, line, a = ridge(r, rows)
        out.append(f'<path d="{fill}" fill="{BG}"/>'
                   f'<path d="{line}" fill="none" stroke="{BRASS}" stroke-opacity="{a:.2f}" stroke-width="1.2"/>')
    return "\n".join(out)


# The lens: one moving circle drives three things - it cuts a hole in the
# front headline, opens a window onto the back one, and draws the brass rim.
SWEEP = ('<animate attributeName="cx" dur="9s" repeatCount="indefinite" '
         'values="-140;-140;1000;1000" keyTimes="0;0.18;0.72;1" calcMode="spline" '
         'keySplines="0 0 1 1;0.65 0 0.35 1;0 0 1 1"/>')
LENS_Y, LENS_R = 238, 62

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"
  aria-label="Jujhaar Singh Aidhen. I build AI systems, then measure where they break.">
<title>Jujhaar Singh Aidhen: I build AI systems, then measure where they break.</title>
<style>
  @font-face {{ font-family: IS; font-style: normal; src: url(data:font/woff2;base64,{font("normal")}) format("woff2"); }}
  @font-face {{ font-family: IS; font-style: italic; src: url(data:font/woff2;base64,{font("italic")}) format("woff2"); }}
  .serif {{ font-family: IS, Georgia, serif; }}
  .mono {{ font-family: "JetBrains Mono", Consolas, "SF Mono", Menlo, monospace; }}
  @keyframes drift {{ to {{ transform: translateX(-{PERIOD}px); }} }}
  .terrain {{ animation: drift 22s linear infinite; }}
  @keyframes blink {{ 50% {{ opacity: .2; }} }}
  .dot {{ animation: blink 2.4s ease-in-out infinite; }}
  /* No entrance fades: some viewers (GitHub mobile, image previews) show
     SVGs without running animations, and text that starts at opacity 0
     would simply never appear. Motion here is decoration only. */
  @media (prefers-reduced-motion: reduce) {{ .terrain, .dot {{ animation: none; }} }}
</style>
<defs>
  <linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">
    <stop offset="0.30" stop-color="#000"/><stop offset="0.62" stop-color="#fff"/>
  </linearGradient>
  <mask id="terrainMask"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
  <clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  <mask id="front"><rect width="{W}" height="{H}" fill="#fff"/>
    <circle cy="{LENS_Y}" r="{LENS_R}" cx="-140" fill="#000">{SWEEP}</circle></mask>
  <mask id="back"><rect width="{W}" height="{H}" fill="#000"/>
    <circle cy="{LENS_Y}" r="{LENS_R}" cx="-140" fill="#fff">{SWEEP}</circle></mask>
</defs>

<g clip-path="url(#frame)">
  <rect width="{W}" height="{H}" fill="{BG}"/>
  <g mask="url(#terrainMask)"><g class="terrain">
{terrain()}
  </g></g>

  <g>
    <circle class="dot" cx="68" cy="73" r="3.5" fill="{BRASS}"/>
    <text class="mono" x="84" y="78" font-size="15" letter-spacing="2.6" fill="{INK2}">AI &amp; SOFTWARE ENGINEER · PUNE, INDIA</text>
  </g>
  <text class="serif" x="58" y="172" font-size="86" letter-spacing="-2.6" fill="{INK}">Jujhaar Singh Aidhen</text>

  <g>
    <text class="serif" x="62" y="252" font-size="40" letter-spacing="-.6" fill="{INK}" mask="url(#front)">I build AI systems, then measure <tspan font-style="italic" fill="{BRASS}">where they break.</tspan></text>
    <text class="serif" x="62" y="252" font-size="40" letter-spacing="-.6" font-style="italic" fill="{BRASS}" mask="url(#back)">I play tabla, then measure <tspan fill="{INK}">where the beat breaks.</tspan></text>
    <circle cy="{LENS_Y}" r="{LENS_R}" cx="-140" fill="none" stroke="{BRASS}" stroke-opacity=".5">{SWEEP}</circle>
  </g>

  <g>
    <line x1="62" y1="352" x2="96" y2="352" stroke="{BRASS}" stroke-opacity=".7"/>
    <text class="mono" x="110" y="357" font-size="13" letter-spacing="3" fill="{INK3}">LOOK CLOSER</text>
    <text class="mono" x="{W - 62}" y="357" font-size="13" letter-spacing="1.5" fill="{BRASS}" text-anchor="end">jsa-masterchief.github.io</text>
  </g>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="#ece7dd" stroke-opacity=".08"/>
</g>
</svg>
'''

out = os.path.join(ROOT, "assets", "header.svg")
io.open(out, "w", encoding="utf-8", newline="\n").write(svg)
print(f"wrote {out}: {len(svg.encode('utf-8')) // 1024} KB")
