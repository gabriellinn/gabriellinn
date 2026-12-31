"""Generates the README artwork in assets/.

The letters are outlines of Archivo (variable font, SIL Open Font License), so
the images need no installed font. To change the stack, edit STACK and run:

    npm pack @fontsource-variable/archivo && tar xf fontsource-variable-archivo-*.tgz
    pip install fonttools brotli
    python scripts/build_art.py package/files/archivo-latin-wdth-normal.woff2
"""
import math
import sys
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

FONT = TTFont(sys.argv[1])
CMAP = FONT.getBestCmap()
OUT = Path(__file__).resolve().parent.parent / "assets"

NAVY, BLUE, SKY, WHITE = "#0f172a", "#1d4ed8", "#3b82f6", "#f8fafc"
W = 1280

# One line per row. A leading "~" draws the word as an outline (still learning).
STACK = [
    ["JavaScript", "TypeScript"],
    ["OpenEdge ABL", "~Swift"],
    ["CodeIgniter", "React", "Node.js"],
    ["MySQL", "PostgreSQL"],
    ["Git", "n8n", "VS Code", "Penpot"],
]


class PathPen(BasePen):
    """Always writes the same commands, so two widths of a letter can be morphed."""

    def __init__(self, glyphs, x, y, scale):
        super().__init__(glyphs)
        self.x, self.y, self.s, self.out = x, y, scale, []

    def pt(self, p):
        return f"{self.x + p[0] * self.s:.1f} {self.y - p[1] * self.s:.1f}"

    def _moveTo(self, p): self.out.append("M" + self.pt(p))
    def _lineTo(self, p): self.out.append("L" + self.pt(p))
    def _qCurveToOne(self, a, b): self.out.append(f"Q{self.pt(a)} {self.pt(b)}")
    def _closePath(self): self.out.append("Z")


_sets = {}


def glyphs(wdth, wght):
    key = (round(wdth, 1), round(wght))
    if key not in _sets:
        _sets[key] = FONT.getGlyphSet(location={"wdth": key[0], "wght": key[1]})
    return _sets[key]


def advance(ch, wdth, wght):
    return glyphs(wdth, wght)[CMAP[ord(ch)]].width / 1000


def outline(ch, wdth, wght, x, y, size):
    gs = glyphs(wdth, wght)
    pen = PathPen(gs, x, y, size / 1000)
    gs[CMAP[ord(ch)]].draw(pen)
    return "".join(pen.out)


def solve(f, target, lo, hi):
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < target else (lo, mid)
    return lo


# ---------------------------------------------------------------- hero
H, GAP, PAD, SIZE, TRACK = 310, 16, 36, 280, -0.012
BASE = H / 2 + 0.686 * SIZE / 2 + 6


def layout(word, x0, inner, cursor, amp):
    """Widest and heaviest letters sit under the cursor; the word always fills `inner`."""
    n = len(word)
    near = [math.exp(-(((i + 0.5) / n - cursor) * n / 1.15) ** 2) for i in range(n)]
    wght = [800 + amp * (100 * g - 380 * (1 - g)) for g in near]

    def widths(base):
        return [min(125, max(62, base + amp * 70 * g)) for g in near]

    def total(base):
        return sum(advance(c, w, k) for c, w, k in zip(word, widths(base), wght)) * SIZE + TRACK * SIZE * (n - 1)

    ws = widths(solve(total, inner, 0, 125))
    x, res = x0, []
    for c, w, k in zip(word, ws, wght):
        res.append(outline(c, w, k, x, BASE, SIZE))
        x += (advance(c, w, k) + TRACK) * SIZE
    return res


def natural(word, wdth):
    return (sum(advance(c, wdth, 800) for c in word) + TRACK * (len(word) - 1)) * SIZE


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


T = 11.0
# (start, end, display, from, to): position is a fraction of the word's width.
MOVES = [
    (0.0, 0.7, 0, .10, .10), (0.7, 3.3, 0, .10, .80), (3.3, 4.0, 0, .80, .80),
    (4.0, 4.8, 1, .50, .50), (4.8, 5.8, 1, .50, .86), (5.8, 7.3, 1, .86, .14), (7.3, 7.9, 1, .14, .14),
    (7.9, 8.8, 0, .80, .80), (8.8, 11.0, 0, .80, .10),
]
JUMPS = [(4.0, 1, .50), (7.9, 0, .80)]


def at(t):
    for a, b, d, p, q in MOVES:
        if t < b or b == T:
            return d, p + (q - p) * ease((t - a) / (b - a))


def hero():
    words = ["Gabriel", "Linn"]
    free = W - GAP - 4 * PAD
    rest = solve(lambda w: sum(natural(s, w) for s in words), free, 62, 125)
    print("hero rest width", round(rest, 1))
    inner = [natural(s, rest) for s in words]
    inner[1] = free - inner[0]
    panels = [(0, inner[0] + 2 * PAD), (inner[0] + 2 * PAD + GAP, inner[1] + 2 * PAD)]

    step = 0.1
    times = [round(i * step, 3) for i in range(int(T / step) + 1)]

    def amp(d, t):
        """1 while the cursor is on display d, eased just after each jump."""
        k = ease((t - 4.0) / .4) - ease((t - 7.9) / .4)
        return k if d else 1 - k

    def focus(d, t):
        cur, p = at(t)
        if cur == d:
            return p
        return .80 if d == 0 else (.50 if t < 4 else .14)

    def anim(vals, attr, mode="linear"):
        keep = [i for i in range(len(vals)) if i in (0, len(vals) - 1) or not vals[i - 1] == vals[i] == vals[i + 1]]
        if all(vals[i] == vals[0] for i in keep):
            return ""
        kt = ";".join(f"{times[i] / T:.4f}".rstrip("0") for i in keep[:-1]) + ";1"
        return (f'<animate attributeName="{attr}" dur="{T:g}s" repeatCount="indefinite" '
                f'keyTimes="{kt}" values="{";".join(vals[i] for i in keep)}"/>')

    moving, still = [], []
    for d, word in enumerate(words):
        frames = [layout(word, panels[d][0] + PAD, inner[d], focus(d, t), amp(d, t)) for t in times]
        for i in range(len(word)):
            vals = [f[i] for f in frames]
            assert len({"".join(c for c in v if c.isalpha()) for v in vals}) == 1
            moving.append(f'<path d="{vals[0]}">{anim(vals, "d")}</path>')
        still += [f'<path d="{p}"/>' for p in layout(word, panels[d][0] + PAD, inner[d], .5, 0)]

    def xy(d, p):
        return panels[d][0] + PAD + inner[d] * p, H * .53 - 40 * math.sin(p * math.pi)

    # Cursor path. Duplicate key times at each jump make it instant.
    keys = []
    for t in times:
        for jt, _, _ in JUMPS:
            if abs(t - jt) < 1e-6:
                keys.append((t, xy(*at(t - 1e-4))))
        keys.append((t, xy(*at(t))))
    kt = ";".join(f"{t / T:.4f}" for t, _ in keys)
    vals = ";".join(f"{x:.1f} {y:.1f}" for _, (x, y) in keys)
    cur = (f'<g transform="translate({keys[0][1][0]:.1f} {keys[0][1][1]:.1f})">'
           f'<animateTransform attributeName="transform" type="translate" dur="{T:g}s" repeatCount="indefinite" '
           f'keyTimes="{kt}" values="{vals}"/>'
           '<path d="M0 0V68L16 53L27 79L39 74L28 48.500H50Z" fill="#000" stroke="#fff" stroke-width="5" '
           'stroke-linejoin="round" paint-order="stroke"/></g>')
    rings = ""
    for jt, d, p in JUMPS:
        x, y = xy(d, p)
        a, b = jt / T, (jt + .75) / T
        k = f'dur="{T:g}s" repeatCount="indefinite" keyTimes="0;{a:.4f};{a + .0005:.4f};{b:.4f};1"'
        rings += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="0" fill="none" stroke="{SKY if d == 0 else NAVY}" stroke-width="12" opacity="0">'
                  f'<animate attributeName="r" {k} values="18;18;18;130;130"/>'
                  f'<animate attributeName="opacity" {k} values="0;0;1;0;0"/></circle>')
    boxes = "".join(f'<rect x="{x:.1f}" width="{w:.1f}" height="{H}" rx="28" fill="{c}"/>'
                    for (x, w), c in zip(panels, (NAVY, BLUE)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Gabriel Linn">'
            "<style>.still{display:none}@media (prefers-reduced-motion:reduce){.still{display:inline}.moving{display:none}}</style>"
            f'{boxes}<g class="still" fill="{WHITE}">{"".join(still)}</g>'
            f'<g class="moving"><g fill="{WHITE}">{"".join(moving)}</g>{rings}{cur}</g></svg>')


# ---------------------------------------------------------------- stack
def stack(ink):
    size, gap, track, wght = 150, .36, -.02, 760
    y, body = 0, []
    for row in STACK:
        words = [w.lstrip("~") for w in row]

        def total(wdth):
            return sum(sum(advance(c, wdth, wght) + track for c in w) - track for w in words) + gap * (len(words) - 1)

        # Fill the row by changing letter width first, and size only past the font's limits.
        wdth = solve(total, W / size, 62, 125)
        s = W / total(wdth)
        y += .74 * s
        x = 0
        for raw, w in zip(row, words):
            d = ""
            for c in w:
                d += outline(c, wdth, wght, x, y, s)
                x += (advance(c, wdth, wght) + track) * s
            x += (gap - track) * s
            style = f'fill="none" stroke="{SKY}" stroke-width="3.5"' if raw[0] == "~" else f'fill="{ink}"'
            body.append(f'<path d="{d}" {style}/>')
        print(words, "width", round(wdth), "size", round(s))
        y += .27 * s
    label = ", ".join(w.lstrip("~") for r in STACK for w in r)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 0 {W + 8} {y:.0f}" role="img" aria-label="{label}">'
            f'{"".join(body)}</svg>')


OUT.mkdir(exist_ok=True)
for name, svg in {"hero.svg": hero(), "stack-light.svg": stack(NAVY), "stack-dark.svg": stack(WHITE)}.items():
    (OUT / name).write_text(svg)
    print(name, len(svg) // 1024, "KB")
