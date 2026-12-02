#!/usr/bin/env python3
"""
Generates the SVG assets AND the README for the profile.

    pip install fonttools            (brotli is optional; used for smaller fonts if present)
    python3 tools/generate.py            -> ./assets/*-light.svg, *-dark.svg and ./README.md
    python3 tools/generate.py --static   -> ./assets_static (no animation, for layout previews)

Everything is transparent so it sits directly on GitHub's page. Each graphic is built twice
(light and dark); the README picks one with <picture>. Fonts are subset and embedded, so they
render without any network request.

Edit the CONTENT block (project URLs live there), re-run, commit.
"""
import base64
import io
import math
import os
import sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

try:
    import brotli  # noqa: F401
    FLAVOR = "woff2"
except ImportError:
    FLAVOR = "woff"

STATIC = "--static" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "assets_static" if STATIC else "assets")
FONT_DIR = os.path.join(HERE, "fonts")
os.makedirs(OUT, exist_ok=True)

# ───────────────────────────── CONTENT ─────────────────────────────
USER = "Sushant1-oops"
NAME = "Sushant Thakur"
GREETING = "hi, I'm"
TAGLINE = "AI engineer."
SUBLINE = "Building agentic AI systems and the backends behind them."
STATUS_NOW = "learn by building: new AI tech becomes a project"
STATUS_FOCUS = "currently exploring MCP and agent workflows"
PIPELINE = ["retrieve", "reason", "act", "evaluate"]
PIPELINE_NOTE = "the agent loop"

# !! Check the repo slug in each `repo=` value matches your real repo name on GitHub. !!
PROJECTS = [
    dict(
        key="agentic-rag", motif="agentic", status="agentic ai", live=False,
        title="Agentic RAG",
        tagline="Retrieval that decides for itself.",
        body="An agent routes each question, retrieves context, grades what came back, and "
             "rewrites the query when the evidence is not good enough, instead of answering "
             "from weak context.",
        repo="Agentic-RAG",
    ),
    dict(
        key="repo-rag", motif="repo", status="rag", live=False,
        title="Repo RAG",
        tagline="Ask questions about any codebase.",
        body="Source files are chunked, embedded and retrieved, so answers about a repository "
             "point back to the code they came from.",
        repo="Repo-RAG",
    ),
    dict(
        key="askdb", motif="askdb", status="text-to-sql", live=False,
        title="AskDB",
        tagline="Ask a database in plain English.",
        body="Natural-language questions become SQL, run against the connected database, and "
             "come back as readable results.",
        repo="AskDB",
    ),
    dict(
        key="pr-review", motif="pr", status="developer tooling", live=False,
        title="GitHub PR Review",
        tagline="A first reviewer for every pull request.",
        body="An AI agent reads the diff of a pull request and leaves review comments, so "
             "feedback arrives before a human reviewer has to open it.",
        repo="GitHub-PR-Review",
    ),
    dict(
        key="medtriage", motif="med", status="healthcare ai", live=False,
        title="MedTriage Agent",
        tagline="Symptoms in, urgency level out.",
        body="An agent gathers symptoms and sorts a case into a triage level. Built as decision "
             "support for the first look, never as a diagnosis.",
        repo="MedTriage-Agent",
    ),
]

STACK = [
    ("languages", ["Python", "JavaScript", "TypeScript", "Java"]),
    ("ai", ["LangGraph", "RAG", "MCP", "LLM evaluation"]),
    ("backend", ["FastAPI", "Node.js", "Express", "REST", "JWT"]),
    ("data", ["PostgreSQL", "MongoDB", "Redis", "MySQL"]),
    ("frontend", ["React", "Vite", "Tailwind"]),
    ("ship", ["Docker", "Kubernetes", "AWS", "Vercel"]),
]

CONTACT_HEADLINE = ["Building with agents?", "Let’s talk."]
EMAIL = "thakursushant792@gmail.com"
LINKEDIN = "https://linkedin.com/in/sushant-thakur-oop1"
CONTACT_NOTE = "python / fastapi / langgraph"
# ───────────────────────────────────────────────────────────────────

THEMES = {
    "light": dict(ink="#16181d", body="#3b414d", dim="#697080", rule="#d3d8df", faint="#b9c0cc", accent="#0b7a6b"),
    "dark": dict(ink="#eceef3", body="#c2c8d3", dim="#8b94a4", rule="#30363d", faint="#4b5363", accent="#5fd4bf"),
}

FACES = {
    "d800": ("bricolage-grotesque-latin-800-normal.woff", 800),
    "d700": ("bricolage-grotesque-latin-700-normal.woff", 700),
    "d500": ("bricolage-grotesque-latin-500-normal.woff", 500),
    "d400": ("bricolage-grotesque-latin-400-normal.woff", 400),
    "mono": ("jetbrains-mono-latin-400-normal.woff", 400),
    "hand": ("just-another-hand-latin-400-normal.woff", 400),
}
FALLBACK = {
    "d": "'Bricolage Grotesque',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif",
    "mono": "'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace",
    "hand": "'Just Another Hand','Segoe Print','Bradley Hand',cursive",
}

_measure_cache = {}


def _face(key):
    if key not in _measure_cache:
        f = TTFont(os.path.join(FONT_DIR, FACES[key][0]))
        _measure_cache[key] = (f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
    return _measure_cache[key]


def width(key, size, text):
    cmap, hmtx, upem = _face(key)
    total = 0
    for ch in text:
        g = cmap.get(ord(ch))
        total += hmtx[g][0] if g else upem * 0.5
    return total * size / upem


def wrap(key, size, text, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if width(key, size, trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def subset_b64(key, chars):
    font = TTFont(os.path.join(FONT_DIR, FACES[key][0]))
    opts = subset.Options()
    opts.flavor = FLAVOR
    opts.layout_features = ["kern"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(set(chars))) + " ")
    sub.subset(font)
    font.flavor = FLAVOR
    buf = io.BytesIO()
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def fnum(x, places=2):
    s = f"{x:.{places}f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def A(s):
    return "" if STATIC else s


def blink():
    return A('<animate attributeName="opacity" values="1;0" keyTimes="0;0.5" calcMode="discrete" dur="1.1s" repeatCount="indefinite"/>')


class Doc:
    def __init__(self, w, h, title, T):
        self.w, self.h, self.title, self.T = w, h, title, T
        self.used = {}

    def txt(self, face, size, x, y, s, fill, anchor="start", rot=None, extra=""):
        self.used.setdefault(face, set()).update(s)
        tr = f' transform="rotate({rot} {fnum(x)} {fnum(y)})"' if rot else ""
        an = f' text-anchor="{anchor}"' if anchor != "start" else ""
        return f'<text class="{face}" x="{fnum(x)}" y="{fnum(y)}" font-size="{size}" fill="{fill}"{an}{tr}{extra}>{escape(s)}</text>'

    def render(self, body):
        css = []
        for face, chars in self.used.items():
            wt = FACES[face][1]
            fb = FALLBACK["d" if face.startswith("d") else face]
            css.append(f"@font-face{{font-family:'f-{face}';src:url(data:font/{FLAVOR};base64,{subset_b64(face, chars)}) format('{FLAVOR}');font-weight:{wt};}}")
            css.append(f".{face}{{font-family:'f-{face}',{fb};font-weight:{wt};}}")
        label = escape(self.title, {'"': "&quot;"})
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{label}">\n'
            f"<title>{escape(self.title)}</title>\n<style>{''.join(css)}</style>\n{body}\n</svg>\n"
        )


def validate(name, s):
    root = ET.fromstring(s)
    for el in root.iter():
        if el.tag.split("}")[-1] in ("animate", "animateTransform"):
            v, k = el.get("values"), el.get("keyTimes")
            if v and k:
                vs, ks = v.split(";"), [float(x) for x in k.split(";")]
                assert len(vs) == len(ks), f"{name}: values/keyTimes mismatch"
                assert ks[0] == 0 and all(b > a for a, b in zip(ks, ks[1:])), f"{name}: bad keyTimes"
                if el.get("calcMode") != "discrete":
                    assert ks[-1] == 1, f"{name}: linear keyTimes must end at 1"


def write(name, s):
    validate(name, s)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(s)
    print(f"  {name:34s} {len(s) / 1024:5.1f} KB")


# ───────────────────────────── drawing helpers ─────────────────────
def line(x1, y1, x2, y2, col, w=1.3, dash=None, op=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' stroke-opacity="{op}"' if op else ""
    return f'<line x1="{fnum(x1)}" y1="{fnum(y1)}" x2="{fnum(x2)}" y2="{fnum(y2)}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"{d}{o}/>'


def circle(x, y, r, stroke=None, fill="none", w=1.4, dash=None):
    st = f' stroke="{stroke}" stroke-width="{w}"' if stroke else ""
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<circle cx="{fnum(x)}" cy="{fnum(y)}" r="{r}" fill="{fill}"{st}{d}/>'


def cross(x, y, s, col, w=1.6):
    return line(x - s, y - s, x + s, y + s, col, w) + line(x - s, y + s, x + s, y - s, col, w)


def harrow(T, p0, c1, c2, p1, head=7):
    ang = math.atan2(p1[1] - c2[1], p1[0] - c2[0])
    a1 = (p1[0] + head * math.cos(ang + math.radians(150)), p1[1] + head * math.sin(ang + math.radians(150)))
    a2 = (p1[0] + head * math.cos(ang - math.radians(150)), p1[1] + head * math.sin(ang - math.radians(150)))
    return (f'<path d="M{p0[0]} {p0[1]} C{c1[0]} {c1[1]} {c2[0]} {c2[1]} {p1[0]} {p1[1]} '
            f'M{a1[0]:.1f} {a1[1]:.1f} L{p1[0]} {p1[1]} L{a2[0]:.1f} {a2[1]:.1f}" fill="none" '
            f'stroke="{T["accent"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>')


def traveller(T, path, dur, static_pt, begin=0, r=3.5):
    col = T["accent"]
    if STATIC:
        return f'<circle cx="{static_pt[0]}" cy="{static_pt[1]}" r="{r}" fill="{col}"/>'
    return (f'<g opacity="0"><circle r="{r + 3.5}" fill="{col}" opacity=".18"/><circle r="{r}" fill="{col}"/>'
            f'<animateMotion path="{path}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.9;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></g>')


def pulse(T, x, y, r=3.5):
    col = T["accent"]
    ring = A(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{col}" stroke-width="1.2">'
             f'<animate attributeName="r" values="{r};{r * 3.2}" dur="2.4s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values=".7;0" dur="2.4s" repeatCount="indefinite"/></circle>')
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>{ring}'


# ───────────────────────────── header ──────────────────────────────
def header(T):
    W, H = 900, 404
    d = Doc(W, H, f"{NAME}. {TAGLINE} {SUBLINE} {STATUS_NOW}.", T)
    p = []
    p.append(d.txt("hand", 40, 2, 48, GREETING, T["accent"], rot=-4))
    p.append(d.txt("d800", 100, -3, 144, NAME, T["ink"]))
    p.append(d.txt("d500", 34, 0, 204, TAGLINE, T["ink"]))
    p.append(d.txt("d400", 20, 0, 240, SUBLINE, T["body"]))

    p.append(pulse(T, 5, 292, 3.5))
    p.append(d.txt("mono", 13, 18, 297, STATUS_NOW, T["dim"]))
    p.append(d.txt("mono", 13, 0, 321, ">", T["dim"]))
    p.append(d.txt("mono", 13, 18, 321, STATUS_FOCUS, T["dim"]))
    cx = 18 + width("mono", 13, STATUS_FOCUS) + 5
    p.append(f'<rect x="{fnum(cx)}" y="310" width="8" height="15" fill="{T["accent"]}">{blink()}</rect>')

    y = 362
    xs = [6 + i * (888 / (len(PIPELINE) - 1)) for i in range(len(PIPELINE))]
    for a, b in zip(xs, xs[1:]):
        p.append(line(a + 9, y, b - 9, y, T["dim"], 1.3, op=".55"))
    for i, (x, lab) in enumerate(zip(xs, PIPELINE)):
        last = i == len(xs) - 1
        p.append(circle(x, y, 5, stroke=T["accent"] if last else T["dim"], fill=T["accent"] if last else "none"))
        anchor = "start" if i == 0 else ("end" if last else "middle")
        lx = 0 if i == 0 else (900 if last else x)
        p.append(d.txt("mono", 12, lx, y + 27, lab, T["dim"], anchor=anchor))
    p.append(traveller(T, f"M{xs[0]} {y} L{xs[-1]} {y}", 9, (int(xs[1]), y)))
    p.append(d.txt("hand", 27, xs[1] + 60, y - 14, PIPELINE_NOTE, T["accent"], rot=-2))
    return d.render("\n".join(p))


def label(T, text):
    d = Doc(900, 34, text, T)
    return d.render(d.txt("mono", 12, 0, 22, text, T["dim"]))


# ───────────────────────────── diagrams (330 x ~150 canvas) ────────
def diag_agentic(d, T):
    ink, ac, y = T["dim"], T["accent"], 92
    nx = [14, 104, 194, 306]
    s = []
    s.append(circle(nx[0], y, 6, stroke=ink))
    s.append(circle(nx[1], y, 6, stroke=ink))
    s.append(circle(nx[2], y, 6, stroke=ink))
    s.append(circle(nx[3], y, 5, stroke=ac, fill=ac))
    for a, b in zip(nx, nx[1:]):
        s.append(line(a + 9, y, b - (9 if b != nx[3] else 8), y, ink, 1.3, op=".8"))
    for x, lab in zip(nx, ["ask", "retrieve", "grade", "answer"]):
        s.append(d.txt("mono", 11, x, y + 28, lab, ink, anchor="middle"))
    # retry loop: grade -> back to retrieve
    s.append(harrow(T, (198, y - 8), (200, y - 54), (108, y - 54), (105, y - 12)))
    s.append(d.txt("hand", 27, 70, 20, "weak context? rewrite, retry.", ac, rot=-1.5))
    s.append(traveller(T, f"M{nx[0]} {y} L{nx[3]} {y}", 4.6, (110, y), r=3))
    return "".join(s)


def diag_repo(d, T):
    ink, ac = T["dim"], T["accent"]
    rows = [(0, 96, False), (14, 128, False), (14, 108, True), (0, 84, False), (14, 118, True), (14, 92, False)]
    s = [d.txt("mono", 11, 0, 12, "repo", ink)]
    ys = []
    for i, (ind, w, hit) in enumerate(rows):
        y = 34 + i * 20
        ys.append(y)
        col = ac if hit else ink
        s.append(circle(ind + 4, y, 2.6, stroke=col, fill=col if hit else "none", w=1.3))
        s.append(line(ind + 14, y, ind + 14 + w, y, col, 1.6, op=None if hit else ".7"))
    # retrieved chunks flow to the answer
    ax = 250
    for i, (ind, w, hit) in enumerate(rows):
        if hit:
            y = ys[i]
            x0 = ind + 14 + w + 8
            s.append(f'<path d="M{x0} {y} C{x0 + 40} {y}, {ax - 40} 78, {ax - 8} 78" fill="none" stroke="{ac}" stroke-width="1.3" stroke-dasharray="2 5" stroke-linecap="round"/>')
    s.append(circle(ax, 78, 5, stroke=ac, fill=ac))
    s.append(line(ax + 12, 72, ax + 76, 72, ac, 1.6))
    s.append(line(ax + 12, 84, ax + 56, 84, ac, 1.6, op=".6"))
    s.append(d.txt("mono", 11, ax + 6, 106, "answer", ink))
    s.append(traveller(T, "M150 74 C200 74, 220 78, 242 78", 3.2, (200, 76), r=3))
    s.append(d.txt("hand", 27, 168, 150, "cites the file it read.", ac, rot=-1.5))
    return "".join(s)


def diag_askdb(d, T):
    ink, ac = T["dim"], T["accent"]
    s = [d.txt("mono", 11, 0, 16, "> top customers by revenue", ink)]
    s.append(line(8, 28, 8, 58, ac, 1.3, dash="2 5"))
    s.append(d.txt("mono", 11, 0, 76, "SELECT name, SUM(total)", ac))
    s.append(line(8, 86, 8, 100, ac, 1.3, dash="2 5"))
    # result table
    x0, y0, cw, rh = 0, 102, 62, 17
    for r in range(4):
        y = y0 + r * rh
        s.append(line(x0, y, x0 + cw * 3, y, ink if r in (0, 1) else T["rule"], 1.2 if r == 1 else 1))
        for c in range(3):
            w = (30, 44, 24)[c] if r else 26
            s.append(line(x0 + c * cw + 2, y + 9, x0 + c * cw + 2 + w * (0.55 if r == 0 else 1) , y + 9, ink if r else ac, 1.5, op=None if r == 0 else ".7"))
    s.append(traveller(T, "M8 24 L8 100", 3.6, (8, 62), r=3))
    s.append(d.txt("hand", 27, 214, 100, "plain english in,", ac, rot=-2))
    s.append(d.txt("hand", 27, 214, 124, "rows out.", ac, rot=-2))
    return "".join(s)


def diag_pr(d, T):
    ink, ac = T["dim"], T["accent"]
    rows = [(" ", 150), ("-", 120), ("+", 170), ("+", 96), (" ", 140)]
    s = [d.txt("mono", 11, 0, 12, "diff", ink)]
    for i, (sign, w) in enumerate(rows):
        y = 34 + i * 22
        hit = sign == "+"
        s.append(d.txt("mono", 12, 0, y + 4, sign if sign != " " else "", ac if hit else ink))
        s.append(line(18, y, 18 + w, y, ac if hit else ink, 1.6, op=None if hit else ".7"))
    # review marker + comment bubble
    s.append(circle(206, 78, 4.5, stroke=ac, fill=ac))
    s.append(line(212, 78, 236, 62, ac, 1.3, dash="2 4"))
    s.append(f'<rect x="238" y="38" width="92" height="46" rx="6" fill="none" stroke="{ac}" stroke-width="1.4"/>')
    s.append(line(248, 52, 318, 52, ac, 1.5))
    s.append(line(248, 66, 296, 66, ac, 1.5, op=".6"))
    s.append(traveller(T, "M18 78 L200 78", 3.4, (110, 78), r=3))
    s.append(d.txt("hand", 27, 110, 148, "comments land on the diff.", ac, rot=-1.5))
    return "".join(s)


def diag_med(d, T):
    ink, ac = T["dim"], T["accent"]
    s = [d.txt("mono", 11, 0, 12, "symptoms", ink)]
    ys = [40, 70, 100]
    node = (130, 70)
    for y in ys:
        s.append(circle(6, y, 3, stroke=ink, w=1.3))
        s.append(line(12, y, node[0] - 10, node[1] + (y - 70) * 0.25, ink, 1.2, op=".6"))
    s.append(circle(*node, 7, stroke=ink))
    levels = [(30, "self-care", False), (70, "see a doctor", True), (110, "emergency", False)]
    for y, lab, hit in levels:
        s.append(line(node[0] + 9, node[1] - (node[1] - y) * 0.15, 216, y, ac if hit else ink, 1.3, op=None if hit else ".5"))
        s.append(circle(224, y, 4.5, stroke=ac if hit else ink, fill=ac if hit else "none"))
        s.append(d.txt("mono", 11, 236, y + 4, lab, ac if hit else ink))
    s.append(traveller(T, "M12 70 L216 70", 3.8, (110, 70), r=3))
    s.append(d.txt("hand", 27, 70, 148, "support, not diagnosis.", ac, rot=-1.5))
    return "".join(s)


DIAGRAMS = dict(agentic=diag_agentic, repo=diag_repo, askdb=diag_askdb, pr=diag_pr, med=diag_med)


# ───────────────────────────── project rows ────────────────────────
def repo_url(P):
    return f"github.com/{USER}/{P['repo']}"


def project_row(P, T):
    W = 900
    body_lines = wrap("d400", 15.5, P["body"], 492)
    last_y = 140 + 24 * (len(body_lines) - 1)
    url_y = last_y + 40
    H = max(url_y + 30, 232)
    d = Doc(W, H, f"{P['title']}. {P['tagline']} {P['body']} {repo_url(P)}", T)
    s = [line(0, 0.5, W, 0.5, T["rule"], 1)]
    s.append(pulse(T, 5, 33, 3.5) if P["live"] else circle(5, 33, 3.5, fill=T["dim"]))
    s.append(d.txt("mono", 12, 18, 37, P["status"], T["dim"]))
    s.append(d.txt("d700", 36, -1, 82, P["title"], T["ink"]))
    s.append(d.txt("d500", 18, 0, 110, P["tagline"], T["ink"]))
    for i, ln in enumerate(body_lines):
        s.append(d.txt("d400", 15.5, 0, 140 + 24 * i, ln, T["body"]))
    s.append(d.txt("mono", 12, 0, url_y, repo_url(P), T["accent"]))
    oy = (H - 150) / 2 + 6
    s.append(f'<g transform="translate(560 {fnum(oy)})">{DIAGRAMS[P["motif"]](d, T)}</g>')
    return d.render("\n".join(s))


# ───────────────────────────── stack ───────────────────────────────
def stack(T):
    W, row_h, top = 900, 54, 44
    H = top + row_h * len(STACK) + 6
    d = Doc(W, H, "Stack: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in STACK), T)
    s = [d.txt("mono", 12, 0, 22, "stack", T["dim"])]
    for i, (lab, items) in enumerate(STACK):
        y0 = top + i * row_h
        s.append(line(0, y0 + 0.5, W, y0 + 0.5, T["rule"], 1))
        s.append(d.txt("mono", 12, 0, y0 + 33, lab, T["dim"]))
        x = 230
        for it in items:
            s.append(d.txt("d500", 22, x, y0 + 35, it, T["ink"]))
            x += width("d500", 22, it) + 34
        assert x - 34 <= W, f"stack row '{lab}' overflows ({x - 34:.0f}px)"
    return d.render("\n".join(s))


# ───────────────────────────── contact ─────────────────────────────
def contact(T):
    W, H = 900, 318
    d = Doc(W, H, f"{' '.join(CONTACT_HEADLINE)} {EMAIL}. {CONTACT_NOTE}.", T)
    s = [line(0, 0.5, W, 0.5, T["rule"], 1)]
    s.append(d.txt("d800", 60, -2, 104, CONTACT_HEADLINE[0], T["ink"]))
    s.append(d.txt("d800", 60, -2, 168, CONTACT_HEADLINE[1], T["ink"]))
    ew = width("d500", 30, EMAIL)
    s.append(d.txt("d500", 30, 0, 236, EMAIL, T["accent"]))
    s.append(line(0, 246, ew * 0.99, 246, T["accent"], 1.6))
    s.append(d.txt("mono", 12, 0, 284, CONTACT_NOTE, T["dim"]))
    return d.render("\n".join(s))


# ───────────────────────────── README ──────────────────────────────
def pic(name, alt, link=None):
    img = (f'<picture>\n    <source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">\n'
           f'    <img src="assets/{name}-light.svg" alt="{escape(alt, {chr(34): "&quot;"})}" width="100%">\n  </picture>')
    return img if not link else f'<a href="{link}">\n  {img}\n</a>'


def readme():
    snake = f"https://raw.githubusercontent.com/{USER}/{USER}/output"
    parts = [
        pic("header", f"{NAME}. {TAGLINE} {SUBLINE}"),
        f'<p>\n  <a href="https://linkedin.com/in/sushant-thakur-oop1">LinkedIn</a>&ensp;/&ensp;'
        f'<a href="mailto:{EMAIL}">Email</a>&ensp;/&ensp;<a href="https://github.com/{USER}?tab=repositories">All repositories</a>\n</p>',
        "<br>",
        pic("label-projects", "projects"),
    ]
    for P in PROJECTS:
        parts.append(pic(f"project-{P['key']}", f"{P['title']}. {P['tagline']} {P['body']}", f"https://{repo_url(P)}"))
    parts += [
        "<br>",
        pic("stack", "Stack: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in STACK)),
        "<br>",
        f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="{snake}/github-snake-dark.svg">\n'
        f'  <img alt="Contribution graph snake" src="{snake}/github-snake.svg" width="100%">\n</picture>',
        pic("contact", f"{' '.join(CONTACT_HEADLINE)} {EMAIL}.", f"mailto:{EMAIL}"),
    ]
    return "\n\n".join(parts) + "\n"


# ───────────────────────────── build ───────────────────────────────
if __name__ == "__main__":
    print((("Static previews" if STATIC else "Assets") + f" -> {os.path.relpath(OUT)}   (fonts: {FLAVOR})"))
    for theme, T in THEMES.items():
        write(f"header-{theme}.svg", header(T))
        write(f"label-projects-{theme}.svg", label(T, "projects"))
        for P in PROJECTS:
            write(f"project-{P['key']}-{theme}.svg", project_row(P, T))
        write(f"stack-{theme}.svg", stack(T))
        write(f"contact-{theme}.svg", contact(T))
    if not STATIC:
        with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as fh:
            fh.write(readme())
        print("  README.md written")
