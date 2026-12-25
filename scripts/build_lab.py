#!/usr/bin/env python3
"""Build the animated "In motion" cards for the profile README.

    assets/lab-robot.svg     a quadruped robot trotting, legs solved with IK (square, lab_squares.py)
    assets/lab-findings.svg  five findings, one animated chart per slide (square, lab_squares.py)
    assets/lab-signal.svg    trace, spectrum and the ONNX pipeline (square, lab_squares.py)
    assets/lab-beat.svg      a live Teentaal cycle with its theka strip (square, lab_squares.py)
    assets/lab-nyx.svg       Nyx, my voice assistant, at work (square)
    assets/lab-iot.svg       IoT Visualized: boards turning and swiping past (square)
    assets/lab-vectr.svg     vectr: live flights over a radar map (square)
    assets/lab-dsa.svg       DSA Visualized: sorting, traversal and search swiping past (square)

Rules every card follows:
  - Readable with animation off. Some viewers (GitHub mobile, link previews)
    show SVGs without running them, so the base attribute values are always
    a sensible still frame, and nothing starts at opacity 0.
  - Animation is plain SVG (SMIL) and CSS: no script, works in an <img>.
  - The robot's legs are real inverse kinematics, and stance feet move at
    exactly the ground's speed, so they plant instead of sliding.

    python scripts/build_lab.py
"""
import base64
import io
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 600, 340
BG, INK, INK2, INK3, BRASS = "#09090b", "#ece7dd", "#a39e94", "#6d695f", "#c9a45c"
TONES = ["#c9a45c", "#a07c3d", "#6b5530"]
ITALIC = base64.b64encode(io.open(os.path.join(ROOT, "assets", "fonts", "instrument-serif-italic.woff2"), "rb").read()).decode()


def card(eyebrow, title, caption, body, extra_css="", W=W, H=H):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{title} {caption}">
<title>{title}</title>
<style>
  @font-face {{ font-family: ISI; font-style: italic; src: url(data:font/woff2;base64,{ITALIC}) format("woff2"); }}
  .t {{ font-family: ISI, Georgia, serif; font-style: italic; }}
  .m {{ font-family: "JetBrains Mono", Consolas, "SF Mono", Menlo, monospace; }}
  @keyframes blink {{ 50% {{ opacity: .2; }} }}
  .dot {{ animation: blink 2.4s ease-in-out infinite; }}
  {extra_css}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<g clip-path="url(#frame)">
  <rect width="{W}" height="{H}" fill="{BG}"/>
  <circle class="dot" cx="34" cy="34" r="3" fill="{BRASS}"/>
  <text class="m" x="46" y="38" font-size="11" letter-spacing="2.2" fill="{INK2}">{eyebrow}</text>
  <text class="t" x="{W - 30}" y="42" font-size="26" fill="{BRASS}" text-anchor="end">{title}</text>
{body}
  <text class="m" x="30" y="{H - 22}" font-size="10.5" letter-spacing=".6" fill="{INK3}">{caption}</text>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="15.5" fill="none" stroke="{INK}" stroke-opacity=".08"/>
</g>
</svg>
'''


def write(name, svg):
    path = os.path.join(ROOT, "assets", name)
    io.open(path, "w", encoding="utf-8", newline="\n").write(svg)
    print(f"  wrote assets/{name}: {len(svg.encode()) // 1024} KB")


def smooth(t):
    return t * t * (3 - 2 * t)


# ================================================================== robot
def build_robot():
    """A quadruped trotting: diagonal leg pairs, every leg solved with
    two-link inverse kinematics. In stance a foot moves backward at exactly
    the ground's scroll speed, so feet plant instead of sliding."""
    T = 1.1                      # one gait cycle, seconds
    N = 44                       # samples per cycle
    GROUND = 262.0
    L1, L2 = 58.0, 60.0          # thigh, shin
    STRIDE = 58.0                # foot travel relative to the hip during stance
    DUTY = 0.6                   # fraction of the cycle a foot is on the ground
    LIFT = 20.0
    BODY = (300.0, 140.0)         # high enough that the legs stand tall, not crouch
    HIPS = {"FR": (66, 18), "FL": (60, 16), "RR": (-66, 18), "RL": (-60, 16)}
    PHASE = {"FR": 0.0, "RL": 0.0, "FL": 0.5, "RR": 0.5}       # trot: diagonals together
    D = STRIDE / DUTY                                            # ground moved per cycle

    def foot_rel(ph):
        ph %= 1.0
        if ph < DUTY:                                            # stance: push back, flat
            u = ph / DUTY
            return STRIDE / 2 - STRIDE * u, 0.0
        u = (ph - DUTY) / (1 - DUTY)                             # swing: arc forward
        s = u * u * (3 - 2 * u)
        return -STRIDE / 2 + STRIDE * s, -LIFT * math.sin(math.pi * u)

    def ik(dx, dy):
        """Hip-relative target -> (thigh, knee) in degrees; links drawn
        pointing down, SVG-clockwise angles; knee bent backward."""
        d = min(math.hypot(dx, dy), L1 + L2 - 1e-6)
        c = (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)
        alpha = math.atan2(-dx, dy)
        best = None
        for sgn in (1, -1):
            k = sgn * math.acos(max(-1.0, min(1.0, c)))
            th = alpha - math.atan2(L2 * math.sin(k), L1 + L2 * math.cos(k))
            kx = -L1 * math.sin(th)
            if best is None or kx < best[0]:                    # knee to the rear
                best = (kx, th, k)
        _, th, k = best
        fx = -L1 * math.sin(th) - L2 * math.sin(th + k)
        fy = L1 * math.cos(th) + L2 * math.cos(th + k)
        assert abs(fx - dx) < 0.5 and abs(fy - dy) < 0.5, (dx, dy, fx, fy)
        return math.degrees(th), math.degrees(k)

    bob, pitch = [], []
    legs = {k: ([], []) for k in HIPS}
    for i in range(N + 1):
        ph = i / N
        b = 2.6 * math.cos(4 * math.pi * ph)                     # dips twice per cycle
        p = 0.9 * math.sin(2 * math.pi * ph)
        bob.append(b); pitch.append(p)
        for k, (hx, hy) in HIPS.items():
            # hip in world space, with the body's bob and pitch applied
            r = math.radians(p)
            wx = BODY[0] + hx * math.cos(r) - hy * math.sin(r)
            wy = BODY[1] + b + hx * math.sin(r) + hy * math.cos(r)
            fx, fy = foot_rel(ph + PHASE[k])
            th, kn = ik(fx, (GROUND - 5) + fy - wy)
            legs[k][0].append(th - p)                            # thigh is drawn inside the pitched body
            legs[k][1].append(kn)

    def vals(seq):
        return ";".join(f"{v:.1f}" for v in seq)

    cm = f'dur="{T}s" repeatCount="indefinite"'

    def leg(k, near):
        hx, hy = HIPS[k]
        th, kn = legs[k]
        stroke = BRASS if near else "#6b5530"
        fill = "#16161b" if near else "#0f0f12"
        return f'''<g transform="translate({hx},{hy})"><g transform="rotate({th[0]:.1f})">
          <animateTransform attributeName="transform" type="rotate" values="{vals(th)}" {cm}/>
          <rect x="-7" y="-6" width="14" height="{L1 + 12}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>
          <g transform="translate(0,{L1})"><g transform="rotate({kn[0]:.1f})">
            <animateTransform attributeName="transform" type="rotate" values="{vals(kn)}" {cm}/>
            <rect x="-5" y="-4" width="10" height="{L2 + 6}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>
            <circle cy="{L2}" r="6" fill="{stroke}" fill-opacity="{1 if near else .6}"/>
          </g><circle r="6" fill="{BG}" stroke="{stroke}" stroke-width="1.5"/></g>
        </g><circle r="8" fill="{BG}" stroke="{stroke}" stroke-width="1.6"/></g>'''

    # the ground scrolls one cycle's worth of distance per cycle, so it loops
    ticks = "".join(f'<line x1="{x:.1f}" y1="{GROUND + 6}" x2="{x - 10:.1f}" y2="{GROUND + 20}"/>' for x in [i * D / 4 for i in range(-2, int((W + 3 * D) / (D / 4)))])
    rocks = "".join(f'<rect x="{x:.1f}" y="{GROUND - h:.1f}" width="{w}" height="{h}" rx="3" fill="#141418" stroke="{INK}" stroke-opacity=".22"/>'
                    for x, w, h in [(70, 18, 9), (70 + 3.4 * D, 26, 12), (70 + 6.1 * D, 14, 7), (70 + 8.7 * D, 22, 10)])
    span = 11 * D
    ground = f'''<g><animateTransform attributeName="transform" type="translate" values="0,0;{-D:.2f},0" {cm}/>
      <g stroke="{INK}" stroke-opacity=".09">{ticks}</g></g>
    <g><animateTransform attributeName="transform" type="translate" values="0,0;{-span:.1f},0" dur="{T * 11}s" repeatCount="indefinite"/>
      {rocks}<g transform="translate({span:.1f},0)">{rocks}</g></g>'''

    lidar = f'''<g transform="translate(96,-6)">
        <defs><linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="{BRASS}" stop-opacity=".45"/><stop offset="1" stop-color="{BRASS}" stop-opacity="0"/></linearGradient></defs>
        <g><animateTransform attributeName="transform" type="rotate" values="-6;14;-6" dur="2.6s" repeatCount="indefinite"/>
          <path d="M0,0 L230,-34 L230,34 Z" fill="url(#beam)"/>
          <line x1="0" y1="0" x2="220" y2="0" stroke="{BRASS}" stroke-opacity=".5" stroke-dasharray="2 6"/></g>
        <circle r="7" fill="{BG}" stroke="{BRASS}" stroke-width="1.6"/><circle class="eye" r="3.2" fill="{BRASS}"/></g>'''

    body = f'''
  <line x1="0" y1="{GROUND}" x2="{W}" y2="{GROUND}" stroke="{INK}" stroke-opacity=".18"/>
  {ground}
  <ellipse cx="{BODY[0]}" cy="{GROUND + 3}" rx="120" ry="5" fill="#000" fill-opacity=".5"/>
  <g transform="translate({BODY[0]},{BODY[1] + bob[0]:.1f})">
    <animateTransform attributeName="transform" type="translate" values="{";".join(f"{BODY[0]},{BODY[1] + b:.1f}" for b in bob)}" {cm}/>
    <g transform="rotate({pitch[0]:.1f})">
      <animateTransform attributeName="transform" type="rotate" values="{vals(pitch)}" {cm}/>
      {leg("FL", False)}{leg("RL", False)}
      <rect x="-92" y="-26" width="184" height="46" rx="16" fill="#141418" stroke="{BRASS}" stroke-width="1.7"/>
      <rect x="-70" y="-17" width="104" height="10" rx="5" fill="{BRASS}" fill-opacity=".12"/>
      <text class="m" x="-60" y="10" font-size="9" letter-spacing="2" fill="{INK3}">JSA-01</text>
      <path d="M84,-22 q22,2 26,16 q2,12 -14,16 l-12,0 Z" fill="#141418" stroke="{BRASS}" stroke-width="1.6"/>
      {lidar}
      {leg("FR", True)}{leg("RR", True)}
    </g>
  </g>
  <g class="m" font-size="9.5" letter-spacing="1.2" fill="{INK3}">
    <text x="30" y="76">GAIT  TROT</text><text x="30" y="92">FREQ  {1 / T:.2f} HZ</text>
    <text x="30" y="108">LIDAR <tspan fill="{BRASS}">● SCANNING</tspan></text></g>'''
    write("lab-robot.svg", card("THE ROBOT · LEGGED LOCOMOTION", "walk before you run.",
                                "illustration · inverse-kinematics trot · my RL: PPO over 1,024 parallel envs",
                                body, "@keyframes glow { 50% { opacity: .35; } } .eye { animation: glow 1.4s ease-in-out infinite; }"))
    print(f"    {N + 1} IK samples per leg, all checked against forward kinematics")


# ================================================================ findings
def build_findings():
    lines = [
        ("$ ", "python measure.py --everything", INK, True),
        ("", "abstention, closed-book → retrieval", INK2, False, "14% → 4%"),
        ("", "1-NN on the standard CWRU protocol", INK2, False, "100%  leakage"),
        ("", "requests hijacked by one poisoned doc", INK2, False, "~70%"),
        ("", "camera-only policy, after the bug fix", INK2, False, "39% → 76%"),
        ("", "reward: idling vs finishing the task", INK2, False, "idle > finish"),
        ("", "5 findings. none of them expected.", BRASS, True),
    ]
    T = 15.0
    HOLD = 0.32    # the cycle opens on the finished terminal: frame 0 is never blank
    y0, dy, cw = 86, 30, 7.9
    body, defs = "", ""
    t = HOLD * T + 0.4
    for i, ln in enumerate(lines):
        prompt, text = ln[0], ln[1]
        value = ln[4] if len(ln) > 4 else ""
        full = W - 56          # the whole row: a narrower reveal clipped the right-aligned values
        typing = 1.2 if i == 0 else 0.55
        s, e = t / T, (t + typing) / T
        cid = f"l{i}"
        # base width is the full line: with animation off, every line shows
        # A cover in the terminal's own colour sits over the line and shrinks
        # to the right to "type" it in. Not a clip-path: GitHub serves SVGs
        # with a sandboxing CSP, and there an animated clip-path never
        # revealed anything (the terminal showed empty on the live profile
        # while rendering fine from a local file). Resting width is 0, so
        # with animation off every line is visible; the cycle also opens on
        # the finished output, holds, then clears and re-types.
        kt = f"0;{HOLD:.3f};{HOLD + 0.002:.3f};{s:.3f};{e:.3f};1"
        x0 = 28
        covers = (f'<rect x="{x0}" y="{y0 + i * dy - 16}" width="0" height="24" fill="#0d0d10">'
                  f'<animate attributeName="width" values="0;0;{full:.0f};{full:.0f};0;0" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="x" values="{x0};{x0};{x0};{x0};{x0 + full:.0f};{x0 + full:.0f}" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/></rect>')
        y = y0 + i * dy
        mark = '<tspan fill="#c9a45c">✓ </tspan>' if i == len(lines) - 1 else ("" if i == 0 else '<tspan fill="#6d695f">→ </tspan>')
        row = f'<text class="m" x="30" y="{y}" font-size="13" fill="{ln[2]}"><tspan fill="#c9a45c">{prompt}</tspan>{mark}{text}</text>'
        if value:
            row += f'<text class="m" x="{W - 30}" y="{y}" font-size="13" fill="{BRASS}" text-anchor="end">{value}</text>'
        body += row + covers
        t += typing + (0.5 if i == 0 else 0.25)
    cursor_y = y0 + (len(lines) - 1) * dy - 11
    body += f'<rect class="cur" x="{30 + (len(lines[-1][1]) + 2) * cw:.0f}" y="{cursor_y}" width="8" height="14" fill="{BRASS}"/>'
    body = f"<defs>{defs}</defs>\n  <rect x='18' y='62' width='{W - 36}' height='{len(lines) * dy + 10}' rx='10' fill='#0d0d10' stroke='{INK}' stroke-opacity='.06'/>\n  {body}"
    write("lab-findings.svg", card("THE FINDINGS", "measured, not assumed.",
                                   "every number is from a project on this profile · rag-abstain, bearing-shift, isaac lab",
                                   body, ".cur { animation: blink 1s steps(1) infinite; }"))


# ================================================================== signal
def build_signal():
    PER = 300      # one period in px; three are drawn and the group drifts by one
    # A small noise floor, as any real accelerometer has. Seeded, and indexed
    # modulo the period, so it repeats exactly and the drifting trace has no seam.
    import random
    rng = random.Random(7)
    NOISE = [rng.gauss(0, 0.05) for _ in range(PER // 2)]
    def sig(x):
        u = x / PER * 2 * math.pi
        shaft = 0.32 * math.sin(u * 2) + 0.12 * math.sin(u * 4 + 0.9)
        ph = (x % (PER / 6)) / (PER / 6)          # six impacts per period
        ring = 0.95 * math.exp(-ph * 7) * math.sin(ph * 2 * math.pi * 7)
        return shaft + ring + NOISE[int(x // 2) % len(NOISE)]
    mid, amp = 128, 52
    pts = " L".join(f"{x},{mid - sig(x) * amp:.1f}" for x in range(0, 3 * PER + 1, 2))
    trace = f"M{pts}"
    # real DFT of one period, so the spectrum matches the trace above it
    N = 300
    xs = [sig(i * PER / N) for i in range(N)]
    mags = []
    for k in range(1, 49):
        re = sum(v * math.cos(2 * math.pi * k * i / N) for i, v in enumerate(xs))
        im = sum(v * math.sin(2 * math.pi * k * i / N) for i, v in enumerate(xs))
        mags.append(math.hypot(re, im))
    peak = max(mags)
    bars = ""
    base, hmax, bw = 286, 74, (W - 60) / len(mags)
    for i, m in enumerate(mags):
        h = max(2.0, hmax * math.log10(1 + 400 * m / peak) / math.log10(401))
        x = 30 + i * bw
        op = 0.35 + 0.65 * h / hmax
        bars += (f'<g transform="translate({x:.1f},{base})"><rect x="0" y="{-h:.1f}" width="{bw - 3:.1f}" height="{h:.1f}" rx="1.5" fill="{BRASS}" fill-opacity="{op:.2f}">'
                 f'<animateTransform attributeName="transform" type="scale" values="1 1;1 .78;1 1.04;1 1" dur="1.3s" begin="{(i % 7) * 0.09:.2f}s" repeatCount="indefinite"/></rect></g>')
    body = f'''
  <g stroke="{INK}" stroke-opacity=".05">{"".join(f'<line x1="{x}" y1="62" x2="{x}" y2="196"/>' for x in range(30, W - 20, 54))}
    <line x1="30" y1="{mid}" x2="{W - 30}" y2="{mid}" stroke-opacity=".12"/></g>
  <svg x="30" y="62" width="{W - 60}" height="134" viewBox="0 62 {W - 60} 134" overflow="hidden">
    <g class="drift"><path d="{trace}" fill="none" stroke="{BRASS}" stroke-opacity=".18" stroke-width="5"/>
    <path d="{trace}" fill="none" stroke="{BRASS}" stroke-width="1.5"/></g>
  </svg>
  <line x1="30" y1="{base + .5}" x2="{W - 30}" y2="{base + .5}" stroke="{INK}" stroke-opacity=".12"/>
  {bars}
  <text class="m" x="30" y="216" font-size="9.5" letter-spacing="1.2" fill="{INK3}">SPECTRUM</text>'''
    write("lab-signal.svg", card("THE SIGNAL · BEARING VIBRATION", "listen to the machine.",
                                 "simulated outer-race fault · the spectrum is a real DFT of the trace above it", body,
                                 f"@keyframes drift {{ to {{ transform: translateX(-{PER}px); }} }} .drift {{ animation: drift 7s linear infinite; }}"))


# ==================================================================== beat
def build_beat():
    BOLS = ["Dha", "Dhin", "Dhin", "Dha", "Dha", "Dhin", "Dhin", "Dha", "Dha", "Tin", "Tin", "Ta", "Ta", "Dhin", "Dhin", "Dha"]
    MARK = {0: "X", 4: "2", 8: "0", 12: "3"}       # sam, tali, khali, tali
    T = 6.4
    cx, cy, R = W / 2, 176, 80
    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{R * f:.0f}" fill="none" stroke="{BRASS}" stroke-opacity="{o}"/>'
                    for f, o in ((0.55, .06), (0.75, .09), (1.0, .14)))
    beats = ""
    for b in range(16):
        a = math.radians(b / 16 * 360 - 90)
        x, y = cx + math.cos(a) * R, cy + math.sin(a) * R
        k = b / 16
        khali = 8 <= b < 12
        col = INK3 if khali else BRASS
        # a pulse at exactly this beat's moment in the cycle; at rest otherwise
        kt = [0, max(0.0, k - 0.001), k, min(1.0, k + 0.09), 1]
        rv = ["4.5", "4.5", "10", "4.5", "4.5"]
        ov = [".45", ".45", "1", ".45", ".45"]
        if k == 0:
            kt, rv, ov = [0, 0.09, 0.999, 1], ["10", "4.5", "4.5", "10"], ["1", ".45", ".45", "1"]
        ks = ";".join(f"{v:.3f}" for v in kt)
        beats += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{col}" fill-opacity=".45">'
                  f'<animate attributeName="r" values="{";".join(rv)}" keyTimes="{ks}" dur="{T}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="fill-opacity" values="{";".join(ov)}" keyTimes="{ks}" dur="{T}s" repeatCount="indefinite"/></circle>')
        lx, ly = cx + math.cos(a) * R * 1.3, cy + math.sin(a) * R * 1.3
        beats += f'<text class="m" x="{lx:.1f}" y="{ly + 4:.1f}" font-size="10.5" fill="{INK2 if not khali else INK3}" text-anchor="middle">{BOLS[b]}</text>'
        if b in MARK:
            mx, my = cx + math.cos(a) * R * 0.8, cy + math.sin(a) * R * 0.8
            beats += f'<text class="m" x="{mx:.1f}" y="{my + 4:.1f}" font-size="10" fill="#b4533c" text-anchor="middle">{MARK[b]}</text>'
    hand = (f'<g transform="translate({cx},{cy})"><g><animateTransform attributeName="transform" type="rotate" values="0;360" dur="{T}s" repeatCount="indefinite"/>'
            f'<line x1="0" y1="0" x2="0" y2="{-R - 12}" stroke="{INK}" stroke-opacity=".35"/><circle cy="{-R}" r="13" fill="none" stroke="{BRASS}" stroke-opacity=".5"/></g></g>')
    body = f'''
  {rings}
  {beats}
  {hand}
  <text class="t" x="{cx}" y="{cy - 2}" font-size="24" fill="{BRASS}" text-anchor="middle">Teentaal</text>
  <text class="m" x="{cx}" y="{cy + 18}" font-size="10" letter-spacing="1" fill="{INK3}" text-anchor="middle">16 BEATS · 4 × 4</text>'''
    write("lab-beat.svg", card("THE BEAT · TABLA VISHARAD", "keep time.",
                               "X sam · 2 and 3 tali · 0 khali · one cycle every 6.4 seconds", body))



# ================================================================== nyx
SQ = 600          # the two project cards are square, side by side


def build_nyx():
    """Nyx at work, square: the avatar (my VRoid design, traced to vector by
    trace_nyx.py in seven poses) on the left, her state, voice and the held
    request on the right, the tool log along the bottom. One 12 s cycle:
    listening, processing, speaking, then a risky request held at the safety
    gate until the user says yes, and a wave."""
    import json
    import random
    t = json.load(io.open(os.path.join(ROOT, "assets", "nyx-trace.json"), encoding="utf-8"))
    T = 12.0
    CX, CY = 158, 214

    back = (f'<radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{BRASS}" stop-opacity=".16"/>'
            f'<stop offset="1" stop-color="{BRASS}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="{BRASS}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{BRASS}" stop-opacity=".55"/><stop offset="1" stop-color="{BRASS}" stop-opacity="0"/></linearGradient>')
    body = f'<defs>{back}</defs>\n'
    body += f'  <ellipse cx="{CX}" cy="{CY + 10}" rx="170" ry="170" fill="url(#glow)"/>\n'
    body += (f'  <circle cx="{CX}" cy="{CY}" r="112" fill="none" stroke="{BRASS}" stroke-opacity=".22"/>\n'
             f'  <circle class="ring a" cx="{CX}" cy="{CY}" r="128" fill="none" stroke="{BRASS}" stroke-opacity=".38" stroke-width="1.2" stroke-dasharray="2 9 40 9 120 14"/>\n'
             f'  <circle class="ring b" cx="{CX}" cy="{CY}" r="144" fill="none" stroke="{BRASS}" stroke-opacity=".2" stroke-dasharray="1 6"/>\n')
    rng = random.Random(3)
    for i in range(12):
        x = CX + rng.uniform(-135, 135)
        y0 = rng.uniform(80, 380)
        dur = rng.uniform(7, 13)
        body += (f'  <circle cx="{x:.0f}" cy="{y0:.0f}" r="{rng.uniform(.7, 1.5):.1f}" fill="{BRASS}" opacity="{rng.uniform(.25, .6):.2f}">'
                 f'<animate attributeName="cy" values="{y0:.0f};{y0 - 60:.0f}" dur="{dur:.1f}s" repeatCount="indefinite"/></circle>\n')

    F = t["frames"]
    timeline = [("listen", 0, .25), ("hands", .25, .42)]
    timeline += [("speakA" if i % 2 == 0 else "speakB", .42 + i * .025, .42 + (i + 1) * .025) for i in range(8)]
    timeline += [("present", .62, .86)]
    timeline += [("waveA" if i % 2 == 0 else "waveB", .86 + i * .035, .86 + (i + 1) * .035) for i in range(4)]
    STEPS = int(T / .05)

    def at(u):
        for name, a0, b0 in timeline:
            if a0 <= u < b0:
                return name
        return timeline[-1][0]
    frames_svg = ""
    for name, fr in F.items():
        vals = ["1" if at(k / STEPS) == name else "0" for k in range(STEPS)]
        vals.append(vals[0])
        still = "1" if name == "present" else "0"
        regions = "".join(f'<path d="{r["d"]}" fill="{r["fill"]}" fill-rule="evenodd" stroke="{BRASS}" stroke-opacity=".16" stroke-width=".5"/>'
                          for r in fr["regions"])
        frames_svg += (f'<g opacity="{still}"><animate attributeName="opacity" values="{";".join(vals)}" dur="{T}s" repeatCount="indefinite"/>'
                       f'<path d="{fr["silhouette"]}" fill="#0c0c0e"/>{regions}'
                       f'<path d="{fr["lines"]}" fill="none" stroke="{BRASS}" stroke-opacity=".3" stroke-width=".45"/>'
                       f'<path d="{fr["silhouette"]}" fill="none" stroke="{BRASS}" stroke-width="1.1"/>'
                       f'<path d="{fr["silhouette"]}" pathLength="1000" fill="none" stroke="#f3d79a" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="26 974" opacity=".9">'
                       f'<animate attributeName="stroke-dashoffset" values="0;-1000" dur="7s" repeatCount="indefinite"/></path></g>')
    body += f'  <g transform="translate({CX} 58) scale(.82)"><g class="sway"><g class="breathe">{frames_svg}</g></g></g>\n'
    body += (f'  <rect x="{CX - 125}" y="70" width="250" height="1.4" fill="url(#scan)" opacity=".5">'
             f'<animate attributeName="y" values="70;370;70" dur="9s" repeatCount="indefinite"/></rect>\n')

    # ---- right column: state, voice, the held request, stats
    L, RW = 322, 248
    states = [("LISTENING", 0, .25), ("PROCESSING", .25, .42), ("SPEAKING", .42, .62), ("AWAITING YES", .62, .86), ("DONE", .86, 1)]
    body += f'  <text class="m" x="{L}" y="92" font-size="10" letter-spacing="2" fill="{INK3}">STATE</text>\n'
    for name, a, b in states:
        vals = ";".join(["1" if a <= k / 100 < b else "0" for k in range(100)] + ["1" if a == 0 else "0"])
        still = 1 if name == "AWAITING YES" else 0
        body += (f'  <text class="m" x="{L}" y="118" font-size="17" letter-spacing="1.5" fill="{BRASS}" opacity="{still}">{name}'
                 f'<animate attributeName="opacity" values="{vals}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></text>\n')
    for i in range(24):
        x = L + i * 10.3
        ph = rng.random()
        hs = []
        for k in range(49):
            u = k / 48
            live = (u < .25) or (.42 <= u < .62)
            hs.append((5 + 28 * abs(math.sin(i * .7 + k * 1.9 + ph * 6))) if live else 2)
        hs[-1] = hs[0]
        hv = ";".join(f"{h:.1f}" for h in hs)
        yv = ";".join(f"{160 - h / 2:.1f}" for h in hs)
        body += (f'  <rect x="{x:.1f}" y="{160 - hs[0] / 2:.1f}" width="4" height="{hs[0]:.1f}" rx="2" fill="{BRASS}" opacity=".75">'
                 f'<animate attributeName="height" values="{hv}" dur="{T}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="y" values="{yv}" dur="{T}s" repeatCount="indefinite"/></rect>\n')
    body += (f'  <text class="m" x="{L}" y="206" font-size="11.5" fill="{INK3}">YOU  <tspan fill="{INK}">close chrome</tspan></text>\n'
             f'  <text class="m" x="{L}" y="226" font-size="11.5" fill="{INK3}">NYX  <tspan fill="{INK}">Close Chrome? 14 tabs.</tspan></text>\n')
    bw = (RW - 28 - 10) / 2
    body += (f'  <rect x="{L}" y="242" width="{RW}" height="62" rx="8" fill="#0d0d10" stroke="{BRASS}" stroke-opacity=".45"/>\n'
             f'  <text class="m" x="{L + 14}" y="262" font-size="9.5" letter-spacing="1.8" fill="{BRASS}">CONFIRM ACTION</text>\n'
             f'  <text class="m" x="{L + RW - 14}" y="262" font-size="9.5" fill="{INK3}" text-anchor="end">or say yes</text>\n'
             f'  <rect x="{L + 14}" y="272" width="{bw:.0f}" height="22" rx="4" fill="none" stroke="{INK3}"/>\n'
             f'  <text class="m" x="{L + 14 + bw / 2:.0f}" y="287" font-size="10" letter-spacing="2" fill="{INK2}" text-anchor="middle">DENY</text>\n'
             f'  <rect class="allow" x="{L + 24 + bw:.0f}" y="272" width="{bw:.0f}" height="22" rx="4" fill="{BRASS}"/>\n'
             f'  <text class="m" x="{L + 24 + bw * 1.5:.0f}" y="287" font-size="10" letter-spacing="2" fill="#09090b" text-anchor="middle">ALLOW</text>\n')
    stats = [("24", "tools"), ("198", "tests"), ("CPU", "no GPU")]
    sw = (RW - 16) / 3
    for i, (n, lbl) in enumerate(stats):
        x = L + i * (sw + 8)
        body += (f'  <rect x="{x:.0f}" y="318" width="{sw:.0f}" height="48" rx="8" fill="#0d0d10" stroke="{INK}" stroke-opacity=".06"/>\n'
                 f'  <text class="m" x="{x + 11:.0f}" y="342" font-size="17" fill="{BRASS}">{n}</text>\n'
                 f'  <text class="m" x="{x + 11:.0f}" y="358" font-size="9.5" fill="{INK3}">{lbl}</text>\n')

    # ---- bottom: the tool log, typed in step with the states
    R0, R1 = 44, SQ - 44
    body += f'  <text class="m" x="30" y="408" font-size="10" letter-spacing="2" fill="{INK3}">TOOLS</text>\n'
    log = [("open_app brave --incognito", "✓", .06), ("get_weather pune", "31°C, clear", .30),
           ("system_status disk", "ok", .38), ("close_app chrome", "held: asks first", .64), ("user said yes", "closed ✓", .86)]
    body += f"  <rect x='30' y='418' width='{SQ - 60}' height='{len(log) * 24 + 14}' rx='10' fill='#0d0d10' stroke='{INK}' stroke-opacity='.06'/>\n"
    for i, (cmd, val, at_) in enumerate(log):
        y = 440 + i * 24
        col = BRASS if val.startswith("held") else INK2
        body += (f'  <text class="m" x="{R0}" y="{y}" font-size="12" fill="{INK}"><tspan fill="{BRASS}">› </tspan>{cmd}</text>\n'
                 f'  <text class="m" x="{R1}" y="{y}" font-size="12" fill="{col}" text-anchor="end">{val}</text>\n')
        full = R1 - R0 + 8
        e = min(at_ + .05, .99)
        kt = f"0;0.02;{at_:.3f};{e:.3f};1"
        body += (f'  <rect x="{R0 - 4}" y="{y - 15}" width="0" height="21" fill="#0d0d10">'
                 f'<animate attributeName="width" values="0;{full};{full};0;0" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="x" values="{R0 - 4};{R0 - 4};{R0 - 4};{R0 - 4 + full};{R0 - 4 + full}" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/></rect>\n')
    body += f'  <text class="m" x="{SQ - 30}" y="{SQ - 22}" font-size="10.5" letter-spacing=".6" fill="{BRASS}" text-anchor="end">github.com/JSA-Masterchief/nyx-assistant</text>\n'

    css = (".ring { transform-box: view-box; transform-origin: ORIGIN; }"
           " .ring.a { animation: spin 40s linear infinite; } .ring.b { animation: spin 70s linear infinite reverse; }"
           " @keyframes spin { to { transform: rotate(360deg); } }"
           " .breathe { animation: breathe 4.5s ease-in-out infinite; }"
           " @keyframes breathe { 50% { transform: translateY(-3px); } }"
           " .sway { transform-box: view-box; transform-origin: 0 430px; animation: sway 7s ease-in-out infinite; }"
           " @keyframes sway { 0%, 100% { transform: rotate(-.9deg); } 50% { transform: rotate(.9deg); } }"
           " .allow { animation: pulse 1.6s ease-in-out infinite; } @keyframes pulse { 50% { opacity: .7; } }").replace("ORIGIN", f"{CX}px {CY}px")
    write("lab-nyx.svg", card("NYX · VOICE ASSISTANT", "asks before anything risky.",
                              "my own VRoid design, traced to vector", body, css, W=SQ, H=SQ))


def build_iot():
    """IoT Visualized, square: real renders of the site's own 3D models
    (rendered by iot_frames.py), each board turning on a brass stage, then
    swiping off as the next slides in. Under it, the board's name, specs and
    the mistake people make with it, a pager, and the project's numbers."""
    import json
    FR = os.path.join(ROOT, "assets", "iot-frames")
    boards = [
        ("esp32-devkitc", "ESP32-DevKitC V4", "38 pins · 3.3 V logic · Wi-Fi + Bluetooth", "GPIO12 pulled high at boot: it won't start"),
        ("arduino-uno-r3", "Arduino UNO R3", "32 pins · 5 V logic · ATmega328P", "D0 and D1 are the USB serial line"),
        ("raspberry-pi-pico", "Raspberry Pi Pico", "40 pins · 3.3 V logic · RP2040", "only GP26 to GP28 can read analog"),
        ("hc-sr04", "HC-SR04", "4 pins · 5 V · 40 kHz sonar", "5 V ECHO into an ESP32 fails the checker"),
    ]
    NF = 9                       # frames per board, a 48 degree swing
    S = 3.6                      # seconds per board
    T = S * len(boards)
    SW = .55                     # swipe duration
    DX = 300                     # swipe distance
    STEP = .05
    N = int(round(T / STEP))
    CX, CY = SQ / 2, 222
    IW, IH = 400, 300

    def b64(path):
        return base64.b64encode(io.open(path, "rb").read()).decode()

    def ease(u):
        return smooth(min(max(u, 0.0), 1.0))

    def slot_xy(i, tt):
        """x offset and opacity of board i at time tt: slides in at i*S, out at (i+1)*S."""
        t0 = i * S
        d = (tt - t0) % T
        if d < SW:                               # sliding in from the right
            u = ease(d / SW)
            return DX * (1 - u), u
        if d < S:                                # on stage
            return 0.0, 1.0
        if d < S + SW:                           # sliding out to the left
            u = ease((d - S) / SW)
            return -DX * u, 1 - u
        return DX, 0.0                           # waiting off stage

    back = (f'<radialGradient id="iglow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{BRASS}" stop-opacity=".15"/>'
            f'<stop offset="1" stop-color="{BRASS}" stop-opacity="0"/></radialGradient>'
            f'<pattern id="pcb" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="10" cy="10" r=".9" fill="{BRASS}" opacity=".16"/></pattern>'
            f'<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{BG}"/><stop offset=".18" stop-color="{BG}" stop-opacity="0"/>'
            f'<stop offset=".82" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}"/></linearGradient>'
            f'<clipPath id="stage"><rect x="30" y="60" width="{SQ - 60}" height="430"/></clipPath>')
    body = f'<defs>{back}</defs>\n'
    body += f'  <rect x="30" y="60" width="{SQ - 60}" height="330" fill="url(#pcb)"/>\n'
    body += f'  <ellipse cx="{CX}" cy="{CY + 20}" rx="230" ry="170" fill="url(#iglow)"/>\n'
    body += (f'  <circle class="ring a" cx="{CX}" cy="{CY}" r="150" fill="none" stroke="{BRASS}" stroke-opacity=".3" stroke-width="1.1" stroke-dasharray="2 9 40 9 120 14"/>\n'
             f'  <circle class="ring b" cx="{CX}" cy="{CY}" r="172" fill="none" stroke="{BRASS}" stroke-opacity=".16" stroke-dasharray="1 6"/>\n'
             f'  <ellipse cx="{CX}" cy="{CY + 128}" rx="170" ry="22" fill="none" stroke="{BRASS}" stroke-opacity=".35"/>\n'
             f'  <ellipse cx="{CX}" cy="{CY + 128}" rx="120" ry="14" fill="{BRASS}" fill-opacity=".05"/>\n')

    # frame crossfade inside a board: position swings 0..NF-1..0 once per slot
    def frame_ops(k):
        vals = []
        for n in range(int(round(S / STEP)) + 1):
            u = (n * STEP) / S
            pos = (NF - 1) * (1 - abs(1 - 2 * u))           # triangle wave 0 -> 8 -> 0
            vals.append("1" if k == int(round(pos)) else "0")       # crisp swaps: no ghosting
        return ";".join(vals)

    stage = ""
    info = ""
    for i, (bid, name, spec, gotcha) in enumerate(boards):
        xs, ops = [], []
        for n in range(N + 1):
            x, o = slot_xy(i, n * STEP)
            xs.append(f"{x:.1f} 0")
            ops.append(f"{o:.2f}")
        still_o = "1" if i == 0 else "0"
        move = (f'<animateTransform attributeName="transform" type="translate" values="{";".join(xs)}" dur="{T}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="{";".join(ops)}" dur="{T}s" repeatCount="indefinite"/>')
        imgs = ""
        for k in range(NF):
            still = "1" if k == NF // 2 else "0"
            imgs += (f'<image x="{CX - IW / 2:.0f}" y="{CY - IH / 2 - 8:.0f}" width="{IW}" height="{IH}" opacity="{still}" '
                     f'href="data:image/webp;base64,{b64(os.path.join(FR, f"{bid}_{k}.webp"))}">'
                     f'<animate attributeName="opacity" values="{frame_ops(k)}" dur="{S}s" calcMode="discrete" repeatCount="indefinite"/></image>')
        stage += f'  <g opacity="{still_o}">{move}{imgs}</g>\n'
        info += (f'  <g opacity="{still_o}">{move}'
                 f'<text class="t" x="{CX}" y="404" font-size="27" fill="{BRASS}" text-anchor="middle">{name}</text>'
                 f'<text class="m" x="{CX}" y="428" font-size="11" letter-spacing=".5" fill="{INK2}" text-anchor="middle">{spec}</text>'
                 f'<text class="m" x="{CX}" y="452" font-size="11" fill="{INK}" text-anchor="middle"><tspan fill="#d98b4f">!  </tspan>{gotcha}</text></g>\n')
    body += f'  <g clip-path="url(#stage)">\n{stage}{info}  </g>\n'
    body += f'  <rect x="30" y="60" width="{SQ - 60}" height="410" fill="url(#fade)"/>\n'
    # sweep line across the stage, like a scanner reading pins
    body += (f'  <rect x="{CX - 150}" y="90" width="300" height="1.2" fill="{BRASS}" opacity=".0">'
             f'<animate attributeName="y" values="90;350;90" dur="{S}s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0;.45;0" dur="{S}s" repeatCount="indefinite"/></rect>\n')

    # pager: the active board's dot stretches into a brass pill
    for i in range(len(boards)):
        x0 = CX - 42 + i * 26
        wv, xv, ov = [], [], []
        for n in range(N + 1):
            tt = n * STEP
            on = 1.0 if (tt - i * S) % T < S else 0.0
            wv.append("22" if on else "7")
            xv.append(f"{x0 - 7.5:.1f}" if on else f"{x0:.1f}")
            ov.append("1" if on else ".35")
        body += (f'  <rect x="{x0 - 7.5 if i == 0 else x0:.1f}" y="474" width="{22 if i == 0 else 7}" height="7" rx="3.5" fill="{BRASS}" opacity="{1 if i == 0 else .35}">'
                 f'<animate attributeName="width" values="{";".join(wv)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/>'
                 f'<animate attributeName="x" values="{";".join(xv)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="{";".join(ov)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></rect>\n')

    stats = [("1,148", "parts"), ("13,264", "pins explained"), ("6,894", "wires checked"), ("2,445", "sources cited")]
    bw = (SQ - 60 - 3 * 8) / 4
    for i, (n, lbl) in enumerate(stats):
        x = 30 + i * (bw + 8)
        body += (f'  <rect x="{x:.0f}" y="500" width="{bw:.0f}" height="50" rx="8" fill="#0d0d10" stroke="{INK}" stroke-opacity=".06"/>\n'
                 f'  <text class="m" x="{x + 12:.0f}" y="524" font-size="17" fill="{BRASS}">{n}</text>\n'
                 f'  <text class="m" x="{x + 12:.0f}" y="540" font-size="9.5" fill="{INK3}">{lbl}</text>\n')
    body += f'  <text class="m" x="{SQ - 30}" y="{SQ - 22}" font-size="10.5" letter-spacing=".6" fill="{BRASS}" text-anchor="end">github.com/JSA-Masterchief/iot-visualized</text>\n'
    css = (".ring { transform-box: view-box; transform-origin: ORIGIN; }"
           " .ring.a { animation: spin 40s linear infinite; } .ring.b { animation: spin 70s linear infinite reverse; }"
           " @keyframes spin { to { transform: rotate(360deg); } }").replace("ORIGIN", f"{CX:.0f}px {CY}px")
    write("lab-iot.svg", card("IOT VISUALIZED · 1,148 PARTS", "every pin, in 3D.",
                              "models built in Blender from datasheets", body, css, W=SQ, H=SQ))

def swipe_tracks(n_slots, S, SW=.55, DX=300, STEP=.05):
    """translate/opacity value lists for slot i of n, sampled every STEP over T = n*S."""
    T = S * n_slots
    N = int(round(T / STEP))

    def ease(u):
        return smooth(min(max(u, 0.0), 1.0))

    def at(i, tt):
        d = (tt - i * S) % T
        if d < SW:
            u = ease(d / SW)
            return DX * (1 - u), u
        if d < S:
            return 0.0, 1.0
        if d < S + SW:
            u = ease((d - S) / SW)
            return -DX * u, 1 - u
        return DX, 0.0
    out = []
    for i in range(n_slots):
        xs, ops = [], []
        for n in range(N + 1):
            x, o = at(i, n * STEP)
            xs.append(f"{x:.1f} 0")
            ops.append(f"{o:.2f}")
        out.append((f'<animateTransform attributeName="transform" type="translate" values="{";".join(xs)}" dur="{T}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{";".join(ops)}" dur="{T}s" repeatCount="indefinite"/>'))
    return out, T


def pager(n, S, T, cx, y, STEP=.05):
    s = ""
    N = int(round(T / STEP))
    for i in range(n):
        x0 = cx - (n - 1) * 13 + i * 26
        wv, xv, ov = [], [], []
        for k in range(N + 1):
            on = (k * STEP - i * S) % T < S
            wv.append("22" if on else "7")
            xv.append(f"{x0 - 7.5:.1f}" if on else f"{x0:.1f}")
            ov.append("1" if on else ".35")
        s += (f'  <rect x="{x0 - 7.5 if i == 0 else x0:.1f}" y="{y}" width="{22 if i == 0 else 7}" height="7" rx="3.5" fill="{BRASS}" opacity="{1 if i == 0 else .35}">'
              f'<animate attributeName="width" values="{";".join(wv)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/>'
              f'<animate attributeName="x" values="{";".join(xv)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/>'
              f'<animate attributeName="opacity" values="{";".join(ov)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></rect>\n')
    return s


def stat_row(stats, y=500):
    s = ""
    bw = (SQ - 60 - 3 * 8) / 4
    for i, (n, lbl) in enumerate(stats):
        x = 30 + i * (bw + 8)
        s += (f'  <rect x="{x:.0f}" y="{y}" width="{bw:.0f}" height="50" rx="8" fill="#0d0d10" stroke="{INK}" stroke-opacity=".06"/>\n'
              f'  <text class="m" x="{x + 12:.0f}" y="{y + 24}" font-size="17" fill="{BRASS}">{n}</text>\n'
              f'  <text class="m" x="{x + 12:.0f}" y="{y + 40}" font-size="9.5" fill="{INK3}">{lbl}</text>\n')
    return s


# ================================================================== vectr
def build_vectr():
    """vectr: a live map of Indian airspace. A radar sweep turns, planes fly
    between real airports drawing their trails, and the search bar types a
    boarding-pass flight number (AI865), resolves it to the ADS-B callsign
    (AIC865) and follows that flight from Mumbai to Delhi while its telemetry
    ticks through climb, cruise and descent. An illustration of the app; the
    real one reads live OpenSky data."""
    T = 12.0
    MX0, MX1, MY0, MY1 = 44, 372, 112, 384          # map area
    def P(lat, lon):
        return MX0 + (lon - 68) / 22 * (MX1 - MX0), MY0 + (30 - lat) / 22 * (MY1 - MY0)
    AP = {"DEL": (28.56, 77.10), "BOM": (19.09, 72.87), "PNQ": (18.58, 73.92), "BLR": (13.20, 77.71),
          "MAA": (12.99, 80.17), "HYD": (17.24, 78.43), "CCU": (22.65, 88.45), "GOI": (15.38, 73.83),
          "AMD": (23.07, 72.63), "JAI": (26.82, 75.81), "LKO": (26.76, 80.88), "COK": (10.15, 76.40)}
    body = (f'<defs><clipPath id="map"><rect x="30" y="60" width="356" height="332" rx="10"/></clipPath>'
            f'<radialGradient id="vglow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{BRASS}" stop-opacity=".12"/>'
            f'<stop offset="1" stop-color="{BRASS}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BRASS}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{BRASS}" stop-opacity=".28"/></linearGradient></defs>\n')
    body += f'  <rect x="30" y="60" width="356" height="332" rx="10" fill="#0b0b0e" stroke="{INK}" stroke-opacity=".07"/>\n'
    body += '  <g clip-path="url(#map)">\n'
    body += f'  <ellipse cx="{(MX0 + MX1) / 2}" cy="{(MY0 + MY1) / 2}" rx="210" ry="190" fill="url(#vglow)"/>\n'
    for lon in range(68, 92, 4):                      # graticule
        x, _ = P(0, lon)
        body += f'  <line x1="{x:.1f}" y1="{MY0 - 40}" x2="{x:.1f}" y2="{MY1 + 10}" stroke="{INK}" stroke-opacity=".05"/>\n'
    for lat in range(8, 32, 4):
        _, y = P(lat, 0)
        body += f'  <line x1="20" y1="{y:.1f}" x2="390" y2="{y:.1f}" stroke="{INK}" stroke-opacity=".05"/>\n'
        body += f'  <text class="m" x="36" y="{y - 3:.1f}" font-size="7.5" fill="{INK3}" opacity=".7">{lat}°N</text>\n'
    RCX, RCY = P(19.09, 72.87)                         # radar centred on Mumbai
    for r in (40, 80, 120, 160):
        body += f'  <circle cx="{RCX:.1f}" cy="{RCY:.1f}" r="{r}" fill="none" stroke="{BRASS}" stroke-opacity=".12" stroke-dasharray="2 5"/>\n'
    wedge = (f'M{RCX:.1f} {RCY:.1f} L{RCX + 200:.1f} {RCY:.1f} '
             f'A200 200 0 0 0 {RCX + 200 * math.cos(math.radians(-38)):.1f} {RCY + 200 * math.sin(math.radians(-38)):.1f} Z')
    body += (f'  <g class="sweep"><path d="{wedge}" fill="url(#sweep)"/>'
             f'<line x1="{RCX:.1f}" y1="{RCY:.1f}" x2="{RCX + 200:.1f}" y2="{RCY:.1f}" stroke="{BRASS}" stroke-opacity=".55"/></g>\n')
    for code, (lat, lon) in AP.items():
        x, y = P(lat, lon)
        body += (f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="2.4" fill="{INK2}"/>'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="{INK2}" stroke-opacity=".3"/>'
                 f'<text class="m" x="{x + 7:.1f}" y="{y + 3:.1f}" font-size="8.5" fill="{INK2}">{code}</text>\n')
    PLANE = "M9 0 L-4 -1.6 L-7 -7.5 L-9 -7.5 L-7.5 -1.6 L-11.5 -1.4 L-13.5 -4 L-15 -4 L-14 0 L-15 4 L-13.5 4 L-11.5 1.4 L-7.5 1.6 L-9 7.5 L-7 7.5 L-4 1.6 Z"

    def route(a, b, bend):
        x0, y0 = P(*AP[a]); x1, y1 = P(*AP[b])
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        cx, cy = mx - dy / L * bend, my + dx / L * bend
        return f"M{x0:.1f} {y0:.1f} Q{cx:.1f} {cy:.1f} {x1:.1f} {y1:.1f}"
    traffic = [("BLR", "CCU", 22, 15, 0), ("MAA", "AMD", -18, 13, -4), ("HYD", "JAI", 15, 16, -9),
               ("CCU", "COK", -20, 17, -3), ("GOI", "LKO", 16, 14, -7), ("DEL", "MAA", 14, 18, -12)]
    for i, (a, b, bend, dur, beg) in enumerate(traffic):
        d = route(a, b, bend)
        body += (f'  <path d="{d}" fill="none" stroke="{INK}" stroke-opacity=".07" stroke-dasharray="2 4"/>'
                 f'<path d="{d}" pathLength="1000" fill="none" stroke="{BRASS}" stroke-opacity=".35" stroke-width="1.1" stroke-dasharray="1000 1000" stroke-dashoffset="400">'
                 f'<animate attributeName="stroke-dashoffset" values="1000;0" dur="{dur}s" begin="{beg}s" repeatCount="indefinite"/></path>'
                 f'<path d="{PLANE}" fill="{INK2}" transform="scale(.8)"><animateMotion path="{d}" dur="{dur}s" begin="{beg}s" rotate="auto" repeatCount="indefinite"/></path>\n')
    # the followed flight: BOM -> DEL
    d = route("BOM", "DEL", 26)
    body += (f'  <path d="{d}" fill="none" stroke="{BRASS}" stroke-opacity=".25" stroke-dasharray="3 4"/>'
             f'<path d="{d}" pathLength="1000" fill="none" stroke="{BRASS}" stroke-width="2" stroke-dasharray="1000 1000" stroke-dashoffset="450">'
             f'<animate attributeName="stroke-dashoffset" values="1000;0" dur="{T}s" repeatCount="indefinite"/></path>\n'
             f'  <g><animateMotion path="{d}" dur="{T}s" rotate="auto" repeatCount="indefinite"/>'
             f'<circle r="13" fill="{BRASS}" opacity=".18"><animate attributeName="r" values="9;17;9" dur="1.6s" repeatCount="indefinite"/></circle>'
             f'<path d="{PLANE}" fill="{BRASS}" transform="scale(1.15)"/></g>\n'
             f'  <g><animateMotion path="{d}" dur="{T}s" repeatCount="indefinite"/>'
             f'<rect x="12" y="-24" width="62" height="16" rx="3" fill="#0d0d10" stroke="{BRASS}" stroke-opacity=".6"/>'
             f'<text class="m" x="43" y="-13" font-size="9" fill="{BRASS}" text-anchor="middle">AIC865</text></g>\n')
    body += '  </g>\n'
    # search bar: types the boarding-pass number, then resolves it
    body += (f'  <rect x="44" y="72" width="328" height="28" rx="6" fill="#0d0d10" stroke="{BRASS}" stroke-opacity=".45"/>\n'
             f'  <text class="m" x="56" y="90" font-size="12" fill="{INK}"><tspan fill="{BRASS}">› </tspan>AI865</text>\n'
             f'  <rect x="68" y="78" width="0" height="17" fill="#0d0d10">'
             f'<animate attributeName="width" values="46;46;0;0" keyTimes="0;.04;.14;1" dur="{T}s" repeatCount="indefinite"/>'
             f'<animate attributeName="x" values="68;68;114;114" keyTimes="0;.04;.14;1" dur="{T}s" repeatCount="indefinite"/></rect>\n'
             f'  <text class="m" x="360" y="90" font-size="10.5" fill="{INK2}" text-anchor="end">IATA → ICAO  <tspan fill="{BRASS}">AIC865</tspan>'
             f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;.15;.2;1" dur="{T}s" repeatCount="indefinite"/></text>\n')
    # telemetry panel, ticking with the flight
    X0 = 398
    body += (f'  <rect x="{X0}" y="60" width="172" height="332" rx="10" fill="#0d0d10" stroke="{INK}" stroke-opacity=".07"/>\n'
             f'  <text class="m" x="{X0 + 14}" y="84" font-size="9.5" letter-spacing="1.8" fill="{INK3}">TRACKING</text>\n'
             f'  <text class="t" x="{X0 + 14}" y="112" font-size="26" fill="{BRASS}">AIC865</text>\n'
             f'  <text class="m" x="{X0 + 14}" y="132" font-size="11" fill="{INK}">BOM <tspan fill="{BRASS}">→</tspan> DEL</text>\n')
    states = [  # (from u, ALT, GS, HDG, VS, phase)
        (0.00, "4,200 ft", "250 kt", "021°", "+2,400", "climbing out of Mumbai"),
        (0.16, "18,500 ft", "380 kt", "024°", "+1,900", "climbing, gaining speed"),
        (0.32, "FL350", "478 kt", "027°", "0", "cruising, steady"),
        (0.58, "FL350", "482 kt", "026°", "0", "cruising, about 300 km out"),
        (0.76, "21,000 ft", "390 kt", "031°", "-1,800", "descending toward Delhi"),
        (0.90, "6,500 ft", "240 kt", "282°", "-900", "on approach, likely DEL"),
    ]
    rows = [("ALT", 1), ("GS", 2), ("HDG", 3), ("V/S", 4)]
    for j, (lbl, _) in enumerate(rows):
        body += f'  <text class="m" x="{X0 + 14}" y="{168 + j * 30}" font-size="9" letter-spacing="1.4" fill="{INK3}">{lbl}</text>\n'
    body += f'  <text class="m" x="{X0 + 14}" y="{168 + 4 * 30}" font-size="9" letter-spacing="1.4" fill="{INK3}">SQUAWK</text>\n'
    body += f'  <text class="m" x="{X0 + 158}" y="{168 + 4 * 30}" font-size="13" fill="{INK}" text-anchor="end">2241</text>\n'
    body += (f'  <line x1="{X0 + 14}" y1="302" x2="{X0 + 158}" y2="302" stroke="{INK}" stroke-opacity=".08"/>\n'
             f'  <text class="m" x="{X0 + 14}" y="322" font-size="9" letter-spacing="1.4" fill="{BRASS}">AI INSIGHTS</text>\n')
    for k, st in enumerate(states):
        a = st[0]
        b = states[k + 1][0] if k + 1 < len(states) else 1.0
        vals = ";".join(["1" if a <= q / 100 < b else "0" for q in range(100)] + ["1" if k == 0 else "0"])
        still = "1" if k == 2 else "0"
        g = f'  <g opacity="{still}"><animate attributeName="opacity" values="{vals}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/>'
        for j, (lbl, idx) in enumerate(rows):
            g += f'<text class="m" x="{X0 + 158}" y="{168 + j * 30}" font-size="13" fill="{INK}" text-anchor="end">{st[idx]}</text>'
        words = st[5].split(", ")
        g += f'<text class="m" x="{X0 + 14}" y="344" font-size="10.5" fill="{INK}">{words[0]}{"," if len(words) > 1 else ""}</text>'
        if len(words) > 1:
            g += f'<text class="m" x="{X0 + 14}" y="360" font-size="10.5" fill="{INK}">{words[1]}</text>'
        body += g + '</g>\n'
    body += f'  <text class="m" x="{X0 + 14}" y="380" font-size="8.5" fill="{INK3}">computed on-device</text>\n'
    # under the map
    body += (f'  <text class="t" x="{SQ / 2}" y="426" font-size="27" fill="{BRASS}" text-anchor="middle">Type a flight number. Watch it fly.</text>\n'
             f'  <text class="m" x="{SQ / 2}" y="452" font-size="11" fill="{INK2}" text-anchor="middle">boarding-pass AI865 → ADS-B callsign AIC865 · live OpenSky data</text>\n'
             f'  <text class="m" x="{SQ / 2}" y="474" font-size="11" fill="{INK}" text-anchor="middle"><tspan fill="#d98b4f">●  </tspan>illustration · the real map reads live positions</text>\n')
    body += stat_row([("781", "airlines resolved"), ("260", "airports"), ("15 s", "live refresh"), ("$0", "hosting, no API keys")])
    body += f'  <text class="m" x="{SQ - 30}" y="{SQ - 22}" font-size="10.5" letter-spacing=".6" fill="{BRASS}" text-anchor="end">github.com/JSA-Masterchief/vectr</text>\n'
    css = (".sweep { transform-box: view-box; transform-origin: ORIGIN; animation: spin 6s linear infinite; }"
           " @keyframes spin { to { transform: rotate(360deg); } }").replace("ORIGIN", f"{RCX:.1f}px {RCY:.1f}px")
    write("lab-vectr.svg", card("VECTR · FLIGHT TRACKER", "every plane, live.",
                                "a static site and one small proxy Worker", body, css, W=SQ, H=SQ))


# ================================================================== DSA
def build_dsa():
    """DSA Visualized: three of its animations swipe past, each computed here
    the way the site's C++ prints its trace (every frame is full state):
    bubble sort, an inorder traversal of a BST, and a binary search."""
    S = 6.5
    STEP = .05
    moves, T = swipe_tracks(3, S)
    N = int(round(T / STEP))
    VX0, VX1 = 60, 540

    def local(i):
        """sample times (global) -> local time within slot i, or None when off stage."""
        out = []
        for n in range(N + 1):
            d = (n * STEP - i * S) % T
            out.append(d if d < S + .6 else None)
        return out

    scenes = []

    # ---- 1. bubble sort: the real trace of comparisons and swaps
    arr = [5, 2, 8, 1, 9, 3, 7, 4]
    frames = []                                   # (order of values by position, compared pair, sorted-from index)
    a = arr[:]
    n = len(a)
    srt = n
    for i in range(n - 1):
        for j in range(n - 1 - i):
            frames.append((a[:], (j, j + 1), srt))
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                frames.append((a[:], (j, j + 1), srt))
        srt = n - 1 - i
    frames.append((a[:], None, 0))
    comps = sum(1 for i in range(n - 1) for j in range(n - 1 - i))
    swaps = sum(1 for k in range(1, len(frames)) if frames[k][0] != frames[k - 1][0])
    run = 5.0
    dt = run / len(frames)
    bw, gap = 46, 14
    x0 = (SQ - (n * bw + (n - 1) * gap)) / 2
    loc = local(0)
    g = ""
    for v in arr:
        xs, fills = [], []
        for d in loc:
            if d is None:
                d = 0
            k = min(int(d / dt), len(frames) - 1)
            order, pair, sfrom = frames[k]
            pos = order.index(v)
            # glide during the step that moved it
            if k > 0:
                prev = frames[k - 1][0].index(v)
                u = smooth(min(1, (d - k * dt) / (dt * .8)))
                pos = prev + (pos - prev) * u
            xs.append(f"{x0 + pos * (bw + gap):.1f}")
            idx = order.index(v)
            if pair and idx in pair:
                fills.append(BRASS)
            elif idx >= sfrom:
                fills.append("#8a7140")
            else:
                fills.append("#2a2a30")
        h = 22 + v * 18
        g += (f'<rect x="{x0 + arr.index(v) * (bw + gap):.1f}" y="{290 - h}" width="{bw}" height="{h}" rx="4" fill="#2a2a30">'
              f'<animate attributeName="x" values="{";".join(xs)}" dur="{T}s" repeatCount="indefinite"/>'
              f'<animate attributeName="fill" values="{";".join(fills)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></rect>'
              f'<text class="m" x="{bw / 2:.0f}" y="306" font-size="11" fill="{INK2}" text-anchor="middle">{v}'
              f'<animate attributeName="x" values="{";".join(f"{float(x) + bw / 2:.1f}" for x in xs)}" dur="{T}s" repeatCount="indefinite"/></text>')
    scenes.append(("SORTING · BUBBLE SORT", g, "if (a[j] > a[j + 1]) swap(a[j], a[j + 1]);", len(frames),
                   "Bubble Sort", f"{comps} comparisons · {swaps} swaps · O(n²)", "each pass carries the largest value to the end"))

    # ---- 2. inorder traversal of a BST
    nodes = {4: (300, 118), 2: (200, 182), 6: (400, 182), 1: (150, 248), 3: (250, 248), 5: (350, 248), 7: (450, 248)}
    edges = [(4, 2), (4, 6), (2, 1), (2, 3), (6, 5), (6, 7)]
    order = [1, 2, 3, 4, 5, 6, 7]
    dt2 = .62
    loc = local(1)
    g = "".join(f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" stroke="{INK}" stroke-opacity=".18" stroke-width="1.5"/>' for a, b in edges)
    for v, (x, y) in nodes.items():
        fills, tfill = [], []
        for d in loc:
            k = -1 if d is None else int((d - .3) / dt2)
            seen = v in order[:max(0, min(k + 1, 7))]
            cur = 0 <= k < 7 and order[k] == v
            fills.append(BRASS if cur else ("#5c4a28" if seen else "#141418"))
            tfill.append("#09090b" if cur else INK)
        g += (f'<circle cx="{x}" cy="{y}" r="20" fill="#141418" stroke="{BRASS}" stroke-opacity=".6">'
              f'<animate attributeName="fill" values="{";".join(fills)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></circle>'
              f'<text class="m" x="{x}" y="{y + 5}" font-size="14" fill="{INK}" text-anchor="middle">{v}'
              f'<animate attributeName="fill" values="{";".join(tfill)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></text>')
    # output array filling
    ox0 = (SQ - 7 * 34) / 2
    for i, v in enumerate(order):
        ops = []
        for d in loc:
            k = -1 if d is None else int((d - .3) / dt2)
            ops.append("1" if k >= i else "0")
        g += (f'<rect x="{ox0 + i * 34}" y="284" width="30" height="24" rx="4" fill="none" stroke="{INK}" stroke-opacity=".15"/>'
              f'<text class="m" x="{ox0 + i * 34 + 15}" y="301" font-size="12" fill="{BRASS}" text-anchor="middle" opacity="0">{v}'
              f'<animate attributeName="opacity" values="{";".join(ops)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></text>')
    scenes.append(("TREES · INORDER TRAVERSAL", g, "inorder(n->left); out.push_back(n->val); inorder(n->right);", 7,
                   "Inorder Traversal", "7 nodes · 7 visits · O(n)", "left, node, right: a BST comes out sorted"))

    # ---- 3. binary search
    vals = [3, 8, 12, 17, 21, 26, 30, 37, 41, 45, 52, 58, 63, 70, 77]
    target = 21
    steps = []
    lo, hi = 0, len(vals) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        steps.append((lo, mid, hi))
        if vals[mid] == target:
            break
        if vals[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    dt3 = 1.25
    cw = 30
    cx0 = (SQ - len(vals) * cw) / 2
    loc = local(2)
    g = ""
    for i, v in enumerate(vals):
        ops, fills = [], []
        for d in loc:
            k = 0 if d is None else min(int(max(d - .4, 0) / dt3), len(steps) - 1)
            l, m, h = steps[k]
            ops.append("1" if l <= i <= h else ".22")
            found = vals[m] == target and i == m and d is not None and d - .4 >= k * dt3 + .5 and k == len(steps) - 1
            fills.append(BRASS if i == m else "#141418")
        g += (f'<rect x="{cx0 + i * cw + 1}" y="190" width="{cw - 2}" height="34" rx="4" fill="#141418" stroke="{INK}" stroke-opacity=".15">'
              f'<animate attributeName="fill" values="{";".join(fills)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/>'
              f'<animate attributeName="opacity" values="{";".join(ops)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></rect>'
              f'<text class="m" x="{cx0 + i * cw + cw / 2}" y="212" font-size="11" fill="{INK}" text-anchor="middle">{v}'
              f'<animate attributeName="opacity" values="{";".join(ops)}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></text>')
    for name, idx, ycap, col in (("lo", 0, 252, INK2), ("mid", 1, 172, BRASS), ("hi", 2, 252, INK2)):
        xs = []
        for d in loc:
            k = 0 if d is None else min(int(max(d - .4, 0) / dt3), len(steps) - 1)
            xs.append(f"{cx0 + steps[k][idx] * cw + cw / 2:.1f}")
        up = ycap < 190
        g += (f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(x + " 0" for x in xs)}" dur="{T}s" repeatCount="indefinite"/>'
              f'<path d="{"M-5 " + str(ycap + 4) + " L5 " + str(ycap + 4) + " L0 " + str(ycap + 11) if up else "M-5 " + str(ycap - 4) + " L5 " + str(ycap - 4) + " L0 " + str(ycap - 11)} Z" fill="{col}"/>'
              f'<text class="m" x="{0 if up else (-7 if name == "lo" else 7)}" y="{ycap - 2 if up else ycap + 8}" font-size="10" fill="{col}" '
              f'text-anchor="{"middle" if up else ("end" if name == "lo" else "start")}">{name}</text></g>')
    g += f'<text class="m" x="{SQ / 2}" y="290" font-size="11" fill="{INK2}" text-anchor="middle">target <tspan fill="{BRASS}">{target}</tspan></text>'
    scenes.append(("ARRAYS · BINARY SEARCH", g, "int mid = lo + (hi - lo) / 2;", len(steps),
                   "Binary Search", f"15 items · found in {len(steps)} looks · O(log n)", "halves what is left on every step"))

    body = (f'<defs><pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="10" cy="10" r=".9" fill="{BRASS}" opacity=".14"/></pattern>'
            f'<linearGradient id="dfade" x1="0" x2="1"><stop offset="0" stop-color="{BG}"/><stop offset=".035" stop-color="{BG}" stop-opacity="0"/>'
            f'<stop offset=".965" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}"/></linearGradient>'
            f'<clipPath id="dstage"><rect x="30" y="60" width="{SQ - 60}" height="420"/></clipPath></defs>\n')
    body += f'  <rect x="30" y="60" width="{SQ - 60}" height="290" fill="url(#dots)"/>\n'
    body += '  <g clip-path="url(#dstage)">\n'
    for i, (topic, viz, code, nframes, name, spec, note) in enumerate(scenes):
        still = "1" if i == 0 else "0"
        body += (f'  <g opacity="{still}">{moves[i]}'
                 f'<text class="m" x="44" y="92" font-size="10" letter-spacing="2" fill="{INK3}">{topic}</text>'
                 f'{viz}'
                 f'<rect x="44" y="322" width="{SQ - 88}" height="30" rx="6" fill="#0d0d10" stroke="{BRASS}" stroke-opacity=".3"/>'
                 f'<text class="m" x="58" y="341" font-size="10.5" fill="{INK}"><tspan fill="{BRASS}">› </tspan>{code.replace("<", "&lt;").replace(">", "&gt;")}</text>'
                 f'<text class="t" x="{SQ / 2}" y="398" font-size="27" fill="{BRASS}" text-anchor="middle">{name}</text>'
                 f'<text class="m" x="{SQ / 2}" y="422" font-size="11" fill="{INK2}" text-anchor="middle">{spec}</text>'
                 f'<text class="m" x="{SQ / 2}" y="446" font-size="11" fill="{INK}" text-anchor="middle"><tspan fill="{BRASS}">→  </tspan>{note}</text></g>\n')
    body += '  </g>\n'
    body += f'  <rect x="30" y="60" width="{SQ - 60}" height="400" fill="url(#dfade)"/>\n'
    body += f'  <text class="m" x="{SQ - 44}" y="92" font-size="9.5" fill="{INK3}" text-anchor="end">frames from <tspan fill="{BRASS}">steps.json</tspan></text>\n'
    body += pager(3, S, T, SQ / 2, 468)
    body += stat_row([("218", "concepts"), ("14", "modules"), ("3", "code languages"), ("CI", "every answer tested")])
    body += f'  <text class="m" x="{SQ - 30}" y="{SQ - 22}" font-size="10.5" letter-spacing=".6" fill="{BRASS}" text-anchor="end">github.com/JSA-Masterchief/DSA-Visualized</text>\n'
    write("lab-dsa.svg", card("DSA VISUALIZED · 218 CONCEPTS", "watch it think.",
                              "a complete course · every concept animated", body, "", W=SQ, H=SQ))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lab_squares
    lab_squares.install(globals())
    build_nyx()
    build_iot()
    build_vectr()
    build_dsa()
    lab_squares.build_robot_sq()
    lab_squares.build_findings_sq()
    lab_squares.build_signal_sq()
    lab_squares.build_beat_sq()
