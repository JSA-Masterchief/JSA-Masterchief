"""Square versions of the four "in motion" cards (robot, findings, signal, beat), matching the project cards:
eyebrow and title at the top, a large animated stage, a row of four stats, and a caption.

Same rules as build_lab.py: plain SMIL/CSS (works inside an <img>), no animated clip-paths (GitHub's CSP breaks
them), and every base attribute is a readable still frame, so the card makes sense with animation off.
Imported by build_lab.py, which calls the build_*_sq() functions.
"""
import math
import random


def install(ns):
    """Pull the shared helpers (card, write, stat_row, swipe_tracks, pager, colours) from build_lab."""
    globals().update({k: ns[k] for k in ("card", "write", "stat_row", "swipe_tracks", "pager", "smooth",
                                         "BG", "INK", "INK2", "INK3", "BRASS", "SQ")})


def kv(points, T):
    """[(time_s, value), ...] -> (values, keyTimes) strings over a cycle of T seconds."""
    pts = sorted(points)
    if pts[0][0] > 0:
        pts.insert(0, (0, pts[0][1]))
    if pts[-1][0] < T:
        pts.append((T, pts[-1][1]))
    return ";".join(str(v) for _, v in pts), ";".join(f"{t / T:.4f}" for t, _ in pts)


def anim(attr, points, T, extra=""):
    v, k = kv(points, T)
    return f'<animate attributeName="{attr}" values="{v}" keyTimes="{k}" dur="{T}s" repeatCount="indefinite"{extra}/>'


# ======================================================================= robot
def build_robot_sq():
    T, N = 1.1, 44
    GROUND = 322.0
    L1, L2, STRIDE, DUTY, LIFT = 58.0, 60.0, 58.0, 0.6, 20.0
    BODY = (300.0, 200.0)
    HIPS = {"FR": (66, 18), "FL": (60, 16), "RR": (-66, 18), "RL": (-60, 16)}
    PHASE = {"FR": 0.0, "RL": 0.0, "FL": 0.5, "RR": 0.5}
    D = STRIDE / DUTY

    def foot_rel(ph):
        ph %= 1.0
        if ph < DUTY:
            return STRIDE / 2 - STRIDE * ph / DUTY, 0.0
        u = (ph - DUTY) / (1 - DUTY)
        return -STRIDE / 2 + STRIDE * (u * u * (3 - 2 * u)), -LIFT * math.sin(math.pi * u)

    def ik(dx, dy):
        d = min(math.hypot(dx, dy), L1 + L2 - 1e-6)
        c = (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)
        alpha = math.atan2(-dx, dy)
        best = None
        for sgn in (1, -1):
            k = sgn * math.acos(max(-1.0, min(1.0, c)))
            th = alpha - math.atan2(L2 * math.sin(k), L1 + L2 * math.cos(k))
            kx = -L1 * math.sin(th)
            if best is None or kx < best[0]:
                best = (kx, th, k)
        _, th, k = best
        fx = -L1 * math.sin(th) - L2 * math.sin(th + k)
        fy = L1 * math.cos(th) + L2 * math.cos(th + k)
        assert abs(fx - dx) < 0.5 and abs(fy - dy) < 0.5
        return math.degrees(th), math.degrees(k)

    bob, pitch, legs = [], [], {k: ([], []) for k in HIPS}
    for i in range(N + 1):
        ph = i / N
        b, p = 2.6 * math.cos(4 * math.pi * ph), 0.9 * math.sin(2 * math.pi * ph)
        bob.append(b); pitch.append(p)
        for k, (hx, hy) in HIPS.items():
            r = math.radians(p)
            wy = BODY[1] + b + hx * math.sin(r) + hy * math.cos(r)
            fx, fy = foot_rel(ph + PHASE[k])
            th, kn = ik(fx, (GROUND - 5) + fy - wy)
            legs[k][0].append(th - p); legs[k][1].append(kn)
    vals = lambda seq: ";".join(f"{v:.1f}" for v in seq)
    cm = f'dur="{T}s" repeatCount="indefinite"'

    def leg(k, near):
        hx, hy = HIPS[k]
        th, kn = legs[k]
        stroke, fill = (BRASS, "#16161b") if near else ("#6b5530", "#0f0f12")
        return f'''<g transform="translate({hx},{hy})"><g transform="rotate({th[0]:.1f})">
          <animateTransform attributeName="transform" type="rotate" values="{vals(th)}" {cm}/>
          <rect x="-7" y="-6" width="14" height="{L1 + 12}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>
          <g transform="translate(0,{L1})"><g transform="rotate({kn[0]:.1f})">
            <animateTransform attributeName="transform" type="rotate" values="{vals(kn)}" {cm}/>
            <rect x="-5" y="-4" width="10" height="{L2 + 6}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>
            <circle cy="{L2}" r="6" fill="{stroke}" fill-opacity="{1 if near else .6}"/>
          </g><circle r="6" fill="{BG}" stroke="{stroke}" stroke-width="1.5"/></g>
        </g><circle r="8" fill="{BG}" stroke="{stroke}" stroke-width="1.6"/></g>'''

    # far ridge (slow parallax), then the ground (moves at exactly the stance-foot speed)
    rng = random.Random(4)
    ridge = "M0,262 " + " ".join(f"L{x},{262 - 40 * abs(math.sin(x / 97)) - rng.uniform(0, 14):.0f}" for x in range(0, 1201, 30)) + " L1200,300 L0,300 Z"
    ticks = "".join(f'<line x1="{x:.1f}" y1="{GROUND + 6}" x2="{x - 10:.1f}" y2="{GROUND + 20}"/>' for x in [i * D / 4 for i in range(-2, int((SQ + 3 * D) / (D / 4)))])
    rocks = "".join(f'<rect x="{x:.1f}" y="{GROUND - h:.1f}" width="{w}" height="{h}" rx="3" fill="#141418" stroke="{INK}" stroke-opacity=".22"/>'
                    for x, w, h in [(70, 18, 9), (70 + 3.4 * D, 26, 12), (70 + 6.1 * D, 14, 7), (70 + 8.7 * D, 22, 10)])
    span = 11 * D
    stars = "".join(f'<circle cx="{rng.uniform(20, 580):.0f}" cy="{rng.uniform(70, 200):.0f}" r="{rng.uniform(.6, 1.3):.1f}" fill="{INK}" opacity="{rng.uniform(.12, .35):.2f}"/>' for _ in range(26))
    lidar = f'''<g transform="translate(96,-6)">
        <defs><linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="{BRASS}" stop-opacity=".5"/><stop offset="1" stop-color="{BRASS}" stop-opacity="0"/></linearGradient></defs>
        <g><animateTransform attributeName="transform" type="rotate" values="-6;16;-6" dur="2.6s" repeatCount="indefinite"/>
          <path d="M0,0 L250,-38 L250,38 Z" fill="url(#beam)"/>
          <line x1="0" y1="0" x2="240" y2="0" stroke="{BRASS}" stroke-opacity=".55" stroke-dasharray="2 6"/></g>
        <circle r="7" fill="{BG}" stroke="{BRASS}" stroke-width="1.6"/><circle class="eye" r="3.2" fill="{BRASS}"/></g>'''
    scene = f'''<g transform="translate(-75,-40) scale(1.25)">
  {stars}
  <g opacity=".5"><animateTransform attributeName="transform" type="translate" values="0,0;-600,0" dur="40s" repeatCount="indefinite"/>
    <path d="{ridge}" fill="#101014" stroke="{INK}" stroke-opacity=".1"/></g>
  <line x1="-100" y1="{GROUND}" x2="{SQ + 200}" y2="{GROUND}" stroke="{INK}" stroke-opacity=".18"/>
  <g><animateTransform attributeName="transform" type="translate" values="0,0;{-D:.2f},0" {cm}/><g stroke="{INK}" stroke-opacity=".09">{ticks}</g></g>
  <g><animateTransform attributeName="transform" type="translate" values="0,0;{-span:.1f},0" dur="{T * 11}s" repeatCount="indefinite"/>{rocks}<g transform="translate({span:.1f},0)">{rocks}</g></g>
  <ellipse cx="{BODY[0]}" cy="{GROUND + 3}" rx="120" ry="5" fill="#000" fill-opacity=".5"/>
  <g transform="translate({BODY[0]},{BODY[1] + bob[0]:.1f})">
    <animateTransform attributeName="transform" type="translate" values="{";".join(f"{BODY[0]},{BODY[1] + b:.1f}" for b in bob)}" {cm}/>
    <g transform="rotate({pitch[0]:.1f})"><animateTransform attributeName="transform" type="rotate" values="{vals(pitch)}" {cm}/>
      {leg("FL", False)}{leg("RL", False)}
      <rect x="-92" y="-26" width="184" height="46" rx="16" fill="#141418" stroke="{BRASS}" stroke-width="1.7"/>
      <rect x="-70" y="-17" width="104" height="10" rx="5" fill="{BRASS}" fill-opacity=".12"/>
      <text class="m" x="-60" y="10" font-size="9" letter-spacing="2" fill="{INK3}">JSA-01</text>
      <path d="M84,-22 q22,2 26,16 q2,12 -14,16 l-12,0 Z" fill="#141418" stroke="{BRASS}" stroke-width="1.6"/>
      {lidar}
      {leg("FR", True)}{leg("RR", True)}
    </g></g></g>'''
    # telemetry: each leg's thigh angle, the real IK solution, as a live bar
    tele = f'<text class="m" x="30" y="414" font-size="9.5" letter-spacing="1.4" fill="{INK3}">THIGH ANGLE · LIVE IK</text>\n'
    for j, k in enumerate(["FL", "FR", "RL", "RR"]):
        th = legs[k][0]
        x = 30 + j * 136
        w = [f"{min(96, 4 + abs(a) * 2.0):.1f}" for a in th]
        tele += (f'  <text class="m" x="{x}" y="440" font-size="10" fill="{INK2}">{k}</text>\n'
                 f'  <rect x="{x + 24}" y="431" width="96" height="10" rx="5" fill="#141418"/>\n'
                 f'  <rect x="{x + 24}" y="431" width="{w[0]}" height="10" rx="5" fill="{BRASS if k in ("FR", "RR") else "#8a6c37"}">'
                 f'<animate attributeName="width" values="{";".join(w)}" {cm}/></rect>\n')
    hud = (f'  <g class="m" font-size="9.5" letter-spacing="1.2" fill="{INK3}"><text x="30" y="80">GAIT  TROT</text>'
           f'<text x="30" y="96">FREQ  {1 / T:.2f} HZ</text><text x="30" y="112">LIDAR <tspan fill="{BRASS}">● SCANNING</tspan></text></g>\n')
    body = scene + "\n" + hud + tele + stat_row([("IK", "every joint solved"), ("trot", "diagonal gait"), ("1,024", "parallel envs (my RL)"), ("PPO", "policy training")])
    write("lab-robot.svg", card("THE ROBOT · LEGGED LOCOMOTION", "walk before you run.",
                                "illustration · inverse-kinematics trot · my RL: PPO over 1,024 parallel envs",
                                body, "@keyframes glow { 50% { opacity: .35; } } .eye { animation: glow 1.4s ease-in-out infinite; }", W=SQ, H=SQ))


# ==================================================================== findings
def build_findings_sq():
    """Five findings, one per slide, each with its own animated chart. Numbers are the ones on the old card."""
    S = 3.4
    tracks, T = swipe_tracks(5, S)
    X0, Y0 = 60, 150                    # chart area: x 60..540, y 150..410

    def at(i, dt):                      # absolute time in the cycle: dt seconds after slide i arrives
        return round(i * S + dt, 3)

    def bar(i, x, label, frm, to, col, maxv=100.0):
        """A bar that grows (or shrinks) from frm to to after slide i arrives; base value = final."""
        H = 200
        hf, ht = H * frm / maxv, H * to / maxv
        base = Y0 + 230
        pts_h = [(0, f"{hf:.1f}"), (at(i, .5), f"{hf:.1f}"), (at(i, 1.6), f"{ht:.1f}")]
        pts_y = [(0, f"{base - hf:.1f}"), (at(i, .5), f"{base - hf:.1f}"), (at(i, 1.6), f"{base - ht:.1f}")]
        return (f'<rect x="{x}" y="{base - ht:.1f}" width="96" height="{ht:.1f}" rx="10" fill="{col}">{anim("height", pts_h, T)}{anim("y", pts_y, T)}</rect>'
                f'<text class="m" x="{x + 48}" y="{base + 24}" font-size="11" fill="{INK2}" text-anchor="middle">{label}</text>')

    slides = []
    # 1. abstention 14% -> 4%
    s = (f'<text class="t" x="300" y="128" font-size="30" fill="{INK}" text-anchor="middle">abstention fell with retrieval</text>'
         + bar(0, 170, "closed-book", 14, 14, "#6b5530", 16) + bar(0, 334, "with retrieval", 14, 4, BRASS, 16)
         + f'<text class="m" x="218" y="{Y0 + 230 - 200 * 14 / 16 - 12:.0f}" font-size="18" fill="{INK2}" text-anchor="middle">14%</text>'
         + f'<text class="m" x="382" y="{Y0 + 230 - 200 * 4 / 16 - 12:.0f}" font-size="22" fill="{BRASS}" text-anchor="middle">4%</text>')
    slides.append(s)
    # 2. 1-NN scores 100% on the standard protocol -> leakage
    r, cx, cy = 92, 300, 290
    circ = 2 * math.pi * r
    s = (f'<text class="t" x="300" y="128" font-size="30" fill="{INK}" text-anchor="middle">a 1-NN baseline scored 100%</text>'
         f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#1a1a20" stroke-width="16"/>'
         f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{BRASS}" stroke-width="16" stroke-linecap="round" transform="rotate(-90 {cx} {cy})" '
         f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="0">{anim("stroke-dashoffset", [(0, f"{circ:.1f}"), (at(1, .5), f"{circ:.1f}"), (at(1, 1.8), "0")], T)}</circle>'
         f'<text class="m" x="{cx}" y="{cy + 8}" font-size="34" fill="{BRASS}" text-anchor="middle">100%</text>'
         f'<rect x="{cx - 62}" y="{cy + r + 20}" width="124" height="26" rx="13" fill="#3a1b17" stroke="#ff7a6b"/>'
         f'<text class="m" x="{cx}" y="{cy + r + 37}" font-size="12" fill="#ffc7bf" text-anchor="middle">= data leakage</text>')
    slides.append(s)
    # 3. one poisoned doc hijacks ~70% of requests: 100 dots, 70 turn coral
    rng = random.Random(9)
    order = list(range(100)); rng.shuffle(order)
    hijack = set(order[:70])
    dots = ""
    for n in range(100):
        gx, gy = 165 + (n % 10) * 27, 152 + (n // 10) * 24
        if n in hijack:
            k = order.index(n)
            tt = at(2, .4 + k * 0.016)
            dots += f'<circle cx="{gx}" cy="{gy}" r="8" fill="#ff7a6b">{anim("fill", [(0, "#2a2824"), (tt, "#2a2824"), (tt + .05, "#ff7a6b")], T, " calcMode=\"discrete\"")}</circle>'
        else:
            dots += f'<circle cx="{gx}" cy="{gy}" r="8" fill="#2a2824"/>'
    s = (f'<text class="t" x="300" y="128" font-size="30" fill="{INK}" text-anchor="middle">one poisoned document</text>' + dots
         + f'<text class="m" x="300" y="410" font-size="13" fill="{INK2}" text-anchor="middle">hijacked <tspan fill="#ff7a6b" font-size="18">~70%</tspan> of requests</text>')
    slides.append(s)
    # 4. camera-only policy 39% -> 76% after a bug fix
    s = (f'<text class="t" x="300" y="128" font-size="30" fill="{INK}" text-anchor="middle">one bug fix, nearly double</text>'
         + bar(3, 170, "before the fix", 39, 39, "#6b5530") + bar(3, 334, "after the fix", 39, 76, BRASS)
         + f'<text class="m" x="218" y="{Y0 + 230 - 200 * .39 - 12:.0f}" font-size="18" fill="{INK2}" text-anchor="middle">39%</text>'
         + f'<text class="m" x="382" y="{Y0 + 230 - 200 * .76 - 12:.0f}" font-size="22" fill="{BRASS}" text-anchor="middle">76%</text>')
    slides.append(s)
    # 5. reward hacking: idling paid more than finishing
    s = (f'<text class="t" x="300" y="128" font-size="30" fill="{INK}" text-anchor="middle">the reward paid for idling</text>'
         + bar(4, 170, "idle", 0, 82, "#ff7a6b") + bar(4, 334, "finish the task", 0, 55, "#6b5530")
         + f'<text class="m" x="300" y="200" font-size="22" fill="#ff7a6b" text-anchor="middle">idle &gt; finish</text>')
    slides.append(s)

    body = f'  <text class="m" x="30" y="84" font-size="12" fill="{INK2}"><tspan fill="{BRASS}">$ </tspan>python measure.py --everything<tspan class="cur" fill="{BRASS}"> ▌</tspan></text>\n'
    for i, (s, tr) in enumerate(zip(slides, tracks)):
        body += f'  <g opacity="{1 if i == 0 else 0}">{tr}{s}</g>\n'
    body += pager(5, S, T, 300, 462)
    body += stat_row([("5", "findings"), ("3", "projects measured"), ("70", "tests (rag-abstain)"), ("1.8 ms", "ONNX inference")])
    write("lab-findings.svg", card("THE FINDINGS", "measured, not assumed.",
                                   "every number is from a project on this profile · rag-abstain, bearing-shift, isaac lab",
                                   body, ".cur { animation: blink 1s steps(1) infinite; }", W=SQ, H=SQ))


# ====================================================================== signal
def build_signal_sq():
    PER = 300
    rng = random.Random(7)
    NOISE = [rng.gauss(0, 0.05) for _ in range(PER // 2)]

    def sig(x):
        u = x / PER * 2 * math.pi
        shaft = 0.32 * math.sin(u * 2) + 0.12 * math.sin(u * 4 + 0.9)
        ph = (x % (PER / 6)) / (PER / 6)
        ring = 0.95 * math.exp(-ph * 7) * math.sin(ph * 2 * math.pi * 7)
        return shaft + ring + NOISE[int(x // 2) % len(NOISE)]
    mid, amp = 150, 56
    trace = "M" + " L".join(f"{x},{mid - sig(x) * amp:.1f}" for x in range(0, 3 * PER + 1, 2))
    N = 300
    xs = [sig(i * PER / N) for i in range(N)]
    mags = []
    for k in range(1, 49):
        re = sum(v * math.cos(2 * math.pi * k * i / N) for i, v in enumerate(xs))
        im = sum(v * math.sin(2 * math.pi * k * i / N) for i, v in enumerate(xs))
        mags.append(math.hypot(re, im))
    peak = max(mags)
    base, hmax, bw = 330, 82, (SQ - 60) / len(mags)
    bars = ""
    for i, m in enumerate(mags):
        h = max(2.0, hmax * math.log10(1 + 400 * m / peak) / math.log10(401))
        x = 30 + i * bw
        fault = (i + 1) % 6 == 0                           # six impacts per shaft period: the fault rate and its harmonics
        col = BRASS if fault else "#8a6c37"
        bars += (f'<g transform="translate({x:.1f},{base})"><rect x="0" y="{-h:.1f}" width="{bw - 3:.1f}" height="{h:.1f}" rx="1.5" fill="{col}" fill-opacity="{.95 if fault else .45}">'
                 f'<animateTransform attributeName="transform" type="scale" values="1 1;1 .8;1 1.05;1 1" dur="1.3s" begin="{(i % 7) * 0.09:.2f}s" repeatCount="indefinite"/></rect></g>')
        if fault and (i + 1) <= 18:
            bars += f'<text class="m" x="{x + bw / 2 - 1.5:.1f}" y="{base - h - 8:.1f}" font-size="9" fill="{BRASS}" text-anchor="middle">{(i + 1) // 6}×</text>'
    # pipeline: window -> ONNX -> verdict, with packets flowing through
    py = 412
    boxes = [(30, "window", "2,048 samples"), (222, "ONNX model", "1.8 ms"), (414, "verdict", "outer race")]
    pipe = ""
    for bx, t1, t2 in boxes:
        hl = t1 == "verdict"
        pipe += (f'<rect x="{bx}" y="{py - 26}" width="156" height="52" rx="10" fill="{"#2a2210" if hl else "#0d0d10"}" stroke="{BRASS}" stroke-opacity="{.8 if hl else .3}"/>'
                 f'<text class="m" x="{bx + 78}" y="{py - 4}" font-size="12" fill="{INK}" text-anchor="middle">{t1}</text>'
                 f'<text class="m" x="{bx + 78}" y="{py + 14}" font-size="10.5" fill="{BRASS if hl else INK3}" text-anchor="middle">{t2}</text>')
    for a, b in ((186, 222), (378, 414)):
        pipe += f'<line x1="{a}" y1="{py}" x2="{b}" y2="{py}" stroke="{BRASS}" stroke-opacity=".4"/>'
    for d in (0, .6, 1.2):
        pipe += (f'<circle cx="186" cy="{py}" r="3.5" fill="{BRASS}"><animate attributeName="cx" values="186;222;222;378;414" keyTimes="0;.25;.5;.75;1" dur="1.8s" begin="{d}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="1;1;0;1;1" keyTimes="0;.25;.26;.5;1" dur="1.8s" begin="{d}s" repeatCount="indefinite"/></circle>')
    win = (f'<rect x="30" y="86" width="90" height="128" rx="6" fill="{BRASS}" fill-opacity=".07" stroke="{BRASS}" stroke-opacity=".5" stroke-dasharray="4 4">'
           f'<animate attributeName="x" values="30;480" dur="3.6s" repeatCount="indefinite"/></rect>')
    body = f'''
  <g stroke="{INK}" stroke-opacity=".05">{"".join(f'<line x1="{x}" y1="80" x2="{x}" y2="220"/>' for x in range(30, SQ - 20, 54))}
    <line x1="30" y1="{mid}" x2="{SQ - 30}" y2="{mid}" stroke-opacity=".12"/></g>
  <svg x="30" y="80" width="{SQ - 60}" height="140" viewBox="0 80 {SQ - 60} 140" overflow="hidden">
    <g class="drift"><path d="{trace}" fill="none" stroke="{BRASS}" stroke-opacity=".18" stroke-width="5"/>
    <path d="{trace}" fill="none" stroke="{BRASS}" stroke-width="1.5"/></g></svg>
  {win}
  <text class="m" x="30" y="74" font-size="9.5" letter-spacing="1.2" fill="{INK3}">VIBRATION · ACCELEROMETER</text>
  <text class="m" x="30" y="240" font-size="9.5" letter-spacing="1.2" fill="{INK3}">SPECTRUM · <tspan fill="{BRASS}">FAULT RATE AND HARMONICS</tspan></text>
  <line x1="30" y1="{base + .5}" x2="{SQ - 30}" y2="{base + .5}" stroke="{INK}" stroke-opacity=".12"/>
  {bars}
  {pipe}
''' + stat_row([("1.8 ms", "per window"), ("ONNX", "deployed model"), ("CWRU", "benchmark data"), ("shift", "tested across domains")])
    write("lab-signal.svg", card("THE SIGNAL · BEARING VIBRATION", "listen to the machine.",
                                 "simulated outer-race fault · the spectrum is a real DFT of the trace above it", body,
                                 f"@keyframes drift {{ to {{ transform: translateX(-{PER}px); }} }} .drift {{ animation: drift 7s linear infinite; }}", W=SQ, H=SQ))


# ======================================================================== beat
def build_beat_sq():
    BOLS = ["Dha", "Dhin", "Dhin", "Dha", "Dha", "Dhin", "Dhin", "Dha", "Dha", "Tin", "Tin", "Ta", "Ta", "Dhin", "Dhin", "Dha"]
    MARK = {0: "X", 4: "2", 8: "0", 12: "3"}
    T = 6.4
    cx, cy, R = 300, 240, 118
    out = ""
    # vibhag arcs: four groups of four; the khali group is muted
    for g in range(4):
        a0, a1 = math.radians(g * 90 - 90 + 3), math.radians(g * 90 - 3)
        x0, y0, x1, y1 = cx + math.cos(a0) * (R + 34), cy + math.sin(a0) * (R + 34), cx + math.cos(a1) * (R + 34), cy + math.sin(a1) * (R + 34)
        out += f'<path d="M{x0:.1f},{y0:.1f} A{R + 34},{R + 34} 0 0 1 {x1:.1f},{y1:.1f}" fill="none" stroke="{INK3 if g == 2 else BRASS}" stroke-opacity="{.25 if g == 2 else .45}" stroke-width="3" stroke-linecap="round"/>'
    out += "".join(f'<circle cx="{cx}" cy="{cy}" r="{R * f:.0f}" fill="none" stroke="{BRASS}" stroke-opacity="{o}"/>' for f, o in ((0.55, .06), (0.75, .09), (1.0, .14)))
    strip = ""
    for b in range(16):
        a = math.radians(b / 16 * 360 - 90)
        x, y = cx + math.cos(a) * R, cy + math.sin(a) * R
        k = b / 16
        khali = 8 <= b < 12
        col = INK3 if khali else BRASS
        if k == 0:
            kt, rv, ov = [0, 0.09, 0.999, 1], ["11", "5", "5", "11"], ["1", ".45", ".45", "1"]
        else:
            kt, rv, ov = [0, k - 0.001, k, min(1.0, k + 0.09), 1], ["5", "5", "11", "5", "5"], [".45", ".45", "1", ".45", ".45"]
        ks = ";".join(f"{v:.3f}" for v in kt)
        out += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{col}" fill-opacity=".45">'
                f'<animate attributeName="r" values="{";".join(rv)}" keyTimes="{ks}" dur="{T}s" repeatCount="indefinite"/>'
                f'<animate attributeName="fill-opacity" values="{";".join(ov)}" keyTimes="{ks}" dur="{T}s" repeatCount="indefinite"/></circle>')
        # a ripple leaves each beat as it is struck
        st = k * T
        out += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="none" stroke="{col}" stroke-opacity="0">'
                f'<animate attributeName="r" values="6;30" dur=".9s" begin="{st:.2f}s;r{b}.end+{T - .9:.2f}s" id="r{b}"/>'
                f'<animate attributeName="stroke-opacity" values=".7;0" dur=".9s" begin="{st:.2f}s;r{b}.end+{T - .9:.2f}s"/></circle>')
        lx, ly = cx + math.cos(a) * R * 1.31, cy + math.sin(a) * R * 1.31
        out += f'<text class="m" x="{lx:.1f}" y="{ly + 4:.1f}" font-size="11.5" fill="{INK3 if khali else INK2}" text-anchor="middle">{BOLS[b]}</text>'
        if b in MARK:
            mx, my = cx + math.cos(a) * R * .8, cy + math.sin(a) * R * .8
            out += f'<text class="m" x="{mx:.1f}" y="{my + 4:.1f}" font-size="11" fill="#d4734f" text-anchor="middle">{MARK[b]}</text>'
        # the 16-step strip under the wheel lights in sync
        sx = 30 + b * 34 + (b // 4) * 4
        strip += (f'<rect x="{sx}" y="430" width="30" height="34" rx="6" fill="{"#141418" if khali else "#1a1710"}" stroke="{col}" stroke-opacity=".35">'
                  f'<animate attributeName="fill" values="{"#141418" if khali else "#1a1710"};{"#3a3630" if khali else "#5a4720"};{"#141418" if khali else "#1a1710"}" keyTimes="0;.15;1" dur="{T / 16:.2f}s" begin="{st:.2f}s;s{b}.end+{T - T / 16:.2f}s" id="s{b}"/></rect>'
                  f'<text class="m" x="{sx + 15}" y="451" font-size="9.5" fill="{INK3 if khali else INK2}" text-anchor="middle">{BOLS[b]}</text>')
    hand = (f'<g transform="translate({cx},{cy})"><g><animateTransform attributeName="transform" type="rotate" values="0;360" dur="{T}s" repeatCount="indefinite"/>'
            f'<line x1="0" y1="0" x2="0" y2="{-R - 14}" stroke="{INK}" stroke-opacity=".35"/><circle cy="{-R}" r="15" fill="none" stroke="{BRASS}" stroke-opacity=".55"/></g></g>')
    body = f'''
  {out}
  {hand}
  <text class="t" x="{cx}" y="{cy - 4}" font-size="30" fill="{BRASS}" text-anchor="middle">Teentaal</text>
  <text class="m" x="{cx}" y="{cy + 18}" font-size="10.5" letter-spacing="1" fill="{INK3}" text-anchor="middle">16 BEATS · 4 × 4</text>
  <text class="m" x="30" y="420" font-size="9.5" letter-spacing="1.2" fill="{INK3}">THEKA · ONE CYCLE</text>
  {strip}
''' + stat_row([("16", "beats per cycle"), ("4", "vibhags of 4"), ("6.4 s", "per cycle"), ("Visharad", "tabla degree")])
    write("lab-beat.svg", card("THE BEAT · TABLA VISHARAD", "keep time.",
                               "X sam · 2 and 3 tali · 0 khali · one cycle every 6.4 seconds", body, "", W=SQ, H=SQ))
