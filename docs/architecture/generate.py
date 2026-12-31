#!/usr/bin/env python3
"""Generate docs/architecture/architecture.svg, an animated, dark-theme diagram.

The SVG is self-contained (icons from docs/architecture/icons/ are embedded as
data URIs) and animates with CSS + SMIL, which GitHub plays inside a README.

Usage:
    python3 docs/architecture/generate.py            # writes the animated SVG
    python3 docs/architecture/generate.py --png      # also a static PNG snapshot (needs google-chrome)
"""
import base64
import pathlib
import shutil
import subprocess
import sys
import tempfile
from html import escape

HERE = pathlib.Path(__file__).resolve().parent
ICONS = HERE / "icons"
W, H = 1400, 760
FONT = "Inter, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"

BG, CARD, TILE, EDGE = "#0B1220", "#111A2E", "#1A2742", "#26344F"
TXT, SUB, DIM = "#E2E8F0", "#94A3B8", "#64748B"
REQ, SCALE, METRIC, STORE = "#38BDF8", "#F59E0B", "#94A3B8", "#34D399"
EKS, GPU = "#F97316", "#76B900"
SVG_TINT = {"nvidia": GPU}
INVERT = {"users"}  # dark glyphs that need inverting on a dark background

out = []


def uri(name):
    png = ICONS / f"{name}.png"
    if png.exists():
        return "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
    svg = (ICONS / f"{name}.svg").read_text()
    if name in SVG_TINT:
        svg = svg.replace("<svg ", f'<svg fill="{SVG_TINT[name]}" ', 1)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def icon(name, x, y, s, cls=None):
    extra = ' filter="url(#invert)"' if name in INVERT else ""
    if cls:
        extra += f' class="{cls}"'
    out.append(f'<image href="{uri(name)}" x="{x}" y="{y}" width="{s}" height="{s}" '
               f'preserveAspectRatio="xMidYMid meet"{extra}/>')


def text(x, y, s, size=12, weight=400, color=SUB, anchor="start"):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}"{w}{a}>{escape(s)}</text>')


def frame(x, y, w, h, color, label, ic=None, dash=None, opacity=0.8):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{color}" fill-opacity="0.03" '
               f'stroke="{color}" stroke-opacity="{opacity}" stroke-width="1.5"{d}/>')
    tx = x + 16
    if ic:
        icon(ic, x + 14, y + 10, 22)
        tx = x + 44
    text(tx, y + 27, label, 13, 700, color)


def card(x, y, w, h, ic, title, sub, isize=40, cls=None):
    """Vertical card: icon tile on top, title and subtitle centred below."""
    c = f' class="{cls}"' if cls else ""
    out.append(f'<rect{c} x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{CARD}" stroke="{EDGE}" '
               f'stroke-width="1.2"/>')
    cx = x + w / 2
    t = isize + 16
    out.append(f'<rect x="{cx - t / 2}" y="{y + 12}" width="{t}" height="{t}" rx="12" fill="{TILE}"/>')
    icon(ic, cx - isize / 2, y + 20, isize)
    text(cx, y + t + 34, title, 14, 700, TXT, "middle")
    if sub:
        text(cx, y + t + 52, sub, 11.5, 400, SUB, "middle")


def line(pts, color, cls, width=2.5):
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    # faint rail + animated dashes on top
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="0.18" stroke-width="{width + 3}" '
               f'stroke-linejoin="round" stroke-linecap="round"/>')
    out.append(f'<path class="{cls}" d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
               f'stroke-linejoin="round" stroke-linecap="round" marker-end="url(#head-{cls})"/>')
    return d


def dot(path_d, color, dur, begin, r=5):
    out.append(f'<circle r="{r}" fill="{color}" filter="url(#glow)" opacity="0">'
               f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path_d}"/>'
               f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.9;1" dur="{dur}s" '
               f'begin="{begin}s" repeatCount="indefinite"/></circle>')


def label(x, y, s, color, anchor="start"):
    text(x, y, s, 11, 600, color, anchor)


# ------------------------------------------------------------------ document head
out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'font-family="{FONT}">')
heads = "".join(
    f'<marker id="head-{k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" '
    f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker>'
    for k, c in (("req", REQ), ("scale", SCALE), ("metric", METRIC), ("store", STORE)))
out.append(f"""<defs>{heads}
<filter id="glow" x="-200%" y="-200%" width="500%" height="500%">
  <feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="invert"><feColorMatrix type="matrix" values="-1 0 0 0 1  0 -1 0 0 1  0 0 -1 0 1  0 0 0 1 0"/></filter>
<radialGradient id="bgglow" cx="60%" cy="35%" r="75%">
  <stop offset="0" stop-color="#13203A"/><stop offset="1" stop-color="{BG}"/>
</radialGradient>
</defs>
<style>
  .req    {{ stroke-dasharray: 10 8; animation: flow 0.9s linear infinite; }}
  .scale  {{ stroke-dasharray: 7 7;  animation: flow 1.2s linear infinite; }}
  .metric {{ stroke-dasharray: 2 7;  animation: flow 1.6s linear infinite; }}
  .store  {{ stroke-dasharray: 10 8; animation: flow 1.4s linear infinite; }}
  @keyframes flow {{ to {{ stroke-dashoffset: -36; }} }}
  /* KEDA scale-out adds pods 2,3,4 in order; scale-in removes them newest first */
  .pod2 {{ animation: pod2 8s ease-in-out infinite; }}
  .pod3 {{ animation: pod3 8s ease-in-out infinite; }}
  .pod4 {{ animation: pod4 8s ease-in-out infinite; }}
  @keyframes pod2 {{ 0%, 22% {{ opacity: .12; }} 27%, 82% {{ opacity: 1; }} 87%, 100% {{ opacity: .12; }} }}
  @keyframes pod3 {{ 0%, 28% {{ opacity: .12; }} 33%, 76% {{ opacity: 1; }} 81%, 100% {{ opacity: .12; }} }}
  @keyframes pod4 {{ 0%, 34% {{ opacity: .12; }} 39%, 70% {{ opacity: 1; }} 75%, 100% {{ opacity: .12; }} }}
  .pulse {{ animation: pulse 8s ease-in-out infinite; }}
  @keyframes pulse {{ 0%, 12%, 40%, 100% {{ stroke: {EDGE}; }} 20%, 30% {{ stroke: {SCALE}; }} }}
  .live {{ animation: blink 1.6s ease-in-out infinite; }}
  @keyframes blink {{ 50% {{ opacity: .35; }} }}
</style>""")
out.append(f'<rect width="{W}" height="{H}" fill="url(#bgglow)"/>')

# ------------------------------------------------------------------ header + legend
text(30, 46, "vLLM Inference Platform on Amazon EKS", 24, 800, "#F8FAFC")
text(30, 70, "How a request is served, and how the platform scales on demand", 13.5, 400, SUB)
lx = 900
for i, (c, cls, s) in enumerate([(REQ, "req", "Request"), (SCALE, "scale", "Autoscaling"),
                                 (METRIC, "metric", "Metrics"), (STORE, "store", "Model weights")]):
    x = lx + i * 120
    out.append(f'<path class="{cls}" d="M {x} 46 L {x + 26} 46" stroke="{c}" stroke-width="2.5" '
               f'stroke-linecap="round"/>')
    text(x + 34, 50, s, 12, 500, TXT)

# ------------------------------------------------------------------ frames
frame(190, 110, 1180, 620, "#64748B", "AWS", dash="6 6", opacity=0.6)
frame(340, 140, 1010, 570, EKS, "Amazon EKS", ic="eks", opacity=0.7)
frame(800, 165, 530, 355, GPU, "GPU nodes · g5 (A10G) / g6 (L4)", opacity=0.75)

# ------------------------------------------------------------------ flows (drawn first, cards sit on top)
p_cli = line([(160, 310), (213, 310)], REQ, "req")
line([(320, 310), (368, 310)], REQ, "req")
line([(500, 310), (548, 310)], REQ, "req")
line([(740, 310), (770, 310), (770, 275), (823, 275)], REQ, "req")
line([(770, 310), (770, 432), (823, 432)], REQ, "req")
line([(645, 375), (645, 428)], REQ, "req", width=2)
label(655, 408, "cache lookup", REQ)

route_llama = "M 95 310 L 770 310 L 770 275 L 1010 275"
route_mistral = "M 95 310 L 770 310 L 770 432 L 1010 432"
for b in (0, 1.4, 2.8):
    dot(route_llama, "#7DD3FC", 4.2, b)
for b in (0.7, 2.1, 3.5):
    dot(route_mistral, "#7DD3FC", 4.2, b)
dot("M 645 310 L 645 475 L 645 310", "#7DD3FC", 2.8, 0.3, r=4)

# metrics: GPU pods -> Prometheus -> KEDA
m1 = line([(840, 520), (840, 548), (465, 548), (465, 573)], METRIC, "metric", width=2)
label(560, 541, "scrape vLLM /metrics", SUB)
m2 = line([(540, 622), (808, 622)], METRIC, "metric", width=2)
label(674, 614, "queue depth · KV-cache %", SUB, "middle")
dot("M 840 520 L 840 548 L 465 548 L 465 573", "#CBD5E1", 3, 0, r=3.5)
dot("M 540 622 L 808 622", "#CBD5E1", 2, 0.5, r=3.5)

# scaling actions
line([(880, 573), (880, 522)], SCALE, "scale")
label(890, 553, "add / remove pods", SCALE)
line([(1080, 573), (1080, 522)], SCALE, "scale")
label(1090, 553, "add / remove nodes", SCALE)

# model weights
line([(1265, 573), (1265, 522)], STORE, "store")
label(1275, 553, "weights", STORE)

# ------------------------------------------------------------------ main row cards
card(30, 250, 130, 125, "users", "Clients", "OpenAI API", isize=36)
card(215, 250, 105, 125, "nlb", "NLB", "public entry", isize=36)
card(370, 250, 130, 125, "traefik", "Traefik", "ingress · TLS", isize=36)
card(550, 245, 190, 130, "litellm", "LiteLLM", "gateway · routing · fallback", isize=38)

# Redis (compact, horizontal)
out.append(f'<rect x="575" y="430" width="140" height="80" rx="14" fill="{CARD}" stroke="{EDGE}" stroke-width="1.2"/>')
out.append(f'<rect x="587" y="447" width="46" height="46" rx="11" fill="{TILE}"/>')
icon("redis", 594, 454, 32)
text(645, 466, "Redis", 14, 700, TXT)
text(645, 484, "cache", 11.5, 400, SUB)

# model cards
for y, title, sub in [(205, "Llama 3.1 8B", "vLLM · AWQ 4-bit"), (362, "Mistral 7B", "vLLM · FP8")]:
    out.append(f'<rect x="825" y="{y}" width="480" height="140" rx="14" fill="{CARD}" stroke="{EDGE}" '
               f'stroke-width="1.2"/>')
    out.append(f'<rect x="843" y="{y + 18}" width="58" height="58" rx="12" fill="{TILE}"/>')
    icon("vllm", 852, y + 27, 40)
    text(917, y + 42, title, 16, 700, TXT)
    text(917, y + 62, sub, 12, 400, SUB)
    out.append(f'<circle class="live" cx="1287" cy="{y + 22}" r="4.5" fill="{GPU}"/>')
    # replicas: first pod always on, 2-4 fade in/out as KEDA scales
    for i in range(4):
        cls = None if i == 0 else f"pod{i + 1}"
        icon("pod", 843 + i * 40, y + 92, 32, cls)
    text(1010, y + 106, "1 → 4 replicas", 13, 700, TXT)
    text(1010, y + 124, "1 GPU per pod", 11.5, 400, SUB)
    icon("nvidia", 1220, y + 100, 26)
    text(1252, y + 118, "24 GB", 11.5, 600, GPU)

# ------------------------------------------------------------------ control-plane row
card(390, 573, 150, 118, "prometheus", "Prometheus", "metrics", isize=34)
card(810, 573, 140, 118, "keda", "KEDA", "scales pods", isize=34, cls="pulse")
card(1010, 573, 140, 118, "karpenter", "Karpenter", "scales GPU nodes", isize=34, cls="pulse")
card(1195, 573, 140, 118, "efs", "Amazon EFS", "model cache", isize=34)

out.append("</svg>")

svg_path = HERE / "architecture.svg"
svg_path.write_text("\n".join(out))
print(f"wrote {svg_path} ({svg_path.stat().st_size // 1024} KiB)")

if "--png" in sys.argv:
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        sys.exit("no Chrome/Chromium found for PNG rendering")
    with tempfile.TemporaryDirectory() as tmp:
        html = pathlib.Path(tmp) / "page.html"
        html.write_text(f'<html><body style="margin:0;background:{BG}">{svg_path.read_text()}</body></html>')
        png_path = HERE / "architecture.png"
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={tmp}/profile", "--virtual-time-budget=2600",
                        f"--window-size={W},{H}", "--force-device-scale-factor=2",
                        f"--screenshot={png_path}", html.as_uri()],
                       check=True, capture_output=True)
        print(f"wrote {png_path} ({png_path.stat().st_size // 1024} KiB)")
