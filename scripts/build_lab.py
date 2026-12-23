#!/usr/bin/env python3
"""Build the four animated "In motion" cards for the profile README.

    assets/lab-arm.svg       a robot arm restacking blocks (pick and place)
    assets/lab-findings.svg  a terminal that types out the findings
    assets/lab-signal.svg    an oscilloscope trace and its spectrum
    assets/lab-beat.svg      a live Teentaal cycle

Rules every card follows:
  - Readable with animation off. Some viewers (GitHub mobile, link previews)
    show SVGs without running them, so the base attribute values are always
    a sensible still frame, and nothing starts at opacity 0.
  - Animation is plain SVG (SMIL) and CSS: no script, works in an <img>.
  - The arm's motion is real inverse kinematics, sampled densely, so the
    joints and the carried block stay together instead of drifting apart.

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


def card(eyebrow, title, caption, body, extra_css=""):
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


# ===================================================================== arm
def build_arm():
    S = (300.0, 236.0)                 # shoulder
    L1, L2, G = 112.0, 100.0, 24.0     # upper arm, forearm, wrist-to-fingertip
    TABLE, B = 292.0, 28.0             # table top, block size
    LX, RX = 150.0, 450.0              # the two stack positions
    SAFE = 120.0                       # wrist height while travelling
    FPS = 20

    def ik(wx, wy):
        """Wrist position -> (shoulder, elbow, wrist) angles in degrees,
        clockwise from straight up, elbow-up solution, gripper pointing down."""
        dx, dy = wx - S[0], wy - S[1]
        d = min(math.hypot(dx, dy), L1 + L2 - 1e-6)
        c = (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)
        best = None
        for sgn in (1, -1):
            e = sgn * math.acos(max(-1.0, min(1.0, c)))
            alpha = math.atan2(dx, -dy)
            th1 = alpha - math.atan2(L2 * math.sin(e), L1 + L2 * math.cos(e))
            ex, ey = S[0] + L1 * math.sin(th1), S[1] - L1 * math.cos(th1)
            if best is None or ey < best[0]:            # keep the elbow high
                best = (ey, th1, e)
        _, th1, e = best
        s_deg, e_deg = math.degrees(th1), math.degrees(e)
        # check: forward kinematics lands on the requested wrist point
        fx = S[0] + L1 * math.sin(th1) + L2 * math.sin(th1 + e)
        fy = S[1] - L1 * math.cos(th1) - L2 * math.cos(th1 + e)
        assert abs(fx - wx) < 0.5 and abs(fy - wy) < 0.5, (wx, wy, fx, fy)
        return s_deg, e_deg, 180.0 - s_deg - e_deg

    def block_cy(level):
        return TABLE - B / 2 - B * level

    # blocks: A bottom, B, C top, all on the left stack
    stacks = {"L": ["A", "B", "C"], "R": []}
    pos = {k: (LX, block_cy(i)) for i, k in enumerate(stacks["L"])}
    moves = [("L", "R")] * 3 + [("R", "L")] * 3   # restack right, then back: loops seamlessly

    segs = []          # (duration, wrist_from, wrist_to, grip_from, grip_to, carried, place_info)
    wrist = (300.0, SAFE)
    OPEN, SHUT = 22.0, 15.5
    for src, dst in moves:
        sx = LX if src == "L" else RX
        dx_ = LX if dst == "L" else RX
        blk = stacks[src][-1]
        pick_y = block_cy(len(stacks[src]) - 1) - G
        place_y = block_cy(len(stacks[dst])) - G
        segs.append((0.55, wrist, (sx, SAFE), OPEN, OPEN, None))
        segs.append((0.30, (sx, SAFE), (sx, pick_y), OPEN, OPEN, None))
        segs.append((0.16, (sx, pick_y), (sx, pick_y), OPEN, SHUT, None))
        segs.append((0.30, (sx, pick_y), (sx, SAFE), SHUT, SHUT, blk))
        segs.append((0.60, (sx, SAFE), (dx_, SAFE), SHUT, SHUT, blk))
        segs.append((0.30, (dx_, SAFE), (dx_, place_y), SHUT, SHUT, blk))
        segs.append((0.16, (dx_, place_y), (dx_, place_y), SHUT, OPEN, ("place", blk, dx_, block_cy(len(stacks[dst])))))
        segs.append((0.30, (dx_, place_y), (dx_, SAFE), OPEN, OPEN, None))
        stacks[dst].append(stacks[src].pop())
        wrist = (dx_, SAFE)
    segs.append((0.45, wrist, (300.0, SAFE), OPEN, OPEN, None))      # back to centre, then loop
    total = sum(s[0] for s in segs)

    # sample the whole loop
    n = int(total * FPS)
    sh, el, wr, grip = [], [], [], []
    bpos = {k: [] for k in "ABC"}
    cur = {k: (LX, block_cy(i)) for i, k in enumerate("ABC")}
    seg_i, seg_t0 = 0, 0.0
    for i in range(n + 1):
        t = min(total, i / FPS)
        while seg_i < len(segs) - 1 and t > seg_t0 + segs[seg_i][0]:
            done = segs[seg_i]
            if isinstance(done[5], tuple):          # a placement just finished
                _, blk, x, cy = done[5]
                cur[blk] = (x, cy)
            seg_t0 += done[0]
            seg_i += 1
        dur, wf, wt, gf, gt, carry = segs[seg_i]
        u = smooth(max(0.0, min(1.0, (t - seg_t0) / dur)))
        wx, wy = wf[0] + (wt[0] - wf[0]) * u, wf[1] + (wt[1] - wf[1]) * u
        s_, e_, w_ = ik(wx, wy)
        sh.append(s_); el.append(e_); wr.append(w_)
        grip.append(gf + (gt - gf) * u)
        carried = carry if isinstance(carry, str) else (carry[1] if isinstance(carry, tuple) else None)
        for k in "ABC":
            if k == carried:
                cur[k] = (wx, wy + G)
            bpos[k].append(cur[k])

    def vals(seq, f="{:.1f}"):
        return ";".join(f.format(v) for v in seq)

    dur = f"{total:.2f}s"
    common = f'dur="{dur}" repeatCount="indefinite" calcMode="linear"'

    blocks = ""
    for idx, k in enumerate("ABC"):
        x0, y0 = bpos[k][0]
        tr = ";".join(f"{x - B / 2:.1f},{y - B / 2:.1f}" for x, y in bpos[k])
        blocks += (f'<g transform="translate({x0 - B / 2:.1f},{y0 - B / 2:.1f})">'
                   f'<animateTransform attributeName="transform" type="translate" values="{tr}" {common}/>'
                   f'<rect width="{B}" height="{B}" rx="4" fill="{TONES[idx]}" fill-opacity=".16" stroke="{TONES[idx]}" stroke-width="1.4"/>'
                   f'<text class="m" x="{B / 2}" y="{B / 2 + 4}" font-size="11" fill="{TONES[idx]}" text-anchor="middle">{k}</text></g>')

    g0 = grip[0]
    fingers = (f'<rect x="{-g0:.1f}" y="0" width="5" height="{G + 6}" rx="2" fill="{INK}" fill-opacity=".9">'
               f'<animate attributeName="x" values="{vals([-g for g in grip])}" {common}/></rect>'
               f'<rect x="{g0 - 5:.1f}" y="0" width="5" height="{G + 6}" rx="2" fill="{INK}" fill-opacity=".9">'
               f'<animate attributeName="x" values="{vals([g - 5 for g in grip])}" {common}/></rect>')

    link = 'rx="9" fill="#141418" stroke="{c}" stroke-width="1.6"'
    arm = f'''
  <line x1="40" y1="{TABLE}" x2="{W - 40}" y2="{TABLE}" stroke="{INK}" stroke-opacity=".14"/>
  <g stroke="{INK}" stroke-opacity=".06">{"".join(f'<line x1="{x}" y1="{TABLE + 4}" x2="{x - 8}" y2="{TABLE + 14}"/>' for x in range(60, W - 40, 14))}</g>
  {blocks}
  <rect x="{S[0] - 26}" y="{S[1] + 14}" width="52" height="{TABLE - S[1] - 14}" rx="6" fill="#141418" stroke="{INK}" stroke-opacity=".25"/>
  <g transform="translate({S[0]},{S[1]})">
    <g transform="rotate({sh[0]:.1f})">
      <animateTransform attributeName="transform" type="rotate" values="{vals(sh)}" {common}/>
      <rect x="-9" y="{-L1 - 9}" width="18" height="{L1 + 18}" {link.format(c=BRASS)}/>
      <g transform="translate(0,{-L1})">
        <g transform="rotate({el[0]:.1f})">
          <animateTransform attributeName="transform" type="rotate" values="{vals(el)}" {common}/>
          <rect x="-7" y="{-L2 - 7}" width="14" height="{L2 + 14}" {link.format(c=BRASS)}/>
          <g transform="translate(0,{-L2})">
            <g transform="rotate({wr[0]:.1f})">
              <animateTransform attributeName="transform" type="rotate" values="{vals(wr)}" {common}/>
              <g transform="rotate(180)">
                <rect x="-26" y="-6" width="52" height="8" rx="3" fill="{INK}" fill-opacity=".9"/>
                <g transform="translate(0,2)">{fingers}</g>
              </g>
              <circle r="6" fill="{BG}" stroke="{BRASS}" stroke-width="1.6"/>
            </g>
          </g>
          <circle r="8" fill="{BG}" stroke="{BRASS}" stroke-width="1.6"/>
        </g>
      </g>
      <circle r="11" fill="{BG}" stroke="{BRASS}" stroke-width="1.8"/><circle r="3" fill="{BRASS}"/>
    </g>
  </g>'''
    write("lab-arm.svg", card("THE ARM · ISAAC LAB", "pick, place, repeat.",
                              "illustration · my Isaac Lab policies reached 48/48 sequential tasks", arm))
    print(f"    arm loop {total:.1f}s, {n + 1} IK samples")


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
    T = 13.0
    y0, dy, cw = 86, 30, 7.9
    body, defs = "", ""
    t = 0.5
    for i, ln in enumerate(lines):
        prompt, text = ln[0], ln[1]
        value = ln[4] if len(ln) > 4 else ""
        full = W - 56          # the whole row: a narrower reveal clipped the right-aligned values
        typing = 1.2 if i == 0 else 0.55
        s, e = t / T, (t + typing) / T
        cid = f"l{i}"
        # base width is the full line: with animation off, every line shows
        defs += (f'<clipPath id="{cid}"><rect x="28" y="{y0 + i * dy - 16}" width="{full:.0f}" height="24">'
                 f'<animate attributeName="width" values="0;0;{full:.0f};{full:.0f}" keyTimes="0;{s:.3f};{e:.3f};1" '
                 f'dur="{T}s" repeatCount="indefinite"/></rect></clipPath>')
        y = y0 + i * dy
        mark = '<tspan fill="#c9a45c">✓ </tspan>' if i == len(lines) - 1 else ("" if i == 0 else '<tspan fill="#6d695f">→ </tspan>')
        row = f'<text class="m" x="30" y="{y}" font-size="13" fill="{ln[2]}"><tspan fill="#c9a45c">{prompt}</tspan>{mark}{text}</text>'
        if value:
            row += f'<text class="m" x="{W - 30}" y="{y}" font-size="13" fill="{BRASS}" text-anchor="end">{value}</text>'
        body += f'<g clip-path="url(#{cid})">{row}</g>'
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


if __name__ == "__main__":
    build_arm()
    build_findings()
    build_signal()
    build_beat()
