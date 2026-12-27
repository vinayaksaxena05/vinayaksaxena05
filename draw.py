"""Draws the Pac-Man themed SVG images. No network access here: build.py passes the numbers in."""
import base64
import math
from collections.abc import Sequence
from datetime import date
from itertools import groupby
from pathlib import Path
from xml.sax.saxutils import escape

ASSETS = Path(__file__).parent / "assets"
WIDE, HALF = 824, 410
# Colour names used by the shapes; each theme below gives them a value.
# Yellow text must be dark to be readable on white, so Pac-Man's own yellow, his dots and the name are separate colours.
PAC, PAC_TINT, PELLET, NAME = "var(--pac)", "var(--pac-tint)", "var(--pellet)", "var(--name)"
TEXT, MUTED, YELLOW, BLUE, RED, PINK, CYAN, ORANGE = (
    f"var(--{name})" for name in ("text", "muted", "yellow", "blue", "red", "pink", "cyan", "orange"))
THEMES = {
    "dark": "--text:#e6e9f5;--muted:#8d95b8;--yellow:#ffd95a;--blue:#8291ff;--red:#ff8585;--pink:#f3aee8;--cyan:#6fe0d2;"
            "--orange:#ffba78;--glass-a:rgba(255,255,255,.085);--glass-b:rgba(255,255,255,.025);--bone:rgba(255,255,255,.1);"
            "--sheen:rgba(255,255,255,.22);--shine:rgba(255,255,255,.2);--pac:#ffd95a;--pac-tint:rgba(255,217,90,.16);--pellet:#ffd95a;--name:#ffd95a",
    "light": "--text:#262a45;--muted:#646b8c;--yellow:#8a6100;--blue:#4453d6;--red:#c23a3a;--pink:#a5358f;--cyan:#00766a;"
             "--orange:#a85100;--glass-a:rgba(70,84,160,.10);--glass-b:rgba(70,84,160,.03);--bone:rgba(38,42,69,.1);"
             "--sheen:rgba(255,255,255,.8);--shine:rgba(90,108,214,.24);--pac:#f7b900;--pac-tint:rgba(255,203,46,.85);--pellet:#b87a00;--name:#262a45",
}
LAP = 12  # seconds Pac-Man takes to cross the header

# README images cannot load web fonts, so every SVG carries its own copy.
_FONT = base64.b64encode((ASSETS / "font" / "arcade.woff2").read_bytes()).decode()
# Without motion the finished card shows at once: the loader and the running light exist only inside the media query.
_STYLE = (
    f"@font-face{{font-family:Arcade;src:url(data:font/woff2;base64,{_FONT})}}"
    "text{font-family:Arcade,monospace}.shut,.load,.light{opacity:0}.run{transform:translateX(330px)}"
    "@media (prefers-reduced-motion:no-preference){"
    ".open{animation:chomp .4s steps(1) infinite}.shut{animation:chomp .4s steps(1) -.2s infinite}"
    f".run{{animation:run {LAP}s linear infinite}}.eaten{{animation:eaten {LAP}s linear infinite}}"
    ".march{animation:march 1.8s linear infinite}.light{opacity:1;animation:light 8s linear infinite}"
    ".load{animation:load 1.5s ease-in}.sheen{animation:sheen .75s linear 2}.card{animation:card .5s ease-out 1.2s backwards}}"
    # Portrait: rows fill in one after another, then a ripple spreads from the middle. "build" stays first in both lists,
    # so pointing at the picture restarts the ripple but not the build-up.
    "@media (prefers-reduced-motion:no-preference){.face rect{transform-box:fill-box;transform-origin:center;"
    "animation:build .3s ease-out calc(1.3s + var(--y)*70ms + var(--x)*2.5ms) backwards,"
    "ripple 6s ease-in-out calc(4s + var(--r)*70ms) infinite}"
    ".face:hover rect{animation:build .3s ease-out calc(1.3s + var(--y)*70ms + var(--x)*2.5ms) backwards,"
    "wave 1.4s ease-in-out calc(var(--r)*50ms) infinite}}"
    # A reflection crosses the card, then the card lights up. GitHub shows README images without passing the pointer on,
    # so this also plays by itself; --wait staggers the cards. Where the pointer does arrive, the highlight stays on.
    ".shine,.glow{opacity:0;pointer-events:none}.tile:hover .glow{opacity:1}"
    "@media (prefers-reduced-motion:no-preference){"
    ".shine{animation:shine 12s ease-in-out var(--wait) infinite}.glow{animation:glow 12s ease-in-out var(--wait) infinite}"
    ".tile:hover .shine{animation:reflect .8s ease-in-out}.tile:hover .glow{animation:highlight .4s ease-out .7s backwards}}"
    "@keyframes shine{0%{opacity:1;transform:translateX(-60%)}9%{opacity:1;transform:translateX(110%)}9.1%,to{opacity:0}}"
    "@keyframes glow{0%,8%{opacity:0}11%,14%{opacity:1}22%,to{opacity:0}}"
    "@keyframes reflect{from{opacity:1;transform:translateX(-60%)}to{opacity:1;transform:translateX(110%)}}"
    "@keyframes highlight{from{opacity:0}}"
    "@keyframes build{from{opacity:0;transform:scale(0)}}"
    "@keyframes ripple{0%,14%,to{transform:none}7%{transform:scale(.45)}}"
    "@keyframes wave{0%,50%,to{transform:none}25%{transform:scale(.4)}}"
    "@keyframes chomp{0%{opacity:1}50%{opacity:0}}"
    "@keyframes run{from{transform:translateX(-30px)}to{transform:translateX(1010px)}}"
    "@keyframes eaten{0%,45%{opacity:0}60%,to{opacity:1}}"
    "@keyframes march{to{stroke-dashoffset:-16}}@keyframes light{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
    "@keyframes load{0%,80%{opacity:1}to{opacity:0}}@keyframes card{from{opacity:0}}"
    "@keyframes sheen{from{transform:translateX(-45%)}to{transform:translateX(100%)}}"
)


def loader(width: int, height: int) -> str:
    """Grey placeholder shapes with a light sweeping over them, shown until the card fades in."""
    if height < 80:
        bones = f'<rect x="{width * .25:g}" y="{height / 2 - 7:g}" width="{width * .5:g}" height="14" rx="7"/>'
    else:
        bones = f'<circle cx="46" cy="46" r="16"/><rect x="78" y="39" width="{width * .4:g}" height="14" rx="7"/>'
        bones += "".join(f'<rect x="30" y="{y}" width="{(width - 60) * share:g}" height="11" rx="5.5"/>'
                         for y, share in zip(range(84, height - 28, 26), (.92, .78, .86, .6, .8, .7)))
    return (f'<g class="load"><clipPath id="bones">{bones}</clipPath><g fill="var(--bone)">{bones}</g>'
            f'<g clip-path="url(#bones)"><rect class="sheen" width="{width}" height="{height}" fill="url(#sheen)"/></g></g>')


def svg(width: int, height: int, body: str, border: str = BLUE) -> str:
    """A frosted card. The page shows through; themed() fills in the colours."""
    edge = f'x="3" y="3" width="{width - 6}" height="{height - 6}" rx="18" fill="none" stroke="{border}" stroke-linecap="round"'
    # The 8 clear pixels below the card are the gap between rows: a README cannot set margins.
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height + 8}" width="{width}" height="{height + 8}">'
        f"<style>:root{{%THEME%}}{_STYLE}</style><defs>"
        '<linearGradient id="glass" x2=".6" y2="1"><stop stop-color="var(--glass-a)"/><stop offset="1" stop-color="var(--glass-b)"/>'
        '</linearGradient><linearGradient id="sheen"><stop stop-color="var(--sheen)" stop-opacity="0"/>'
        '<stop offset=".2" stop-color="var(--sheen)"/><stop offset=".4" stop-color="var(--sheen)" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="shine"><stop stop-color="var(--shine)" stop-opacity="0"/><stop offset=".25" stop-color="var(--shine)"/>'
        '<stop offset=".5" stop-color="var(--shine)" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="pane"><rect x="3" y="3" width="{width - 6}" height="{height - 6}" rx="18"/></clipPath>'
        f'</defs><g class="tile"><rect x="3" y="3" width="{width - 6}" height="{height - 6}" rx="18" fill="url(#glass)"/>'
        f'<rect class="march" {edge} stroke-width="1.25" stroke-dasharray="8 8" stroke-opacity=".5"/>'
        f'<rect class="light" {edge} stroke-width="1.75" pathLength="100" stroke-dasharray="6 94"/>'
        f'<rect class="glow" {edge.replace('fill="none"', f'fill="{border}" fill-opacity=".1"')} stroke-width="1.75"/>'
        f'{loader(width, height)}<g class="card">{body}</g><g clip-path="url(#pane)"><g transform="skewX(-20)">'
        f'<rect class="shine" width="{width + height}" height="{height}" fill="url(#shine)"/></g></g></g></svg>\n'
    )


def themed(image: str, theme: str, wait: float = 3) -> str:
    """Fill in the colours, and the seconds before the first reflection."""
    return image.replace("%THEME%", f"{THEMES[theme]};--wait:{wait:g}s", 1)


def text(x: float, y: float, value: object, size: float, fill: str = TEXT, anchor: str = "start") -> str:
    return f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{fill}" text-anchor="{anchor}">{escape(str(value))}</text>'


def wedge(cx: float, cy: float, r: float, start: float, end: float, paint: str) -> str:
    """Pie slice from start to end, in degrees clockwise from the right."""
    x1, y1, x2, y2 = (cx + r * math.cos(math.radians(start)), cy + r * math.sin(math.radians(start)),
                      cx + r * math.cos(math.radians(end)), cy + r * math.sin(math.radians(end)))
    return (f'<path d="M{cx:g} {cy:g}L{x1:.1f} {y1:.1f}A{r:g} {r:g} 0 {int(end - start > 180)} 1 {x2:.1f} {y2:.1f}Z" {paint}/>')


def glass(colour: str, line: float = 1.5, tint: float = .16) -> str:
    """Paint for a see-through shape with a fine outline."""
    return f'fill="{colour}" fill-opacity="{tint:g}" stroke="{colour}" stroke-width="{line:g}" stroke-linejoin="round"'


def pacman(cx: float, cy: float, r: float, colour: str = YELLOW) -> str:
    paint = f'fill="{PAC_TINT}" stroke="{YELLOW}" stroke-width="1.5" stroke-linejoin="round"' if colour == YELLOW else glass(colour)
    return wedge(cx, cy, r, 36, 324, paint)


def ghost(cx: float, cy: float, r: float, colour: str) -> str:
    step = r / 3
    feet = f"l{-step:.2f} {-step:.2f}l{-step:.2f} {step:.2f}" * 3
    eyes = "".join(dot(cx + side * r * .36, cy - r * .05, r * .13, colour) for side in (-1, 1))
    return (f'<path d="M{cx - r:g} {cy + r:g}V{cy:g}A{r:g} {r:g} 0 0 1 {cx + r:g} {cy:g}V{cy + r:g}{feet}Z" '
            f'{glass(colour)}/>{eyes}')


def dot(cx: float, cy: float, r: float, fill: str = MUTED, extra: str = "") -> str:
    return f'<circle cx="{cx:.4g}" cy="{cy:.4g}" r="{r:.3g}" fill="{fill}"{extra}/>'


def chase(y: float, r: float) -> str:
    """Pac-Man eats a row of dots with four ghosts behind him. Each dot vanishes as he reaches it and grows back later."""
    dots = "".join(
        dot(x, y, 4 if i % 9 == 4 else 1.8,
            extra=f' class="eaten" style="animation-delay:{(x + 30) / 1040 * LAP - LAP:.2f}s"')
        for i, x in enumerate(range(40, WIDE - 30, 23)))
    ghosts = "".join(ghost(-(i + 1) * r * 2.8 - 8, y, r * .85, c) for i, c in enumerate((RED, PINK, CYAN, ORANGE)))
    mouth = (wedge(0, y, r, 36, 324, f'fill="{PAC}" class="open"') + wedge(0, y, r, 5, 355, f'fill="{PAC}" class="shut"'))
    return (f'<clipPath id="lane"><rect x="20" y="{y - r - 3:g}" width="{WIDE - 40}" height="{2 * r + 6:g}"/></clipPath>'
            f'<g clip-path="url(#lane)">{dots}<g class="run">{ghosts}{mouth}</g></g>')


def portrait(cx: float, cy: float, size: float, pixels: Sequence[Sequence[str]]) -> str:
    """A round picture made of square pixels, in a ring of dots. Each pixel knows its row, column and distance from the middle."""
    count = len(pixels)
    cell, middle = size / count, (count - 1) / 2
    body = ""
    for y, row in enumerate(pixels):
        body += f'<g style="--y:{y}">'
        for x, colour in enumerate(row):
            ring = math.hypot(x - middle, y - middle)
            if ring <= count / 2:
                body += (f'<rect x="{cx - size / 2 + x * cell:.4g}" y="{cy - size / 2 + y * cell:.4g}" width="{cell * .92:.3g}" '
                         f'height="{cell * .92:.3g}" rx="1" fill="{colour}" style="--x:{x};--r:{ring:.0f}"/>')
        body += "</g>"
    # The clear circle lets the pointer rest between pixels without leaving the picture.
    return (f'<circle cx="{cx:g}" cy="{cy:g}" r="{size / 2 + 11:g}" fill="none" stroke="{PELLET}" stroke-width="3" '
            f'stroke-linecap="round" stroke-dasharray="0 12.2"/><g class="face"><circle cx="{cx:g}" cy="{cy:g}" '
            f'r="{size / 2:g}" fill="transparent"/>{body}</g>')


def header(name: str, quote: Sequence[str], aside: str, pixels: Sequence[Sequence[str]]) -> str:
    """The portrait, and beside it the name in arcade letters (each A an outlined Pac-Man looking down) and a quote."""
    size, left = 40, 236
    if left + max(len(name) * size, *(len(line) * 19 for line in quote), len(aside) * 13) > WIDE - 20:
        raise ValueError("Header text does not fit beside the portrait")
    body = "".join(
        wedge(left + i * size + size * .43, 74, size * .4, 90 + 27, 90 + 333,
              f'fill="{PAC_TINT}" stroke="{NAME}" stroke-width="4" stroke-linejoin="round"') if ch == "A"
        else text(left + i * size, 92, ch, size, NAME)
        for i, ch in enumerate(name) if ch != " ")
    middle = left + len(name) * size / 2
    lines = "".join(text(middle, 134 + i * 28, line, 19, anchor="middle") for i, line in enumerate(quote))
    body += f'<g font-style="italic">{lines}{text(middle, 196, aside, 13, MUTED, "middle")}</g>'
    return svg(WIDE, 290, portrait(124, 124, 168, pixels) + body + chase(256, 12))


def button(label: str, colour: str, width: int) -> str:
    left = (width - len(label) * 13 - 28) / 2
    return svg(width, 52, pacman(left + 9, 26, 8, colour) + text(left + 28, 33, label, 13, colour), colour)


def wrap(items: Sequence[str], limit: int) -> list[str]:
    lines = [""]
    for item in items:
        joined = f"{lines[-1]} {item}".strip()
        if len(joined) <= limit:
            lines[-1] = joined
        else:
            lines.append(item)
    return lines


def main_field(title: str, lines: Sequence[str]) -> str:
    body = pacman(48, 52, 18) + dot(78, 52, 2) + dot(91, 52, 2) + text(108, 45, "MAIN FIELD", 11, MUTED)
    body += text(108, 69, title, 16, YELLOW)
    return svg(HALF, 196, body + "".join(dot(34, 107 + i * 27, 2.2, YELLOW) + text(48, 113 + i * 27, line, 12)
                                        for i, line in enumerate(lines)), YELLOW)


def skills(title: str, colour: str, items: Sequence[str]) -> str:
    """Each skill in its own rounded pill, flowing onto new rows."""
    body, x, y = ghost(46, 44, 14, colour) + text(74, 51, title, 15, colour), 28, 76
    for item in items:
        width = len(item) * 12 + 22
        if x + width > HALF - 24:
            x, y = 28, y + 37
        body += (f'<rect x="{x}" y="{y}" width="{width}" height="28" rx="14" {glass(colour, 1, .07)} stroke-opacity=".45"/>'
                 f'{text(x + 11, y + 20, item, 12)}')
        x += width + 8
    if y + 28 > 182:
        raise ValueError(f"Too many skills for one panel: {title}")
    return svg(HALF, 196, body, colour)


def project(title: str, summary: str, stack: str, colour: str, width: int = HALF) -> str:
    # Wide cards shrink to half size on a phone, so their text starts out larger.
    height, top, step, small, big = (216, 88, 21, 12, 15) if width == HALF else (226, 96, 30, 18, 22)
    limit = (width - 56) // small
    lines, tools = wrap(summary.split(), limit), wrap(stack.split(), limit)
    if top + len(lines) * step > height - 14 - len(tools) * 19 or len(title) * big > width - 110:
        raise ValueError(f"Text does not fit the card: {title}")
    body = ghost(46, 44, 14, colour) + text(62 + big * .8, 44 + big / 2, title, big, colour)
    body += "".join(text(28, top + i * step, line, small) for i, line in enumerate(lines))
    body += "".join(text(28, height - 26 - (len(tools) - 1 - i) * 19, line, small - 1, MUTED) for i, line in enumerate(tools))
    return svg(width, height, body, colour)


def difficulty(easy: int, medium: int, hard: int) -> str:
    """A pie chart shaped like Pac-Man: the slices share the 290 degrees that are not his mouth."""
    total, angle = easy + medium + hard, 35.0
    body = text(28, 46, "LEETCODE SCORE", 15, YELLOW)
    for i, (label, count, colour) in enumerate((("EASY", easy, CYAN), ("MEDIUM", medium, ORANGE), ("HARD", hard, RED))):
        sweep = 290 * count / total
        body += wedge(98, 136, 62, angle, angle + sweep, glass(colour, 1.5, .2))
        body += dot(212, 88 + i * 32, 4, colour) + text(228, 94 + i * 32, label, 12) + text(382, 94 + i * 32, count, 13, colour, "end")
        angle += sweep
    body += dot(118, 105, 3.5, TEXT) + dot(138, 136, 2.5) + dot(156, 136, 2.5)
    return svg(HALF, 222, body + text(207, 196, "SOLVED", 12, MUTED) + text(382, 199, total, 18, YELLOW, "end"), YELLOW)


def kinds(coding: int, database: int) -> str:
    """Two dotted lines that Pac-Man has eaten up to each share."""
    total, body = coding + database, text(28, 46, "PROBLEM TYPES", 15, PINK)
    for i, (label, count, colour) in enumerate((("CODING", coding, YELLOW), ("DATABASE", database, PINK))):
        y, end = 98 + i * 66, 40 + 324 * count / total
        body += text(28, y, label, 12) + text(382, y, count, 15, colour, "end")
        line = PELLET if colour == YELLOW else colour
        body += f'<path d="M30 {y + 24}H{end - 12:.1f}" stroke="{line}" stroke-width="3" stroke-linecap="round"/>'
        body += pacman(end, y + 24, 9, colour)
        body += "".join(dot(x, y + 24, 1.6) for x in range(36, 384, 12) if x > end + 14)
    return svg(HALF, 222, body, PINK)


def badges(items: Sequence[tuple[str, bytes]]) -> str:
    """Badge art (WebP) in a row."""
    gap = (WIDE - 48) / len(items)
    body = text(28, 46, "LEETCODE BADGES", 16, ORANGE)
    for i, (label, image) in enumerate(items):
        cx = 24 + gap * (i + .5)
        body += (f'<image x="{cx - 56:.1f}" y="70" width="112" height="112" '
                 f'href="data:image/webp;base64,{base64.b64encode(image).decode()}"/>')
        body += text(cx, 210, label, 11, MUTED, "middle") + (dot(24 + gap * i, 126, 2.2) if i else "")
    return svg(WIDE, 234, body, ORANGE)


def activity(title: str, summary: str, counts: dict[date, int], colour: str) -> str:
    """One dot per day in a bordered block per month, weeks as columns starting on Sunday. A bigger dot is a busier day."""
    gap, blocks = 13, []
    for _, group in groupby(sorted(counts), key=lambda day: (day.year, day.month)):
        month = list(group)
        first = (month[0].weekday() + 1) % 7
        blocks.append((month, first, (len(month) + first + 6) // 7))
    pitch = (WIDE - 56 - gap * (len(blocks) - 1)) / sum(columns for *_, columns in blocks)
    body, left = text(28, 46, title, 16, colour) + text(WIDE - 28, 45, summary, 13, MUTED, "end"), 28.0
    for month, first, columns in blocks:
        body += (f'<rect x="{left - 4:.1f}" y="91" width="{columns * pitch + 8:.1f}" height="90" rx="7" fill="none" '
                 f'stroke="{colour}" stroke-width="1.25" stroke-opacity=".45" stroke-dasharray="4 4" stroke-linecap="round"/>')
        if columns > 2:
            body += text(round(left + columns * pitch / 2, 1), 82, month[0].strftime("%b").upper(), 11, MUTED, "middle")
        for i, day in enumerate(month):
            column, row = divmod(i + first, 7)
            n = counts[day]
            radius = 1.2 if n == 0 else 2.1 if n < 3 else 2.9 if n < 6 else 3.6 if n < 10 else 4.3
            body += dot(left + pitch * (column + .5), 100 + row * 12, radius, MUTED if n == 0 else PELLET if colour == YELLOW else colour,
                        ' opacity=".7"' if n == 0 else "")
        left += columns * pitch + gap
    return svg(WIDE, 196, body, colour)
