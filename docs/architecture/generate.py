#!/usr/bin/env python3
"""Generate docs/architecture/architecture.svg (and .png via headless Chrome).

Icons live in docs/architecture/icons/ and are embedded as data URIs so the SVG
is self-contained (GitHub does not load external images referenced by an SVG).

Usage:
    python3 docs/architecture/generate.py            # writes the SVG
    python3 docs/architecture/generate.py --png      # also renders the PNG (needs google-chrome)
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
W, H = 1680, 1390

FONT = "Inter, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
C = {
    "ink": "#0F172A", "muted": "#475569", "faint": "#94A3B8",
    "aws": "#232F3E", "vpc": "#8C4FFF", "public": "#7AA116", "eks": "#ED7100",
    "gpu": "#76B900", "ns": "#94A3B8",
    "req": "#2563EB", "scale": "#D97706", "metric": "#64748B", "store": "#059669",
}
SVG_TINT = {"nvidia": "#76B900", "huggingface": "#FF9D00"}

out = []


def uri(name):
    png = ICONS / f"{name}.png"
    if png.exists():
        return "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
    svg = (ICONS / f"{name}.svg").read_text()
    if name in SVG_TINT:  # simple-icons ship monochrome paths without a fill
        svg = svg.replace("<svg ", f'<svg fill="{SVG_TINT[name]}" ', 1)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def icon(name, x, y, s, opacity=1):
    op = f' opacity="{opacity}"' if opacity != 1 else ""
    out.append(f'<image href="{uri(name)}" x="{x}" y="{y}" width="{s}" height="{s}" '
               f'preserveAspectRatio="xMidYMid meet"{op}/>')


def text(x, y, s, size=11.5, weight=400, color=None, anchor="start", halo=False, rotate=None, italic=False):
    attrs = [f'x="{x}"', f'y="{y}"', f'font-size="{size}"', f'fill="{color or C["muted"]}"']
    if weight != 400:
        attrs.append(f'font-weight="{weight}"')
    if anchor != "start":
        attrs.append(f'text-anchor="{anchor}"')
    if italic:
        attrs.append('font-style="italic"')
    if halo:
        attrs.append('stroke="#FFFFFF" stroke-width="4" stroke-linejoin="round" paint-order="stroke"')
    if rotate is not None:
        attrs.append(f'transform="rotate({rotate} {x} {y})"')
    out.append(f'<text {" ".join(attrs)}>{escape(s)}</text>')


def rect(x, y, w, h, stroke, fill="none", dash=None, sw=1.5, r=10):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
               f'stroke="{stroke}" stroke-width="{sw}"{d}/>')


def group(x, y, w, h, label, stroke, fill="none", dash=None, sw=1.5, ic=None, color=None):
    rect(x, y, w, h, stroke, fill, dash, sw)
    tx = x + 14
    if ic:
        icon(ic, x + 10, y + 8, 22)
        tx = x + 40
    text(tx, y + 24, label, 13, 700, color or stroke)


def card(x, y, w, h, ic, title, lines, isize=44, vertical=False):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#FFFFFF" '
               f'stroke="#CBD5E1" stroke-width="1" filter="url(#shadow)"/>')
    if vertical:
        cx = x + w / 2
        icon(ic, cx - isize / 2, y + 10, isize)
        ty = y + isize + 30
        text(cx, ty, title, 13, 700, C["ink"], "middle")
        for i, line in enumerate(lines):
            text(cx, ty + 16 + i * 15, line, 11, anchor="middle")
    else:
        icon(ic, x + 12, y + (h - isize) / 2 if h < 120 else y + 16, isize)
        tx = x + isize + 24
        text(tx, y + 30, title, 13.5, 700, C["ink"])
        for i, line in enumerate(lines):
            text(tx, y + 49 + i * 16, line, 11)


def arrow(pts, color, dash=None, sw=2.2, head=True, start_head=False):
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    attrs = f'd="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"'
    if dash:
        attrs += f' stroke-dasharray="{dash}"'
    key = next(k for k, v in C.items() if v == color)
    if head:
        attrs += f' marker-end="url(#m-{key})"'
    if start_head:
        attrs += f' marker-start="url(#ms-{key})"'
    out.append(f"<path {attrs}/>")


def badge(x, y, label, color):
    out.append(f'<circle cx="{x}" cy="{y}" r="10.5" fill="{color}" stroke="#FFFFFF" stroke-width="2"/>')
    text(x, y + 4, label, 11.5, 700, "#FFFFFF", "middle")


def pill(x, y, label, color):
    w = 7 * len(label) + 16
    out.append(f'<rect x="{x - w}" y="{y}" width="{w}" height="20" rx="10" fill="{color}" fill-opacity="0.12" '
               f'stroke="{color}" stroke-width="1"/>')
    text(x - w / 2, y + 14, label, 11, 600, color, "middle")


# --------------------------------------------------------------------------- canvas
out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'font-family="{FONT}">')
markers = []
for key in ("req", "scale", "metric", "store"):
    col = C[key]
    markers.append(f'<marker id="m-{key}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" '
                   f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{col}"/></marker>')
    markers.append(f'<marker id="ms-{key}" viewBox="0 0 10 10" refX="1.5" refY="5" markerWidth="7" markerHeight="7" '
                   f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{col}"/></marker>')
out.append("<defs>" + "".join(markers) +
           '<filter id="shadow" x="-10%" y="-10%" width="120%" height="130%">'
           '<feDropShadow dx="0" dy="1" stdDeviation="1.5" flood-color="#0F172A" flood-opacity="0.10"/></filter></defs>')
out.append(f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')

# --------------------------------------------------------------------------- title
text(30, 50, "vLLM Inference Platform on Amazon EKS", 26, 800, C["ink"])
text(30, 76, "Request path, autoscaling loop and storage, as provisioned by infra-live/ (Terraform)", 14)
text(W - 30, 50, "EKS 1.35 · vLLM 0.6.3 · LiteLLM · KEDA 2.16 · Karpenter 1.6", 13, 600, C["muted"], "end")
text(W - 30, 70, "Llama 3.1 8B (AWQ) + Mistral 7B (FP8) on NVIDIA A10G / L4", 13, 400, C["muted"], "end")

# --------------------------------------------------------------------------- internet side
text(115, 380, "INTERNET", 11, 700, C["faint"], "middle")
card(25, 395, 180, 150, "users", "Clients", ["OpenAI SDK · curl", "browsers (chat UI)", "HTTPS :443"], vertical=True)
card(25, 950, 180, 120, "huggingface", "Hugging Face Hub", ["model weights (HF token)"], isize=40, vertical=True)

# --------------------------------------------------------------------------- AWS / VPC / subnets
group(225, 100, 1440, 1060, "AWS Cloud · us-east-1", C["aws"], sw=1.6)
icon("route53", 556, 112, 42)
text(608, 129, "Amazon Route 53", 13, 700, C["ink"])
text(608, 146, "vllm · chat · grafana.barilon.com → NLB", 11)

group(250, 190, 1400, 950, "VPC · 5 AZs (us-east-1a/b/c/d/f)", C["vpc"], sw=1.6)
group(270, 225, 190, 895, "Public subnets", C["public"], fill="#F6FAEE", dash="6 4")
icon("nlb", 337, 442, 56)
text(365, 520, "Network Load Balancer", 12, 700, C["ink"], "middle")
text(365, 536, "internet-facing · IP targets", 11, anchor="middle")
text(365, 551, "AWS Load Balancer Controller", 11, anchor="middle")
icon("nat", 339, 984, 52)
text(365, 1056, "NAT Gateway", 12, 700, C["ink"], "middle")
text(365, 1072, "single, shared by all AZs", 11, anchor="middle")

# --------------------------------------------------------------------------- EKS cluster
group(480, 225, 1150, 670, "Amazon EKS 1.35 · private subnets", C["eks"], fill="#FFFBF6", sw=2, ic="eks")

card(505, 400, 200, 140, "traefik", "Traefik", ["Ingress controller · ns traefik", "TLS termination",
                                                  "vllm · chat · grafana hosts"], vertical=True)
card(505, 580, 200, 115, "certmanager", "cert-manager", ["Let's Encrypt · DNS-01",
                                                          "Route 53 via Pod Identity"], isize=40, vertical=True)

group(765, 250, 290, 115, "ns: openwebui", C["ns"], dash="5 4", sw=1.2, color=C["muted"])
card(785, 277, 250, 78, "openwebui", "Open WebUI", ["chat.barilon.com · gp3 PVC"], isize=38)

group(765, 390, 290, 345, "ns: llm-gateway", C["ns"], dash="5 4", sw=1.2, color=C["muted"])
card(785, 420, 250, 104, "litellm", "LiteLLM Proxy", ["2 replicas · least-busy routing",
                                                       "fallback llama3 ↔ mistral-7b",
                                                       "API keys · budgets · /metrics"], isize=40)
card(785, 600, 118, 118, "redis", "Redis", ["response cache", "TTL 1 h"], isize=38, vertical=True)
card(917, 600, 118, 118, "postgres", "PostgreSQL", ["spend & keys", "daily pg_dump"], isize=38, vertical=True)

# GPU node pool
rect(1095, 240, 505, 490, C["gpu"], "#F7FBEF", sw=1.6)
icon("karpenter", 1108, 252, 24)
text(1140, 269, "Karpenter NodePool · gpu-inference (ns default)", 13, 700, C["ink"])
text(1110, 291, "g5 (A10G) / g6 (L4) · on-demand · taint nvidia.com/gpu · max 8 GPUs", 11)
icon("nvidia", 1560, 251, 26)

for (y, title, served, lines) in [
    (312, "vLLM · Llama 3.1 8B Instruct", "model: llama3",
     ["AWQ INT4 · 5.4 GB weights · max-model-len 8192",
      "prefix caching · gpu-memory-utilization 0.85",
      "Service vllm-llama3:80 → pod :8000"]),
    (522, "vLLM · Mistral 7B Instruct v0.3", "model: mistral-7b",
     ["FP8 weight-only (Marlin on A10G) · 7.0 GB weights",
      "prefix caching · max-model-len 8192",
      "Service mistral-7b:8000 → pod :8000"]),
]:
    out.append(f'<rect x="1115" y="{y}" width="465" height="190" rx="8" fill="#FFFFFF" stroke="#CBD5E1" '
               f'stroke-width="1" filter="url(#shadow)"/>')
    icon("vllm", 1130, y + 18, 46)
    text(1192, y + 32, title, 14, 700, C["ink"])
    pill(1568, y + 12, served, C["req"])
    for i, line in enumerate(lines):
        text(1192, y + 56 + i * 17, line, 11.5)
    for i in range(4):
        icon("pod", 1192 + i * 32, y + 120, 28, 1 if i == 0 else 0.3)
    text(1326, y + 133, "1–4 replicas (KEDA)", 12, 700, C["ink"])
    text(1326, y + 150, "1 GPU (24 GB) per pod · 1 pod per node", 11)
    icon("nvidia", 1192, y + 160, 18)
    text(1214, y + 174, "A10G / L4 · topology spread across nodes & AZs", 11)

# platform services
group(505, 750, 1095, 130, "Platform services · managed system node group", C["ns"], dash="5 4", sw=1.2,
      color=C["muted"])
for cx, ic, title, sub in [
    (640, "grafana", "Grafana", "grafana.barilon.com"),
    (900, "prometheus", "Prometheus", "kube-prometheus-stack · 15 d"),
    (1240, "keda", "KEDA", "ScaledObject per model"),
    (1470, "karpenter", "Karpenter", "provisions GPU EC2 nodes"),
]:
    icon(ic, cx - 22, 778, 44)
    text(cx, 842, title, 12.5, 700, C["ink"], "middle")
    text(cx, 858, sub, 11, anchor="middle")

# --------------------------------------------------------------------------- storage
group(480, 915, 1150, 205, "Storage · private subnets", C["ns"], dash="5 4", sw=1.2, color=C["muted"])
icon("ebs", 876, 958, 48)
text(900, 1026, "Amazon EBS gp3", 12.5, 700, C["ink"], "middle")
text(900, 1042, "PostgreSQL · Prometheus · Open WebUI PVCs", 11, anchor="middle")
icon("efs", 1466, 958, 48)
text(1490, 1026, "Amazon EFS (encrypted)", 12.5, 700, C["ink"], "middle")
text(1490, 1042, "shared model cache · ReadWriteMany", 11, anchor="middle")
text(1490, 1057, "one access point per model", 11, anchor="middle")

# --------------------------------------------------------------------------- flows
R, S, M, G = C["req"], C["scale"], C["metric"], C["store"]
# request path
arrow([(205, 470), (335, 470)], R)
arrow([(395, 470), (503, 470)], R)
arrow([(705, 470), (783, 470)], R)
arrow([(650, 400), (650, 316), (783, 316)], R)
arrow([(910, 355), (910, 418)], R)
text(918, 392, "OpenAI API", 10.5, 600, R, halo=True)
arrow([(1035, 455), (1075, 455), (1075, 404), (1113, 404)], R)
arrow([(1035, 495), (1075, 495), (1075, 612), (1113, 612)], R)
arrow([(845, 524), (845, 598)], R, sw=1.8)
arrow([(976, 524), (976, 598)], R, sw=1.8)
for (x, y, n) in [(300, 470, "1"), (448, 470, "2"), (744, 470, "3"), (845, 562, "4"), (1075, 560, "5"),
                  (976, 562, "6")]:
    badge(x, y, n, R)

# TLS / DNS-01
arrow([(605, 580), (605, 542)], M, dash="4 4", sw=1.6)
text(612, 565, "TLS cert", 10.5, 600, M, halo=True)
arrow([(505, 650), (493, 650), (493, 133), (552, 133)], M, dash="4 4", sw=1.6)
text(488, 320, "DNS-01 challenge", 10.5, 600, M, halo=True, rotate=-90, anchor="middle")

# metrics + scaling loop
arrow([(1160, 730), (1160, 768), (912, 768), (912, 776)], M, dash="2 4", sw=2)
text(1030, 762, "scrape /metrics (vLLM + DCGM)", 10.5, 600, M, halo=True, anchor="middle")
arrow([(924, 800), (1216, 800)], M, dash="2 4", sw=2)
text(1070, 794, "PromQL every 30 s", 10.5, 600, M, halo=True, anchor="middle")
text(1070, 816, "waiting > 5 · KV cache > 80 %", 10.5, 600, M, halo=True, anchor="middle")
arrow([(876, 800), (664, 800)], M, dash="2 4", sw=2)
text(770, 794, "dashboards", 10.5, 600, M, halo=True, anchor="middle")
arrow([(1240, 776), (1240, 733)], S, dash="6 4", sw=2.2)
text(1256, 758, "scale Deployment", 10.5, 600, S, halo=True)
arrow([(1470, 776), (1470, 733)], S, dash="6 4", sw=2.2)
text(1486, 758, "launch g5/g6 node", 10.5, 600, S, halo=True)
for (x, y, n) in [(1160, 748, "A"), (1150, 800, "B"), (1240, 745, "C"), (1470, 745, "D")]:
    badge(x, y, n, S)

# model weights: vLLM <-> EFS, first download via NAT
arrow([(1580, 404), (1615, 404), (1615, 982), (1516, 982)], G, sw=2.2, start_head=True)
arrow([(1580, 612), (1615, 612)], G, sw=2.2, head=False)
out.append(f'<circle cx="1615" cy="612" r="3.5" fill="{G}"/>')
text(1611, 690, "model weights", 10.5, 600, G, halo=True, rotate=90)
arrow([(1615, 982), (1615, 1100), (430, 1100), (430, 1010), (395, 1010)], M, dash="2 4", sw=1.8)
text(990, 1094, "first start only: weights pulled from Hugging Face through NAT, then served from EFS",
     10.5, 600, M, halo=True, anchor="middle")
arrow([(339, 1010), (207, 1010)], M, dash="2 4", sw=1.8)

# --------------------------------------------------------------------------- explanation panel
rect(25, 1180, 1640, 190, "#E2E8F0", "#F8FAFC", r=12)
text(45, 1210, "Request path", 14, 700, C["ink"])
steps = [
    "Client calls vllm.barilon.com (API) or chat.barilon.com (UI); Route 53 resolves to the NLB.",
    "NLB forwards to Traefik pods; Traefik terminates TLS with a cert-manager / Let's Encrypt cert.",
    "Traefik routes by host: vllm.* → LiteLLM; chat.* → Open WebUI, which calls LiteLLM internally.",
    "LiteLLM checks the API key and budget, then the Redis response cache (hit = no GPU work).",
    "On a miss it calls the model's vLLM Service; llama3 and mistral-7b fall back to each other.",
    "Token usage and spend are recorded in PostgreSQL.",
]
for i, s in enumerate(steps):
    badge(56, 1233 + i * 22, str(i + 1), R)
    text(74, 1237 + i * 22, s, 12, color=C["ink"])

text(700, 1210, "Autoscaling loop", 14, 700, C["ink"])
loop = [
    ("A", "Prometheus scrapes vLLM and DCGM GPU metrics every 30 s."),
    ("B", "KEDA queries Prometheus per model: requests waiting > 5 or KV cache > 80 %."),
    ("C", "KEDA scales that model's vLLM Deployment between 1 and 4 replicas."),
    ("D", "Pending GPU pods → Karpenter launches a g5/g6 node (~90 s);"),
    ("", "empty or underused GPU nodes are consolidated after 10 min."),
]
for i, (n, s) in enumerate(loop):
    if n:
        badge(711, 1233 + i * 22, n, S)
    text(729, 1237 + i * 22, s, 12, color=C["ink"])

text(1320, 1210, "Legend", 14, 700, C["ink"])
for i, (col, dash, label) in enumerate([
    (R, None, "Inference request"),
    (S, "6 4", "Scaling action"),
    (M, "2 4", "Metrics, DNS, TLS, egress"),
    (G, None, "Model weights (EFS)"),
]):
    y = 1233 + i * 24
    arrow([(1322, y), (1372, y)], col, dash=dash, sw=2.2)
    text(1384, y + 4, label, 12, color=C["ink"])
rect(1320, 1330, 18, 14, C["ns"], dash="4 3", sw=1.2, r=3)
text(1346, 1342, "Kubernetes namespace / node group", 12, color=C["ink"])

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
        html.write_text(f'<html><body style="margin:0">{svg_path.read_text()}</body></html>')
        png_path = HERE / "architecture.png"
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={tmp}/profile",
                        f"--window-size={W},{H}", "--force-device-scale-factor=2",
                        f"--screenshot={png_path}", html.as_uri()],
                       check=True, capture_output=True)
        print(f"wrote {png_path} ({png_path.stat().st_size // 1024} KiB)")
