"""The look of the page: the person's own theme, or the default one.

A theme needs three colors; the rest is worked out from them. Only hex colors and font
names get through, and text has to be readable, so a theme can't break the page.
"""
from __future__ import annotations

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})\Z")
FONT_NAME = re.compile(r"[\w][\w .-]{0,60}\Z")
FONT_FILES = (".woff2", ".woff", ".ttf", ".otf")
COLORS = ("bg", "text", "accent", "surface", "border", "header", "bar", "button")

DEFAULT_FONTS = {
    "serif": HERE / "fonts" / "InstrumentSerif-Regular.ttf",
    "serif-italic": HERE / "fonts" / "InstrumentSerif-Italic.ttf",
    "terminal": HERE / "fonts" / "VT323-Regular.ttf",
    "pixel": HERE / "fonts" / "PressStart2P-Regular.ttf",
}
DEFAULT_CSS = """
@font-face{font-family:"PP Serif";src:url(font/serif)}
@font-face{font-family:"PP Serif";font-style:italic;src:url(font/serif-italic)}
@font-face{font-family:"PP Terminal";src:url(font/terminal)}
@font-face{font-family:"PP Pixel";src:url(font/pixel)}
:root{color-scheme:light;--bg:#f4f1ea;--surface:#fff;--text:#14110f;--muted:#6b665e;--border:#14110f;--header:#c8d9c0;--on-header:#14110f;
--pick:#f4e1a1;--accent:#14110f;--bar:#14110f;--on-bar:#f4f1ea;--button:#f4e1a1;--on-button:#14110f;--ball:#f4e1a1;
--radius:0px;--shadow:4px 4px 0 #14110f;--shadow-s:3px 3px 0 #14110f;--title:"PP Serif",Georgia,serif;--body:"PP Terminal",ui-monospace,monospace;--label:"PP Pixel",ui-monospace,monospace}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#14110f;--surface:#1d1916;--text:#f4f1ea;--muted:#a8a196;--border:#f4f1ea;--header:#2a2521;--on-header:#f4e1a1;
--pick:#4a4224;--accent:#f4e1a1;--bar:#0b0908;--shadow:4px 4px 0 #f4e1a1;--shadow-s:3px 3px 0 #6b665e}}
"""


def _rgb(color: str):
    h = color[1:]
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def contrast(a: str, b: str) -> float:
    def light(color):
        r, g, b_ = [(v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4)
                    for v in _rgb(color)]
        return .2126 * r + .7152 * g + .0722 * b_
    hi, lo = sorted((light(a), light(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def mix(a: str, b: str, part: float) -> str:
    """`part` of a, the rest of b."""
    return "#" + "".join(f"{round(x * part + y * (1 - part)):02x}" for x, y in zip(_rgb(a), _rgb(b)))


def _readable_on(color: str) -> str:
    return max(("#ffffff", "#111111"), key=lambda c: contrast(c, color))


def _colors(given, where: str) -> str:
    if not isinstance(given, dict):
        raise ValueError(f"{where} must be a group of colors")
    unknown = set(given) - set(COLORS)
    if unknown:
        raise ValueError(f"{where}: unknown color \"{sorted(unknown)[0]}\" (use: {', '.join(COLORS)})")
    for name in ("bg", "text", "accent"):
        if name not in given:
            raise ValueError(f"{where}: missing \"{name}\"")
    for name, value in given.items():
        if not isinstance(value, str) or not HEX.match(value):
            raise ValueError(f"{where}: \"{name}\" must be a hex color like #1a2b3c")
    c = dict(given)
    c.setdefault("surface", c["bg"])
    c.setdefault("border", mix(c["text"], c["surface"], .25))
    c.setdefault("header", mix(c["accent"], c["surface"], .14))
    c.setdefault("bar", c["text"])
    c.setdefault("button", c["accent"])
    for ground in ("bg", "surface"):
        ratio = contrast(c["text"], c[ground])
        if ratio < 4.5:
            raise ValueError(f"{where}: \"text\" is hard to read on \"{ground}\" "
                             f"(contrast {ratio:.1f}, needs 4.5)")
    # Secondary text: as soft as it can be and still readable.
    muted = next(m for m in (mix(c["text"], c["surface"], p / 100) for p in range(62, 101, 2))
                 if min(contrast(m, c["bg"]), contrast(m, c["surface"])) >= 4.5 or m == mix(c["text"], c["surface"], 1))
    pick = next(p for p in (mix(c["accent"], c["surface"], s / 100) for s in (18, 12, 6, 0))
                if contrast(c["text"], p) >= 4.5)
    values = {**{k: c[k] for k in ("bg", "surface", "text", "border", "header", "accent", "bar", "button")},
              "muted": muted, "pick": pick, "on-header": _readable_on(c["header"]),
              "on-bar": _readable_on(c["bar"]), "on-button": _readable_on(c["button"]),
              "ball": c["accent"] if contrast(c["accent"], c["surface"]) >= 1.5 else c["text"]}
    return ";".join(f"--{k}:{v}" for k, v in values.items())


def build(theme, base: Path):
    """Returns (css, {font name: file}, is it the person's own look?)."""
    if not theme:
        return DEFAULT_CSS, DEFAULT_FONTS, False
    if not isinstance(theme, dict):
        raise ValueError("\"theme\" must be an object")
    unknown = set(theme) - {"colors", "dark", "fonts", "radius", "shadow"}
    if unknown:
        raise ValueError(f"theme: unknown setting \"{sorted(unknown)[0]}\"")
    radius = theme.get("radius", 10)
    if isinstance(radius, bool) or not isinstance(radius, (int, float)) or not 0 <= radius <= 40:
        raise ValueError("theme: \"radius\" must be a number from 0 to 40")
    shadows = {"none": "none", "soft": "0 6px 24px rgba(0,0,0,.12)", "hard": "4px 4px 0 var(--border)"}
    shadow = theme.get("shadow", "none")
    if shadow not in shadows:
        raise ValueError("theme: \"shadow\" must be none, soft or hard")

    css, files, families = "", {}, {}
    fonts = theme.get("fonts") or {}
    for role in ("title", "body"):
        name = fonts.get(role) or fonts.get("body") or "system-ui"
        if not isinstance(name, str) or not FONT_NAME.match(name):
            raise ValueError(f"theme: \"{role}\" must be one font name, like Inter")
        families[role] = "system-ui,sans-serif" if name == "system-ui" else f'"{name}",system-ui,sans-serif'
        if fonts.get(role + "File"):
            f = (base / str(fonts[role + "File"])).expanduser().resolve()
            if f.suffix.lower() not in FONT_FILES or not f.is_file():
                raise ValueError(f"theme: font file not found or not a font: {f}")
            files[role] = f
            css += f'@font-face{{font-family:"PP {role}";src:url(font/{role});font-weight:100 900}}\n'
            families[role] = f'"PP {role}",' + families[role]
    colors = _colors(theme.get("colors"), "theme colors")
    scheme = "light" if contrast(theme["colors"]["bg"], "#000000") > 5 else "dark"
    css += (f":root{{color-scheme:{scheme};{colors};--radius:{radius}px;--shadow:{shadows[shadow]};"
            f"--shadow-s:none;--title:{families['title']};--body:{families['body']};--label:{families['body']}}}\n")
    if theme.get("dark"):
        css += f"@media(prefers-color-scheme:dark){{:root{{color-scheme:dark;{_colors(theme['dark'], 'theme dark')}}}}}\n"
    return css, files, True
