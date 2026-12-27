#!/usr/bin/env python3
"""Build an animated dark GitHub profile from profile.json.

Usage: python3 build.py <profile.json> <output-folder>
Writes README.md, assets/, scripts/activity.py and .github/workflows/refresh-profile.yml.
Python 3.9+ standard library only.
"""
import html
import json
import math
import random
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLYPHS = json.loads((HERE / "data" / "glyphs.json").read_text(encoding="utf-8"))
ICONS = json.loads((HERE / "data" / "icons.json").read_text(encoding="utf-8"))

# theme: (accent 1, accent 2, background light, background mid, background dark)
THEMES = {
    "aurora": ("#9a86ff", "#5ad1f7", "#141838", "#0a0d21", "#060812"),
    "ember": ("#ff8f6b", "#ffc46b", "#2a1720", "#170d14", "#0b0609"),
    "forest": ("#5fd6a0", "#b4e06a", "#10291f", "#0a1813", "#050b09"),
    "rose": ("#ff7eb0", "#b48cff", "#2a1533", "#160b1d", "#09050d"),
    "steel": ("#8fa9c9", "#cfdcec", "#1a2230", "#0e131c", "#07090e"),
}
SOFT = "#aab2d0"
KEEP_DARK = {"nextjs", "javascript"}  # icons whose black is meant to stay black
ARTS = ("route", "bars", "tree", "clusters", "network", "wave", "code")


def esc(text):
    return html.escape(str(text), quote=True)


# ---------------------------------------------------------------- text
def text_width(text, size, font="body", track=0):
    glyphs = GLYPHS[font]
    return sum((glyphs[c][0] if c in glyphs else 600) * size / 1000 + track for c in text)


def text(x, y, size, value, font="body", fill="#fff", anchor="start", track=0):
    """Text as outlines, so it looks the same everywhere. Scripts without outlines use system fonts."""
    value = str(value)
    if any(c not in GLYPHS[font] for c in value):
        weight = 700 if font == "bold" else 500
        return (f'<text x="{x:.1f}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
                f'font-weight="{weight}" font-family="system-ui,Segoe UI,Noto Sans,sans-serif">{esc(value)}</text>')
    if anchor != "start":
        x -= text_width(value, size, font, track) * (1 if anchor == "end" else .5)
    scale, out = size / 1000, []
    for c in value:
        advance, path = GLYPHS[font][c]
        if path:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({scale:.4f})" d="{path}"/>')
        x += advance * scale + track
    return f'<g fill="{fill}">{"".join(out)}</g>'


def fit(value, size, room, font="body", track=0):
    return round(min(size, size * room / max(1, text_width(value, size, font, track))), 1)


def wrap(value, size, room, most):
    lines = [""]
    for word in value.split():
        trial = (lines[-1] + " " + word).strip()
        if lines[-1] and text_width(trial, size) > room:
            lines.append(word)
        else:
            lines[-1] = trial
    if len(lines) > most:
        print(f"  note: shortened to {most} lines: {value[:60]}...")
        lines = lines[:most]
        lines[-1] = lines[-1].rstrip(".,;") + "…"
    return lines


# ---------------------------------------------------------------- icons
def lighten(match):
    code = match[1]
    full = "".join(c * 2 for c in code) if len(code) == 3 else code
    r, g, b = (int(full[i:i + 2], 16) for i in (0, 2, 4))
    lum = .3 * r + .59 * g + .11 * b
    if lum < 36:
        return "#ffffff"
    if lum < 95:  # too dim on a dark tile: lift it, keep the hue
        k = 120 / lum
        return "#" + "".join(f"{min(255, round(v * k * .75 + 45)):02x}" for v in (r, g, b))
    return match[0]


COUNT = [0]


def icon(name, x, y, size, color="#fff"):
    if name not in ICONS:
        raise SystemExit(f"Unknown icon '{name}'. Available: {', '.join(sorted(ICONS))}")
    COUNT[0] += 1
    uid, (_, box, body) = f"i{COUNT[0]}", ICONS[name]
    for old in set(re.findall(r'\bid="([^"]+)"', body)):  # keep gradient ids apart between icons
        body = body.replace(f'id="{old}"', f'id="{uid}{old}"').replace(f"#{old})", f"#{uid}{old})").replace(f'"#{old}"', f'"#{uid}{old}"')
    if name in KEEP_DARK:
        color = "#000"
    else:
        body = re.sub(r"(?<!&)#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b(?![\w)-])", lighten, body)
    return (f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" viewBox="{box}" fill="{color}" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink">{body}</svg>')


# ---------------------------------------------------------------- panels
class Kit:
    def __init__(self, theme, out):
        self.a, self.b, self.bg1, self.bg2, self.bg3 = theme
        self.out = out

    def panel(self, w, h, body, label, glows=(), css="", r=18):
        defs = "".join(f'<radialGradient id="g{i}"><stop offset="0" stop-color="{c}" stop-opacity="{o}"/>'
                       f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, (_, _, _, c, o) in enumerate(glows))
        blobs = "".join(f'<circle class="gl" cx="{x}" cy="{y}" r="{rad}" fill="url(#g{i})" style="animation-delay:-{i * 4}s"/>'
                        for i, (x, y, rad, _, _) in enumerate(glows))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
                f'<style>.gl{{animation:gl 13s ease-in-out infinite}}@keyframes gl{{50%{{transform:translate(38px,22px)}}}}{css}'
                f'@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
                f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{self.bg1}"/><stop offset=".55" stop-color="{self.bg2}"/><stop offset="1" stop-color="{self.bg3}"/></linearGradient>{defs}'
                f'<pattern id="pd" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#fff" fill-opacity=".07"/></pattern>'
                f'<linearGradient id="ed" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{self.a}" stop-opacity=".7"/><stop offset=".5" stop-color="#fff" stop-opacity=".1"/><stop offset="1" stop-color="{self.b}" stop-opacity=".6"/></linearGradient>'
                f'<linearGradient id="ac" x1="0" x2="1"><stop offset="0" stop-color="{self.a}"/><stop offset="1" stop-color="{self.b}"/></linearGradient>'
                f'<clipPath id="pc"><rect width="{w}" height="{h}" rx="{r}"/></clipPath></defs>'
                f'<g clip-path="url(#pc)"><rect width="{w}" height="{h}" fill="url(#bg)"/>{blobs}<rect width="{w}" height="{h}" fill="url(#pd)"/>{body}</g>'
                f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="none" stroke="url(#ed)" stroke-width="1.5"/></svg>')

    def save(self, name, svg):
        (self.out / "assets" / f"{name}.svg").write_text(svg, encoding="utf-8")

    def star(self, x, y, r, delay):
        """A four-pointed star that twinkles."""
        q = r * .16
        d = f"M0 {-r}Q{q:.1f} {-q:.1f} {r} 0Q{q:.1f} {q:.1f} 0 {r}Q{-q:.1f} {q:.1f} {-r} 0Q{-q:.1f} {-q:.1f} 0 {-r}Z"
        return f'<path transform="translate({x:.0f} {y:.0f})" d="{d}" fill="#fff"><animate attributeName="opacity" values="1;.35;1" dur="5s" begin="{delay}s" repeatCount="indefinite"/></path>'

    # ------------------------------------------------------------ hero
    def hero(self, p):
        w, h, name = 1200, 430, p["name"]
        size = fit(name, 86, 660, "bold", -2)
        b = (f'<defs><linearGradient id="nm" gradientUnits="userSpaceOnUse" x1="0" x2="420" y1="0" y2="60"><stop offset="0" stop-color="#fff"/><stop offset=".5" stop-color="{self.b}"/><stop offset="1" stop-color="#fff"/></linearGradient>'
             f'<mask id="sw" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect y="0" width="260" height="{h}" fill="url(#sg)"><animate attributeName="x" values="-300;900;900" keyTimes="0;.55;1" dur="7s" repeatCount="indefinite"/></rect></mask>'
             f'<linearGradient id="sg"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>')
        rnd = random.Random(name)
        stars = [(66 + i * 58 + rnd.randint(-10, 10), rnd.randint(52, 104)) for i in range(8)]
        line = "M" + "L".join(f"{x} {y}" for x, y in stars)
        b += f'<path d="{line}" fill="none" stroke="url(#ac)" stroke-opacity=".55" stroke-width="1.6"/>'
        for i, (x, y) in enumerate(stars):
            b += self.star(x, y, rnd.choice((7, 9, 12)), f"-{i * .7:.1f}")
        b += text(58, 204, size, name, "bold", "#fff", track=-2) + f'<g mask="url(#sw)">{text(58, 204, size, name, "bold", self.b, track=-2)}</g>'
        roles = p["roles"]
        rs = fit("  /  ".join(roles), 30, 640, "medium")
        x = 62
        for i, role in enumerate(roles):
            if i:
                b += text(x, 262, rs, "/", "medium", self.a)
                x += text_width("/", rs, "medium") + 13
            b += text(x, 262, rs, role, "medium", "#dfe3f7")
            x += text_width(role, rs, "medium") + 13
        chips = p.get("chips", [])[:2]
        if chips:
            b += '<rect x="62" y="296" width="92" height="4" rx="2" fill="url(#ac)"/>'
            cs, x = fit("  *  ".join(chips), 22, 610), 62
            for i, chip in enumerate(chips):
                if i:
                    b += self.star(x + 10, 332, 8, "0")
                    x += 32
                b += text(x, 340, cs, chip, "body", SOFT)
                x += text_width(chip, cs) + 14
        orbit = p.get("orbit") or [i for g in p["skills"] for i in g["icons"]]
        orbit = orbit[:8]
        inner, outer = orbit[:3], orbit[3:]
        b += '<g transform="translate(960 215)">'
        for rad, dur, names, s, sweep in ((92, 26, inner, 34, 1), (163, 44, outer, 38, 0)):
            b += f'<circle r="{rad}" fill="none" stroke="#fff" stroke-opacity=".17" stroke-width="1.3" stroke-dasharray="3 8"/>'
            path = f"M{rad} 0A{rad} {rad} 0 1 {sweep} -{rad} 0A{rad} {rad} 0 1 {sweep} {rad} 0"
            for k, n in enumerate(names):
                b += (f'<g><circle r="{s * .82:.0f}" fill="{self.bg2}" stroke="#fff" stroke-opacity=".22"/>{icon(n, -s / 2, -s / 2, s)}'
                      f'<animateMotion path="{path}" dur="{dur}s" begin="-{dur * k / len(names):.1f}s" repeatCount="indefinite"/></g>')
        initials = p.get("initials") or "".join(part[0] for part in name.split()[:2]).upper()
        b += (f'<circle r="46" fill="url(#ac)" opacity=".25"><animate attributeName="r" values="42;54;42" dur="4s" repeatCount="indefinite"/></circle><circle r="37" fill="url(#ac)"/>'
              + text(0, 10, 28, initials, "bold", self.bg3, "middle") + "</g>")
        label = f"{name}. {', '.join(roles)}. {'. '.join(p.get('chips', []))}"
        self.save("hero", self.panel(w, h, b, label, [(170, 20, 330, self.a, .42), (1010, 400, 360, self.b, .3), (600, 470, 260, self.a, .22)], r=22))
        return label

    # ------------------------------------------------------------ skills
    def skills(self, groups):
        b, k = self.star(44, 40, 10, "0") + text(64, 47, 21, "Skills", "medium"), 0
        rows = math.ceil(len(groups) / 2)
        for q, group in enumerate(groups):
            alone = len(groups) % 2 and q == len(groups) - 1
            gx, gy, gw = 34 + (q % 2) * 576, 72 + (q // 2) * 194, 1132 if alone else 556
            most = 12 if alone else 6
            if len(group["icons"]) > most:
                raise SystemExit(f"'{group['title']}' has {len(group['icons'])} icons; {most} fit. Split it into two groups.")
            b += f'<rect x="{gx}" y="{gy}" width="{gw}" height="176" rx="16" fill="#fff" fill-opacity=".035" stroke="#fff" stroke-opacity=".1"/>' + text(gx + 22, gy + 34, 18, group["title"], "medium", "#dfe3f7")
            for i, n in enumerate(group["icons"]):
                x = gx + 20 + i * 87.5
                art = icon(n, x + 18, gy + 70, 42)
                label = ICONS[n][0]
                b += (f'<rect x="{x}" y="{gy + 52}" width="78" height="78" rx="17" fill="{self.bg1}" stroke="#fff" stroke-opacity=".13"/>'
                      f'<rect class="s" x="{x}" y="{gy + 52}" width="78" height="78" rx="17" fill="none" stroke="{self.b}" stroke-width="2" style="animation-delay:{k * .28:.2f}s"/>'
                      + art + text(x + 39, gy + 154, fit(label, 14.5, 84), label, "body", SOFT, "middle"))
                k += 1
        label = "Skills. " + " ".join(f"{g['title']}: {', '.join(ICONS[i][0] for i in g['icons'])}." for g in groups)
        h = 88 + rows * 194
        css = f".s{{opacity:0;animation:s {k * .28:.2f}s linear infinite}}@keyframes s{{0%{{opacity:0}}4%{{opacity:1}}16%,100%{{opacity:0}}}}"
        self.save("skills", self.panel(1200, h, b, label, [(80, h, 300, self.a, .25), (1120, 30, 300, self.b, .2)], css))
        return label

    def strip(self, name, title):
        """A section heading: the title between two lines of stars."""
        half = text_width(title, 24, "medium") / 2 + 34
        b = text(600, 40, 24, title, "medium", "#fff", "middle")
        for side in (-1, 1):
            b += f'<path d="M{600 + side * half:.0f} 32H{600 + side * 560}" stroke="{self.a if side < 0 else self.b}" stroke-opacity=".35" stroke-width="1.5"/>'
            b += "".join(self.star(600 + side * (half + f * (560 - half)), 32, r, f"-{f * 4:.1f}") for f, r in ((0, 9), (.36, 6), (.71, 8), (1, 5)))
        self.save(name, self.panel(1200, 64, b, title))

    # ------------------------------------------------------------ project art, 580 x 196
    def mix(self, t):
        a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (self.a, self.b))
        return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(a, b))

    def art(self, kind, seed):
        rnd = random.Random(seed)
        draw = ".{0}{{stroke-dasharray:{1};animation:{0} 9s ease-in-out infinite}}@keyframes {0}{{0%{{stroke-dashoffset:{1}}}45%,92%{{stroke-dashoffset:0;opacity:1}}100%{{stroke-dashoffset:0;opacity:0}}}}"
        if kind == "route":
            stops = [(52 + i * 79, rnd.randint(48, 148)) for i in range(7)]
            d = "M" + "L".join(f"{x} {y}" for x, y in stops)
            length = round(sum(math.dist(p, q) for p, q in zip(stops, stops[1:])))
            art = "".join(f'<circle cx="{rnd.randint(30, 550)}" cy="{rnd.randint(24, 172)}" r="3.5" fill="#fff" opacity=".2"/>' for _ in range(11))
            art += f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="2"/><path class="r" d="{d}" fill="none" stroke="url(#ac)" stroke-width="3.5" stroke-linejoin="round"/>'
            art += "".join(f'<circle cx="{x}" cy="{y}" r="7.5" fill="{self.bg2}" stroke="#fff" stroke-width="2.6"/>' for x, y in stops)
            return art, draw.format("r", length)
        if kind == "bars":  # a real bubble sort
            vals = rnd.sample(range(28, 142, 4), 12)
            n, order = len(vals), list(range(12))
            steps = [order[:]]
            for i in range(n):
                for j in range(n - 1 - i):
                    if vals[order[j]] > vals[order[j + 1]]:
                        order[j], order[j + 1] = order[j + 1], order[j]
                        steps.append([order.index(k) for k in range(n)])
            x = lambda slot: 38 + slot * 43
            times = ";".join([f"{t / max(1, len(steps) - 1) * .82:.4f}" for t in range(len(steps))] + ["0.96", "1"])
            art = ""
            for k in range(n):
                end = x(steps[-1][k])
                moves = [x(s[k]) - end for s in steps]
                moves += [moves[-1], moves[0]]
                art += (f'<rect x="{end}" y="{176 - vals[k]}" width="30" height="{vals[k]}" rx="4" fill="{self.mix((vals[k] - 28) / 112)}">'
                        f'<animateTransform attributeName="transform" type="translate" dur="18s" repeatCount="indefinite" keyTimes="{times}" values="{";".join(f"{m} 0" for m in moves)}"/></rect>')
            return art, ""
        if kind == "tree":
            top, mid, leaf = (290, 34), [(170, 92), (410, 92)], [(110, 152), (230, 152), (350, 152), (470, 152)]
            edges = [(top, mid[0]), (top, mid[1])] + [(mid[i // 2], leaf[i]) for i in range(4)]
            pick = rnd.randrange(4)
            hot = [(top, mid[pick // 2]), (mid[pick // 2], leaf[pick])]
            line = lambda p, q: f"M{p[0]} {p[1]}L{q[0]} {q[1]}"
            art = "".join(f'<path d="{line(*e)}" stroke="#fff" stroke-opacity=".18" stroke-width="2"/>' for e in edges)
            art += "".join(f'<path class="h" d="{line(*e)}" stroke="{self.b}" stroke-width="3.5" style="animation-delay:{i * .5}s"/>' for i, e in enumerate(hot))
            art += "".join(f'<circle cx="{x}" cy="{y}" r="13" fill="{self.bg2}" stroke="{self.b if (x, y) in hot[0] else self.a}" stroke-width="3"/>' for x, y in [top] + mid)
            art += "".join(f'<rect x="{x - 22}" y="140" width="44" height="26" rx="7" fill="{"url(#ac)" if i == pick else self.mix(.2)}" {"" if i == pick else "opacity=\'.22\'"}/>' for i, (x, _) in enumerate(leaf))
            return art, ".h{stroke-dasharray:140;animation:h 6s ease-in-out infinite both}@keyframes h{0%,10%{stroke-dashoffset:140}35%,90%{stroke-dashoffset:0}100%{stroke-dashoffset:0;opacity:0}}"
        if kind == "clusters":
            art = ""
            for (x, y), c in zip([(128, 106), (292, 86), (456, 112)], [self.a, self.b, self.mix(.5)]):
                art += f'<ellipse cx="{x}" cy="{y}" rx="84" ry="66" fill="{c}" fill-opacity=".1" stroke="{c}" stroke-opacity=".5" stroke-width="1.5" stroke-dasharray="4 6"/>'
                for _ in range(26):
                    ang, rad = rnd.random() * 6.28, rnd.random() ** .6
                    art += f'<circle class="c" cx="{x + 68 * rad * math.cos(ang):.0f}" cy="{y + 52 * rad * math.sin(ang):.0f}" r="4.2" fill="{c}" style="animation-delay:-{rnd.random() * 6:.1f}s"/>'
            return art, ".c{animation:c 6s ease-in-out infinite}@keyframes c{50%{opacity:.35}}"
        if kind == "network":  # layers of nodes with pulses running through
            layers = [[(90 + i * 133, 98 + (j - (n - 1) / 2) * 44) for j in range(n)] for i, n in enumerate((3, 4, 4, 2))]
            links = [(p, q) for l1, l2 in zip(layers, layers[1:]) for p in l1 for q in l2]
            art = "".join(f'<path d="M{p[0]} {p[1]}L{q[0]} {q[1]}" stroke="#fff" stroke-opacity=".1" stroke-width="1.5"/>' for p, q in links)
            for k in range(7):
                way = [rnd.choice(layer) for layer in layers]
                art += f'<circle r="4" fill="{self.b}"><animateMotion path="M{"L".join(f"{x} {y}" for x, y in way)}" dur="3.6s" begin="-{k * .52:.2f}s" repeatCount="indefinite"/></circle>'
            art += "".join(f'<circle cx="{x}" cy="{y}" r="11" fill="{self.bg2}" stroke="{self.mix(i / 3)}" stroke-width="3"/>' for i, layer in enumerate(layers) for x, y in layer)
            return art, ""
        if kind == "wave":
            art = ""
            for k in range(3):
                pts = " ".join(f"{x},{100 + (44 - k * 11) * math.sin(x / 290 * 2 * math.pi + k):.1f}" for x in range(-290, 591, 10))
                art += f'<polyline points="{pts}" fill="none" stroke="{self.mix(k / 2)}" stroke-width="3" opacity="{1 - k * .28:.2f}"><animateTransform attributeName="transform" type="translate" values="0 0;290 0" dur="{7 + k * 3}s" repeatCount="indefinite"/></polyline>'
            return art, ""
        if kind == "code":
            art, y = "", 34
            for i in range(6):
                x = 60 + rnd.choice((0, 34, 68))
                for _ in range(rnd.randint(2, 4)):
                    w = rnd.randint(36, 110)
                    if x + w > 530:
                        break
                    art += f'<rect class="k" x="{x}" y="{y}" width="{w}" height="12" rx="6" fill="{rnd.choice((self.a, self.b, "#ffffff"))}" style="animation-delay:{i * .35 + x / 900:.2f}s"/>'
                    x += w + 12
                y += 24
            return art, ".k{animation:k 8s ease-out infinite both}@keyframes k{0%{opacity:0;transform:translateX(-14px)}8%,90%{opacity:.75;transform:none}100%{opacity:0}}"
        raise SystemExit(f"Unknown art '{kind}'. Choose from: {', '.join(ARTS)}")

    def card(self, i, pr):
        art, css = self.art(pr.get("art") or ARTS[i % len(ARTS)], pr["name"])
        b = art + '<path d="M0 196H580" stroke="#fff" stroke-opacity=".08"/>' + text(30, 246, fit(pr["name"], 34, 520, "bold"), pr["name"], "bold", "#fff", track=-.5)
        for k, line in enumerate(wrap(pr["description"], 20.5, 524, 3)):
            b += text(30, 283 + k * 29, 20.5, line, "body", SOFT)
        for k, n in enumerate(pr.get("icons", [])[:6]):
            b += icon(n, 30 + k * 42, 372, 28)
        b += text(524, 394, 18, pr.get("button", "View code"), "medium", self.b, "end") + f'<path d="M533 388h15m-6-6l6 6-6 6" fill="none" stroke="{self.b}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        glow = [(500, 20, 230, self.b, .28)] if i % 2 == 0 else [(80, 20, 230, self.a, .32)]
        self.save(f"project-{i + 1}", self.panel(580, 420, b, f'{pr["name"]}: {pr["description"]}', glow, css))

    def link(self, i, ln):
        c = self.mix(i / 3 if i < 4 else .5)
        mark = icon(ln["icon"], 36, 31, 28, c) if ln.get("icon") else f'<path d="M43 36l-9 9 9 9M57 36l9 9-9 9" fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
        b = f'<rect x="22" y="17" width="56" height="56" rx="15" fill="{c}" fill-opacity=".14"/>' + mark
        b += text(92, 39, 15.5, ln["label"], "body", SOFT) + text(92, 65, fit(ln["handle"], 20, 180, "bold"), ln["handle"], "bold")
        self.save(f"link-{i + 1}", self.panel(290, 90, b, f'{ln["label"]}: {ln["handle"]}'))


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    p = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = Path(sys.argv[2]).resolve()
    for key in ("username", "name", "roles", "intro", "skills", "projects"):
        if not p.get(key):
            raise SystemExit(f"profile.json needs '{key}'")
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", p["username"]):
        raise SystemExit("username must be a GitHub username")
    urls = [pr["url"] for pr in p["projects"]] + [ln["url"] for ln in p.get("links", [])]
    for url in urls:
        if not re.match(r"https?://", url):
            raise SystemExit(f"Links must start with https://: {url}")
    name = p.get("theme", "aurora")
    if name not in THEMES:
        raise SystemExit(f"Unknown theme '{name}'. Choose from: {', '.join(THEMES)}")
    theme = THEMES[name]
    (out / "assets").mkdir(parents=True, exist_ok=True)
    for old in list((out / "assets").glob("project-*.svg")) + list((out / "assets").glob("link-*.svg")):
        old.unlink()

    kit = Kit(theme, out)
    hero, skills = kit.hero(p), kit.skills(p["skills"])
    kit.strip("projects", "Projects")
    cards, buttons = [], []
    for i, pr in enumerate(p["projects"][:6]):
        kit.card(i, pr)
        cards.append(f'<a href="{esc(pr["url"])}"><img src="assets/project-{i + 1}.svg" width="49%" alt="{esc(pr["name"])}: {esc(pr["description"])}"></a>')
    for i, ln in enumerate(p.get("links", [])[:4]):
        kit.link(i, ln)
        buttons.append(f'<a href="{esc(ln["url"])}"><img src="assets/link-{i + 1}.svg" width="24%" alt="{esc(ln["label"])}"></a>')

    alt = lambda s: s.replace("[", "(").replace("]", ")")
    md = [f"![{alt(hero)}](assets/hero.svg)", p["intro"], f"![{alt(skills)}](assets/skills.svg)", "![Projects](assets/projects.svg)",
          '<p align="center">\n' + "\n".join(cards) + "\n</p>"]
    if p.get("more"):
        md.append(p["more"])
    md += ["![My contributions over the last 12 months, drawn as a constellation](assets/activity.svg)",
           "**Recently pushed**", "<!-- recent:start -->\n<!-- recent:end -->"]
    if buttons:
        md.append('<p align="center">\n' + "\n".join(buttons) + "\n</p>")
    md.append('<sub>Built with <a href="https://github.com/siliconstardust/profile-stardust">profile-stardust</a></sub>' if p.get("credit", True) else "")
    readme = out / "README.md"
    if readme.exists() and "assets/hero.svg" not in readme.read_text(encoding="utf-8"):
        shutil.copy(readme, out / "README.old.md")
        print("  kept your previous README as README.old.md")
    readme.write_text("\n\n".join(x for x in md if x) + "\n", encoding="utf-8")

    (out / "scripts").mkdir(exist_ok=True)
    shutil.copy(HERE / "template" / "activity.py", out / "scripts" / "activity.py")
    (out / "scripts" / "activity.json").write_text(json.dumps({"username": p["username"], "colours": theme, "skip": p.get("skip", [])}, indent=2) + "\n", encoding="utf-8")
    flows = out / ".github" / "workflows"
    flows.mkdir(parents=True, exist_ok=True)
    shutil.copy(HERE / "template" / "refresh-profile.yml", flows / "refresh-profile.yml")
    shutil.copy(HERE / "data" / "LICENSE-devicon.txt", out / "assets" / "LICENSE-devicon.txt")
    print(f"Built {out}")


if __name__ == "__main__":
    main()
