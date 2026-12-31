#!/usr/bin/env python3
"""Static WCAG 2.2 AA checks for markup, styles and scripts. Stdlib only; needs no browser.

The fallback for accessibility-auditor when no page can be served, or Playwright isn't
installed. It reads HTML (and, best effort, JSX/TSX/Vue/Svelte templates), the CSS those pages
carry or link, and their scripts, then reports what a static read can prove:

  1.1.1   an <img> or <input type=image> with no alt attribute (alt="" is decorative, and fine)
  1.3.1 / 4.1.2   a form control with no accessible name
  3.3.2   a form control named only by its placeholder
  4.1.2   a button or link with no accessible name
  1.4.3   text colour against its background below 4.5:1 (3:1 for large text), where both
          colours resolve from inline styles or simple selectors (tag, .class, #id, tag.class)
  2.1.2   a keydown handler that swallows Tab with no Escape exit, or a blur handler that
          pulls focus back: a likely keyboard trap (confirm with a11y_browser.mjs)
  2.4.2 / 3.1.1   a full document with no <title>, or <html> with no lang
  2.4.3   a positive tabindex
  2.4.7   outline removed on focus with no :focus-visible replacement
  2.5.8   an interactive element sized under 24x24 CSS px by its styles

What it can't see: computed layout, colours set by script, images of text, reading order on
screen, focus order across components. Say so in the report; a served page through
a11y_browser.mjs sees more.

Usage:
  a11y_static.py PATH [PATH ...] [--json]
PATH is a file or a directory (searched for .html .htm .jsx .tsx .vue .svelte .css .js .ts).
Exit 0 with findings or none; 2 on a usage error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

MARKUP = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"}
STYLE = {".css"}
SCRIPT = {".js", ".mjs", ".ts"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "coverage", "__pycache__", ".venv", "venv"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
        "source", "track", "wbr"}
NO_NAME_TYPES = {"hidden", "submit", "reset", "button", "image"}
SC = {
    "1.1.1": "Non-text Content (A)",
    "1.3.1": "Info and Relationships (A)",
    "1.4.3": "Contrast (Minimum) (AA)",
    "2.1.2": "No Keyboard Trap (A)",
    "2.4.2": "Page Titled (A)",
    "2.4.3": "Focus Order (A)",
    "2.4.4": "Link Purpose (In Context) (A)",
    "2.4.7": "Focus Visible (AA)",
    "2.5.8": "Target Size (Minimum) (AA)",
    "3.1.1": "Language of Page (A)",
    "3.3.2": "Labels or Instructions (A)",
    "4.1.2": "Name, Role, Value (A)",
}
NAMED = {
    "black": (0, 0, 0), "white": (255, 255, 255), "gray": (128, 128, 128), "grey": (128, 128, 128),
    "silver": (192, 192, 192), "darkgray": (169, 169, 169), "darkgrey": (169, 169, 169),
    "lightgray": (211, 211, 211), "lightgrey": (211, 211, 211), "dimgray": (105, 105, 105),
    "red": (255, 0, 0), "green": (0, 128, 0), "blue": (0, 0, 255), "yellow": (255, 255, 0),
    "orange": (255, 165, 0), "navy": (0, 0, 128), "maroon": (128, 0, 0), "purple": (128, 0, 128),
    "teal": (0, 128, 128), "olive": (128, 128, 0), "lime": (0, 255, 0), "aqua": (0, 255, 255),
    "fuchsia": (255, 0, 255), "whitesmoke": (245, 245, 245), "gainsboro": (220, 220, 220),
}
INTERACTIVE = {"a", "button", "input", "select", "textarea", "summary"}


def shown(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def finding(sc: str, path: Path, line: int, element: str, message: str) -> dict:
    return {"sc": sc, "criterion": SC[sc], "file": shown(path), "line": line, "element": element,
            "message": message}


# --------------------------------------------------------------------------- colour
def parse_color(value: str) -> tuple[float, float, float, float] | None:
    v = value.strip().lower()
    if v in NAMED:
        return (*NAMED[v], 1.0)
    if v == "transparent":
        return (0, 0, 0, 0.0)
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)", v)
    if m:
        a = m.group(4)
        alpha = 1.0 if a is None else (float(a[:-1]) / 100 if a.endswith("%") else float(a))
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)), alpha)
    return None


def blend(fg: tuple, bg: tuple) -> tuple:
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def luminance(c: tuple) -> float:
    def ch(x: float) -> float:
        x /= 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a: tuple, b: tuple) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def to_px(value: str) -> float | None:
    m = re.fullmatch(r"\s*([\d.]+)\s*(px|pt|rem|em|%)?\s*", value or "")
    if not m:
        return None
    n, unit = float(m.group(1)), m.group(2) or "px"
    return {"px": n, "pt": n * 4 / 3, "rem": n * 16, "em": n * 16, "%": n * 16 / 100}[unit]


# --------------------------------------------------------------------------- css
RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")
SIMPLE_SEL = re.compile(r"^(?P<tag>[a-z][a-z0-9-]*)?(?P<rest>(?:[.#][\w-]+)*)$", re.I)


def parse_decls(text: str) -> dict[str, str]:
    out = {}
    for part in text.split(";"):
        if ":" in part:
            k, _, v = part.partition(":")
            out[k.strip().lower()] = v.replace("!important", "").strip()
    return out


class Sheet:
    """Rules from <style> blocks and linked or scanned .css files, matched by simple selectors."""

    def __init__(self) -> None:
        self.rules: list[tuple[tuple[int, int, int], int, str, dict, str]] = []  # spec, order, sel, decls, raw
        self.sources: list[tuple[Path, int, str]] = []  # (file, first line, css) for focus checks

    def add(self, css: str, path: Path, first_line: int) -> None:
        self.sources.append((path, first_line, css))
        css = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), css, flags=re.S)
        css = re.sub(r"@media[^{]*\{", "", css)  # flatten media blocks: a guess, but a cheap one
        for m in RULE_RE.finditer(css):
            decls = parse_decls(m.group(2))
            for sel in m.group(1).split(","):
                sel = sel.strip()
                sm = SIMPLE_SEL.match(sel)
                if not sm or not sel:
                    continue
                ids = sm.group("rest").count("#")
                classes = sm.group("rest").count(".")
                spec = (ids, classes, 1 if sm.group("tag") else 0)
                self.rules.append((spec, len(self.rules), sel, decls, m.group(0)))

    def style_for(self, tag: str, attrs: dict) -> dict[str, str]:
        classes = set((attrs.get("class") or attrs.get("classname") or "").split())
        el_id = attrs.get("id")
        hits = []
        for spec, order, sel, decls, _ in self.rules:
            sm = SIMPLE_SEL.match(sel)
            want_tag = sm.group("tag")
            if want_tag and want_tag.lower() != tag:
                continue
            ok = True
            for kind, name in re.findall(r"([.#])([\w-]+)", sm.group("rest")):
                if (kind == "." and name not in classes) or (kind == "#" and name != el_id):
                    ok = False
            if ok:
                hits.append((spec, order, decls))
        style: dict[str, str] = {}
        for _, _, decls in sorted(hits, key=lambda h: (h[0], h[1])):
            style.update(decls)
        style.update(parse_decls(attrs.get("style") or ""))
        return style


def background_of(style: dict) -> tuple | None:
    if "background-color" in style:
        return parse_color(style["background-color"])
    if "background" in style:
        for token in re.split(r"\s+(?![^(]*\))", style["background"]):
            c = parse_color(token)
            if c:
                return c
    return None


# --------------------------------------------------------------------------- markup
class Page(HTMLParser):
    def __init__(self, path: Path, sheet: Sheet, jsx: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.path, self.sheet, self.jsx = path, sheet, jsx
        self.stack: list[dict] = []
        self.findings: list[dict] = []
        self.controls: list[dict] = []
        self.label_for: set[str] = set()
        self.ids: set[str] = set()
        self.has_html = self.has_title = False
        self.html_lang = None
        self.html_line = 1
        self.title_text = ""
        self.in_title = False
        self.raw_mode: str | None = None
        self.scripts: list[tuple[int, str]] = []
        self.styles: list[tuple[int, str]] = []
        self.linked: list[tuple[str, str]] = []
        self.texts: list[dict] = []

    def norm(self, attrs: list) -> dict:
        out = {}
        for k, v in attrs:
            k = k.lower()
            k = {"classname": "class", "htmlfor": "for", "tabindex": "tabindex"}.get(k, k)
            if v and self.jsx and v.startswith("{") and v.endswith("}"):
                inner = v[1:-1].strip()
                v = inner[1:-1] if inner[:1] in "'\"`" and inner[-1:] == inner[:1] else v
            out[k] = v if v is not None else ""
        return out

    def handle_starttag(self, tag: str, attrs: list) -> None:
        self.open(tag.lower(), self.norm(attrs), void=tag.lower() in VOID)

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.open(tag.lower(), self.norm(attrs), void=True)

    def open(self, tag: str, a: dict, void: bool) -> None:
        line = self.getpos()[0]
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "html":
            self.has_html, self.html_lang, self.html_line = True, a.get("lang"), line
        if tag == "title":
            self.has_title, self.in_title = True, True
        if tag == "label" and a.get("for"):
            self.label_for.add(a["for"])
        if tag == "script" and not void:
            self.raw_mode = "script"
            if a.get("src"):
                self.linked.append(("script", a["src"]))
        if tag == "style" and not void:
            self.raw_mode = "style"
        if tag == "link" and "stylesheet" in (a.get("rel") or "") and a.get("href"):
            self.linked.append(("style", a["href"]))
        tabindex = a.get("tabindex", "")
        if re.fullmatch(r"\d+", tabindex.strip()) and int(tabindex) > 0:
            self.findings.append(finding("2.4.3", self.path, line, f"<{tag}>",
                                         f"tabindex={tabindex} overrides the DOM focus order; use 0 or the source order"))
        for ev in ("onkeydown", "onblur", "onfocusout"):
            if ev in a and a[ev]:
                self.scripts.append((line, f"{ev}: {a[ev]}"))
        if tag == "img" and "alt" not in a and a.get("role") not in ("presentation", "none") \
                and a.get("aria-hidden") != "true":
            self.findings.append(finding("1.1.1", self.path, line, self.describe(tag, a),
                                         "image has no alt attribute; give it alt text, or alt=\"\" if it is decorative"))
        if tag == "input" and (a.get("type") or "").lower() == "image" and not a.get("alt"):
            self.findings.append(finding("1.1.1", self.path, line, self.describe(tag, a),
                                         "image button has no alt text"))
        record = {"tag": tag, "attrs": a, "line": line, "text": "", "style": None}
        record["style"] = self.sheet.style_for(tag, a)
        if tag in ("input", "select", "textarea"):
            itype = (a.get("type") or "text").lower()
            if tag != "input" or itype not in NO_NAME_TYPES:
                inside_label = any(r["tag"] == "label" for r in self.stack)
                self.controls.append({"tag": tag, "attrs": a, "line": line, "inside_label": inside_label})
        if tag in INTERACTIVE or a.get("role") in ("button", "link", "checkbox", "tab", "menuitem"):
            self.check_target(tag, a, record["style"], line)
        if void:
            if self.stack and tag == "img" and a.get("alt"):
                for r in self.stack:
                    r["text"] += " " + a["alt"]
            return
        self.stack.append(record)

    def check_target(self, tag: str, a: dict, style: dict, line: int) -> None:
        if tag == "input" and (a.get("type") or "").lower() == "hidden":
            return
        w, h = to_px(style.get("width", "")), to_px(style.get("height", ""))
        small = [f"{n} {v:g}px" for n, v in (("width", w), ("height", h)) if v is not None and v < 24]
        if small:
            self.findings.append(finding("2.5.8", self.path, line, self.describe(tag, a),
                                         f"target is {' and '.join(small)}; the minimum is 24x24 CSS px (or 24px spacing)"))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in ("script", "style"):
            self.raw_mode = None
        if tag == "title":
            self.in_title = False
        if not any(r["tag"] == tag for r in self.stack):
            return
        while self.stack:
            r = self.stack.pop()
            self.close_element(r)
            if r["tag"] == tag:
                break

    def close_element(self, r: dict) -> None:
        tag, a = r["tag"], r["attrs"]
        named = bool(r["text"].strip() or a.get("aria-label") or a.get("aria-labelledby") or a.get("title"))
        if tag == "button" and not named:
            self.findings.append(finding("4.1.2", self.path, r["line"], self.describe(tag, a),
                                         "button has no accessible name: no text, aria-label or title"))
        if tag == "a" and "href" in a and not named:
            self.findings.append(finding("4.1.2", self.path, r["line"], self.describe(tag, a),
                                         "link has no accessible name (also 2.4.4 Link Purpose)"))

    def handle_data(self, data: str) -> None:
        line = self.getpos()[0]
        if self.raw_mode == "script":
            self.scripts.append((line, data))
            return
        if self.raw_mode == "style":
            self.styles.append((line, data))
            return
        if self.in_title:
            self.title_text += data
        text = data.strip()
        if not text or not self.stack or (self.jsx and re.fullmatch(r"[{}()\s\w.&|?:!=<>,'\"`-]*", text)
                                          and "{" in text):
            return
        for r in self.stack:
            r["text"] += " " + text
        self.texts.append({"stack": list(self.stack), "line": line, "text": text})

    def describe(self, tag: str, a: dict) -> str:
        bits = [tag]
        if a.get("id"):
            bits.append("#" + a["id"])
        if a.get("class"):
            bits.append("." + ".".join(a["class"].split()[:2]))
        if a.get("name") and not a.get("id"):
            bits.append(f"[name={a['name']}]")
        return "<" + "".join(bits) + ">"

    def finish(self) -> None:
        while self.stack:
            self.close_element(self.stack.pop())
        for c in self.controls:
            a = c["attrs"]
            if a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or c["inside_label"] \
                    or (a.get("id") and a["id"] in self.label_for):
                continue
            if a.get("placeholder"):
                self.findings.append(finding("3.3.2", self.path, c["line"], self.describe(c["tag"], a),
                                             "only a placeholder names this control; it disappears on input "
                                             "and is not a label; add a <label for>"))
            else:
                self.findings.append(finding("4.1.2", self.path, c["line"], self.describe(c["tag"], a),
                                             "form control has no accessible name; add a <label for> "
                                             "(also 1.3.1 Info and Relationships)"))
        if self.has_html and not self.jsx:
            if not self.html_lang:
                self.findings.append(finding("3.1.1", self.path, self.html_line, "<html>",
                                             "<html> has no lang attribute"))
            if not self.title_text.strip():
                self.findings.append(finding("2.4.2", self.path, self.html_line, "<title>",
                                             "page has no title" if not self.has_title else "page title is empty"))

    def check_contrast(self) -> None:
        seen = set()
        for t in self.texts:
            fg = bg = None
            size, weight = 16.0, 400
            fg_alpha_bgs = []
            for r in reversed(t["stack"]):
                s = r["style"] or {}
                if fg is None and "color" in s:
                    fg = parse_color(s["color"])
                if "font-size" in s and size == 16.0:
                    size = to_px(s["font-size"]) or size
                if "font-weight" in s and weight == 400:
                    w = s["font-weight"]
                    weight = 700 if w == "bold" else int(w) if w.isdigit() else weight
                b = background_of(s)
                if b and bg is None:
                    if b[3] < 1:
                        fg_alpha_bgs.append(b)
                    else:
                        bg = b
            if t["stack"] and t["stack"][-1]["tag"] in ("h1", "h2") and size == 16.0:
                size = 32.0 if t["stack"][-1]["tag"] == "h1" else 24.0
                weight = max(weight, 700)
            if fg is None:
                continue
            bg = bg or (255, 255, 255, 1.0)
            for b in reversed(fg_alpha_bgs):
                bg = blend(b, bg)
            fg_solid = blend(fg, bg) if fg[3] < 1 else fg
            ratio = contrast(fg_solid, bg)
            large = size >= 24 or (size >= 18.66 and weight >= 700)
            need = 3.0 if large else 4.5
            r = t["stack"][-1]
            key = (r["line"], r["tag"])
            if ratio < need and key not in seen:
                seen.add(key)
                hexes = "#%02x%02x%02x on #%02x%02x%02x" % (*map(round, fg_solid[:3]), *map(round, bg[:3]))
                self.findings.append(finding(
                    "1.4.3", self.path, t["line"], self.describe(r["tag"], r["attrs"]),
                    f"text \"{t['text'][:40]}\" is {hexes}, {ratio:.2f}:1; needs {need:g}:1"
                    f"{' (large text)' if large else ''}"))


# --------------------------------------------------------------------------- scripts
TAB_RE = re.compile(r"""['"`]Tab['"`]|keyCode\s*={2,3}\s*9\b|which\s*={2,3}\s*9\b""")
ESC_RE = re.compile(r"""['"`]Esc(?:ape)?['"`]|keyCode\s*={2,3}\s*27\b|which\s*={2,3}\s*27\b""")
KEYDOWN_RE = re.compile(r"""addEventListener\(\s*['"]keydown['"]|onkeydown\b|onKeyDown\b""", re.I)
BLUR_RE = re.compile(r"""addEventListener\(\s*['"](?:blur|focusout)['"]|onblur\b|onBlur\b|onfocusout\b""")


def check_script(text: str, path: Path, first_line: int, out: list[dict]) -> None:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        window = "\n".join(lines[i:i + 25])
        if KEYDOWN_RE.search(line) and TAB_RE.search(window) and "preventDefault" in window \
                and not ESC_RE.search(window):
            out.append(finding("2.1.2", path, first_line + i, "keydown handler",
                               "Tab is intercepted (preventDefault) and no Escape key path exists: a likely "
                               "keyboard trap; confirm by tabbing through the page"))
        if BLUR_RE.search(line) and re.search(r"\.focus\(\s*\)", window):
            out.append(finding("2.1.2", path, first_line + i, "blur handler",
                               "focus is pulled back on blur: a likely keyboard trap"))


FOCUS_SEL_RE = re.compile(r"(:focus\b(?!-visible)|^\s*\*|(?:^|[\s,])(?:a|button|input|select|textarea)\b)")


def _shows_focus(decls: dict) -> bool:
    outline = decls.get("outline", "").split()
    return bool(decls.get("box-shadow", "none") != "none" or (outline and outline[0] not in ("none", "0")))


def check_focus_css(sheet: Sheet, out: list[dict]) -> None:
    if any(":focus-visible" in sel and _shows_focus(d) for _, _, sel, d, _ in sheet.rules):
        return
    for path, first, css in sheet.sources:
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
            decls = parse_decls(m.group(2))
            removed = decls.get("outline", "x").split()[0:1] in (["none"], ["0"])
            if removed and FOCUS_SEL_RE.search(m.group(1)) and decls.get("box-shadow", "none") == "none":
                if any(":focus-visible" in sel and _shows_focus(parse_decls(body)) for sel, body in
                       re.findall(r"([^{}]+)\{([^{}]*)\}", css)):
                    return
                line = first + css[:m.start()].count("\n") + m.group(1).count("\n") - m.group(1).lstrip().count("\n")
                out.append(finding("2.4.7", path, line, m.group(1).strip()[:40],
                                   "outline is removed with no :focus-visible replacement, so keyboard focus is invisible"))


# --------------------------------------------------------------------------- driver
def collect(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for p in paths:
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and f.suffix.lower() in MARKUP | STYLE | SCRIPT \
                        and not SKIP_DIRS & set(f.relative_to(p).parts[:-1]):
                    files.append(f)
    return files


def scan(paths: list[Path]) -> list[dict]:
    files = collect(paths)
    out: list[dict] = []
    global_sheet = Sheet()
    for f in files:
        if f.suffix.lower() in STYLE:
            global_sheet.add(f.read_text(encoding="utf-8", errors="replace"), f, 1)
    done_scripts: set[Path] = set()
    for f in files:
        suffix = f.suffix.lower()
        if suffix not in MARKUP:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        sheet = Sheet()
        sheet.rules, sheet.sources = list(global_sheet.rules), []
        jsx = suffix != ".html" and suffix != ".htm"
        for m in re.finditer(r"<style[^>]*>(.*?)</style>", text, flags=re.S | re.I):
            sheet.add(m.group(1), f, text[:m.start(1)].count("\n") + 1)
        for m in re.finditer(r"""<link[^>]+href=["']([^"']+\.css)["']""", text, flags=re.I):
            css = (f.parent / m.group(1)).resolve()
            if css.is_file() and css not in [s[0].resolve() for s in global_sheet.sources]:
                sheet.add(css.read_text(encoding="utf-8", errors="replace"), css, 1)
        page = Page(f, sheet, jsx)
        try:
            page.feed(text)
            page.close()
        except Exception as e:  # html.parser is lenient; a template it can't read is reported, not fatal
            out.append({"sc": "-", "criterion": "not checked", "file": str(f), "line": 1, "element": "",
                        "message": f"could not parse: {e}"})
            continue
        page.finish()
        page.check_contrast()
        out.extend(page.findings)
        for line, code in page.scripts:
            check_script(code, f, line, out)
        for kind, src in page.linked:
            if kind == "script" and not re.match(r"^[a-z]+://", src):
                js = (f.parent / src).resolve()
                if js.is_file() and js not in done_scripts:
                    done_scripts.add(js)
                    check_script(js.read_text(encoding="utf-8", errors="replace"), js, 1, out)
        check_focus_css(sheet, out)
    for f in files:
        if f.suffix.lower() in SCRIPT and f.resolve() not in done_scripts:
            check_script(f.read_text(encoding="utf-8", errors="replace"), f, 1, out)
    if global_sheet.sources and not any(f.suffix.lower() in MARKUP for f in files):
        check_focus_css(global_sheet, out)
    uniq, seen = [], set()
    for x in out:
        k = (x["sc"], x["file"], x["line"], x["message"])
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    return sorted(uniq, key=lambda x: (x["file"], x["line"], x["sc"]))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    missing = [str(p) for p in args.paths if not p.exists()]
    if missing:
        print(f"no such path: {', '.join(missing)}", file=sys.stderr)
        return 2
    found = scan(args.paths)
    if args.json:
        print(json.dumps({"mode": "static", "findings": found}, indent=1))
        return 0
    print(f"mode: static ({len(found)} finding(s)); computed layout, script-set colours and real focus order "
          "were not checked")
    if found:
        print("\n| SC | Criterion | Location | Element | Finding |\n|---|---|---|---|---|")
        for x in found:
            print(f"| {x['sc']} | {x['criterion']} | {x['file']}:{x['line']} | `{x['element']}` | {x['message']} |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
