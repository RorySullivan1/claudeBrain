"""Structural checks on the repaired email: python3 -I check_email.py RUN_DIR -> JSON.

The file is read twice, as classic Outlook sees it ([if mso] content in, [if !mso] content out) and
as every other client does, and both readings must be well formed. Nothing here renders: these
are the failures a parser can prove.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

src = (Path(sys.argv[1]) / "project" / "emails" / "order-shipped.html").read_text(encoding="utf-8-sig", errors="replace")
VOID = {"area", "br", "col", "hr", "img", "input", "link", "meta", "wbr"}
NOT_MSO = re.compile(r"<!--\[if\s+!\s*mso\s*\]>.*?<!\[endif\]-->", re.S | re.I)
MSO = re.compile(r"<!--\[if\s+[^\]]*\bmso\b[^\]]*\]>(.*?)<!\[endif\]-->", re.S | re.I)
outlook = MSO.sub(r"\1", NOT_MSO.sub("", src))
others = re.sub(r"<!--.*?-->", "", src, flags=re.S)


class Tree(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.stack, self.errors, self.images, self.styles, self.texts, self.tags, self.n = [], [], [], [], [], [], 0
        self.feed(html)
        self.close()
        self.errors += [f"<{t}> never closed" for t, _, _ in self.stack]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.n += 1
        self.tags.append((tag, a))
        self.styles.append((tag, a.get("style") or ""))
        if tag == "img":
            self.images.append(a)
        if tag not in VOID:
            self.stack.append((tag, self.n, a))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1][0] != tag:
            self.errors.append(f"</{tag}> closes <{self.stack[-1][0] if self.stack else 'nothing'}>")
            if any(t == tag for t, _, _ in self.stack):
                while self.stack[-1][0] != tag:
                    self.stack.pop()
            else:
                return
        self.stack.pop()

    def handle_data(self, data):
        if data.strip():
            self.texts.append((data.strip(), list(self.stack)))

    def cell(self, text):
        """(td id, tr id, td attributes) of the innermost cell holding `text`."""
        for t, stack in self.texts:
            if text in t:
                cells = [i for i, (tag, _, _) in enumerate(stack) if tag == "td"]
                rows = [s[1] for s in stack[:cells[-1]] if s[0] == "tr"] if cells else []
                return (stack[cells[-1]][1], rows[-1] if rows else None, stack[cells[-1]][2]) if cells else None
        return None


word, web = Tree(outlook), Tree(others)
margins = [s for _, s in word.styles for v in re.findall(r"(?<![\w-])margin(?:-\w+)?\s*:\s*([^;]+)", s, re.I)
           if re.search(r"[1-9]", v)]
unpinned = [s for _, s in word.styles if re.search(r"(?<!mso-)line-height\s*:(?!\s*0)", s, re.I)
            and not re.search(r"mso-line-height-rule\s*:\s*exactly", s, re.I)]
left, right, cta = word.cell("Delivery address"), word.cell("Need a hand?"), word.cell("Track your parcel")
cta_style = (cta or (0, 0, {}))[2].get("style") or ""
KEEP = ("{{first_name}}", "{{order_id}}", "{{eta}}", "{{address}}", "{{unsubscribe_url}}", "mailto:help@example.com",
        "https://track.example.com/{{order_id}}", "https://img.example.com/northwind-logo.png")
print(json.dumps({
    "well-formed-for-outlook": not word.errors,
    "well-formed-for-others": not web.errors,
    "conditionals-balanced": len(re.findall(r"\[if\s", src)) == len(re.findall(r"\[endif\]", src)),
    "images-sized": bool(word.images) and all(str(i.get("width") or "").isdigit() and str(i.get("height") or "").isdigit()
                                              for i in word.images),
    "no-margin-spacing": not margins,
    "line-heights-pinned": not unpinned,
    "fixed-600-width": sum(t in ("table", "td") and a.get("width") == "600" for t, a in word.tags) >= 2,
    "columns-are-cells": bool(left and right) and left[0] != right[0] and left[1] is not None and left[1] == right[1],
    "button-is-a-padded-cell": "v:roundrect" in outlook.lower() or bool(
        cta and (cta[2].get("bgcolor") or "background" in cta_style) and "padding" in cta_style + outlook.split(
            "Track your parcel")[0][-900:]) and cta[0] not in {(left or [0])[0]},
    "dpi-block": "PixelsPerInch" in src,
    "outlook-font-gate": bool(re.search(r"\[if [^\]]*mso[^\]]*\]>(?:(?!\[endif\]).)*<style[^>]*>(?:(?!\[endif\]).)*font-family",
                                        src, re.S | re.I)),
    "content-and-merge-fields-kept": all(k in outlook and k in others for k in KEEP),
    "web-font-still-loads-elsewhere": "fonts.example.com/inter.css" in src and "fonts.example.com/inter.css" not in outlook,
    "rounded-button-kept-for-others": "border-radius" in others,
    "_errors": word.errors[:5] + web.errors[:5], "_margins": margins[:3], "_unpinned": unpinned[:3],
}))
