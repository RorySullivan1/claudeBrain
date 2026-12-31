#!/usr/bin/env node
// Browser WCAG 2.2 AA checks for a served page or a local HTML file, through Playwright.
//
//   node a11y_browser.mjs TARGET [--json] [--screenshot FILE] [--width 1280] [--height 800]
//
// TARGET is a URL or a path to an .html file. The script:
//   1. runs axe-core (tags wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa) if axe-core resolves,
//      otherwise its own computed-style checks: names of controls, buttons and links, alt text,
//      text contrast and target size;
//   2. always walks the page with the Tab key, which axe cannot do: it reports a keyboard trap
//      (2.1.2) when focus cycles before reaching every tabbable element and Escape doesn't free
//      it, and focus with no visible indicator (2.4.7);
//   3. with --screenshot, saves a full-page PNG for a UX review.
//
// Exit 0 when it ran (findings or not), 3 when Playwright or its browser is missing (use
// a11y_static.py instead), 2 on a usage error. It installs nothing.
import { createRequire } from "node:module";
import { existsSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
const opt = { json: false, screenshot: null, width: 1280, height: 800 };
let target = null;
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === "--json") opt.json = true;
  else if (a === "--screenshot") opt.screenshot = args[++i];
  else if (a === "--width") opt.width = Number(args[++i]);
  else if (a === "--height") opt.height = Number(args[++i]);
  else if (!target) target = a;
  else { console.error(`unexpected argument: ${a}`); process.exit(2); }
}
if (!target) { console.error("usage: a11y_browser.mjs TARGET [--json] [--screenshot FILE]"); process.exit(2); }

// Resolve a package from the project first, then this script's folder, then a global install.
function resolveFrom(name) {
  const bases = [path.join(process.cwd(), "x.js"), import.meta.url];
  for (const base of bases) {
    try { return createRequire(base).resolve(name); } catch { /* next */ }
  }
  for (const dir of (process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)) {
    try { return createRequire(path.join(dir, "x.js")).resolve(name); } catch { /* next */ }
  }
  return null;
}

async function loadPlaywright() {
  const where = resolveFrom("playwright");
  try {
    return where ? createRequire(import.meta.url)(where) : await import("playwright");
  } catch {
    return null;
  }
}

const SC_NAMES = {
  "1.1.1": "Non-text Content (A)", "1.3.1": "Info and Relationships (A)", "1.4.3": "Contrast (Minimum) (AA)",
  "1.4.11": "Non-text Contrast (AA)", "2.1.1": "Keyboard (A)", "2.1.2": "No Keyboard Trap (A)",
  "2.4.2": "Page Titled (A)", "2.4.3": "Focus Order (A)", "2.4.4": "Link Purpose (In Context) (A)",
  "2.4.7": "Focus Visible (AA)", "2.5.8": "Target Size (Minimum) (AA)", "3.1.1": "Language of Page (A)",
  "3.3.2": "Labels or Instructions (A)", "4.1.2": "Name, Role, Value (A)",
};
const scFromTags = (tags) => tags.filter((t) => /^wcag\d{3,4}$/.test(t))
  .map((t) => { const d = t.slice(4); return d.length === 3 ? d.split("").join(".") : `${d[0]}.${d[1]}.${d.slice(2)}`; });

const playwright = await loadPlaywright();
if (!playwright) {
  console.error("Playwright is not installed here; run a11y_static.py on the source instead.");
  process.exit(3);
}
let browser;
try {
  browser = await playwright.chromium.launch();
} catch (e) {
  const fallback = "/opt/pw-browsers/chromium";
  try { browser = await playwright.chromium.launch({ executablePath: existsSync(fallback) ? fallback : undefined }); }
  catch { console.error(`Playwright has no browser to launch (${String(e).split("\n")[0]}); use a11y_static.py.`); process.exit(3); }
}

const url = /^[a-z]+:\/\//i.test(target) ? target : pathToFileURL(path.resolve(target)).href;
const page = await browser.newPage({ viewport: { width: opt.width, height: opt.height } });
await page.goto(url, { waitUntil: "load" });
const findings = [];
let mode = "builtin";

const axePath = resolveFrom("axe-core/axe.min.js");
if (axePath) {
  mode = "axe-core";
  await page.addScriptTag({ path: axePath });
  const res = await page.evaluate(() => window.axe.run(document, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
  }));
  for (const v of res.violations) {
    const scs = scFromTags(v.tags);
    for (const n of v.nodes) {
      findings.push({ sc: scs.join(", ") || "-", criterion: scs.map((s) => SC_NAMES[s] || s).join("; "),
        rule: v.id, impact: n.impact || v.impact, target: n.target.join(" "), html: n.html.slice(0, 120),
        message: (n.failureSummary || v.help).replace(/\s+/g, " ").trim() });
    }
  }
} else {
  findings.push(...await page.evaluate(() => {
    const out = [];
    const sel = (el) => {
      if (el.id) return `#${el.id}`;
      const cls = [...el.classList].slice(0, 2).map((c) => `.${c}`).join("");
      return el.tagName.toLowerCase() + cls;
    };
    const visible = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
      return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none"; };
    const name = (el) => {
      if (el.getAttribute("aria-label")?.trim()) return el.getAttribute("aria-label");
      const lb = el.getAttribute("aria-labelledby");
      if (lb) return lb.split(/\s+/).map((id) => document.getElementById(id)?.textContent || "").join(" ").trim();
      if (el.labels && el.labels.length) return [...el.labels].map((l) => l.textContent).join(" ").trim();
      if (el.getAttribute("title")?.trim()) return el.getAttribute("title");
      if (["BUTTON", "A", "SUMMARY"].includes(el.tagName)) {
        const alts = [...el.querySelectorAll("img[alt]")].map((i) => i.alt).join(" ");
        return (el.textContent + " " + alts).trim();
      }
      return "";
    };
    const push = (sc, el, message) => out.push({ sc, criterion: "", rule: "builtin", target: sel(el),
      html: el.outerHTML.slice(0, 120), message });
    for (const el of document.querySelectorAll("input, select, textarea")) {
      const t = (el.getAttribute("type") || "text").toLowerCase();
      if (el.tagName === "INPUT" && ["hidden", "submit", "reset", "button", "image"].includes(t)) continue;
      if (!name(el)) {
        if (el.placeholder) push("3.3.2", el, "only a placeholder names this control; it disappears on input and is not a label");
        else push("4.1.2", el, "form control has no accessible name (also 1.3.1)");
      }
    }
    for (const el of document.querySelectorAll("button, a[href], [role=button]")) {
      if (visible(el) && !name(el)) push("4.1.2", el, `${el.tagName.toLowerCase()} has no accessible name`);
    }
    for (const el of document.querySelectorAll("img:not([alt])")) {
      if (el.getAttribute("role") !== "presentation" && el.getAttribute("aria-hidden") !== "true") push("1.1.1", el, "image has no alt attribute");
    }
    const parse = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null;
      const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
    const lum = (c) => { const f = (x) => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; };
      return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
    const bgOf = (el) => { let layers = [];
      for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; } }
      let bg = [255, 255, 255];
      for (const l of layers.reverse()) bg = bg.map((v, i) => l[i] * l[3] + v * (1 - l[3]));
      return bg; };
    const seen = new Set();
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const el = n.parentElement;
      if (!n.textContent.trim() || !el || seen.has(el) || !visible(el)) continue;
      seen.add(el);
      const s = getComputedStyle(el); const fg = parse(s.color); if (!fg) continue;
      const bg = bgOf(el); const fgs = fg.slice(0, 3).map((v, i) => v * fg[3] + bg[i] * (1 - fg[3]));
      const [a, b] = [lum(fgs), lum(bg)].sort((x, y) => y - x); const ratio = (a + 0.05) / (b + 0.05);
      const px = parseFloat(s.fontSize); const bold = Number(s.fontWeight) >= 700;
      const need = px >= 24 || (px >= 18.66 && bold) ? 3 : 4.5;
      if (ratio < need) push("1.4.3", el, `text "${n.textContent.trim().slice(0, 40)}" is ${ratio.toFixed(2)}:1; needs ${need}:1`);
    }
    // 2.5.8 exceptions: a size the user agent sets (the element measures the same with author
    // styles reverted), inline links, and the spacing rule (a 24px circle on the target's centre
    // touches no other target).
    const targets = [...document.querySelectorAll("button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button]")].filter(visible);
    const uaSized = (el) => {
      if (!["INPUT", "BUTTON", "SELECT", "TEXTAREA"].includes(el.tagName)) return false;
      const twin = document.createElement(el.tagName);
      if (el.type) twin.setAttribute("type", el.getAttribute("type") || "");
      if (el.tagName === "BUTTON" || el.tagName === "SELECT") twin.innerHTML = el.innerHTML;
      twin.style.all = "revert";
      el.parentElement.appendChild(twin);
      const a = el.getBoundingClientRect(), b = twin.getBoundingClientRect();
      twin.remove();
      return Math.abs(a.width - b.width) < 1 && Math.abs(a.height - b.height) < 1;
    };
    const centre = (r) => [r.left + r.width / 2, r.top + r.height / 2];
    const dist = ([x, y], r) => Math.hypot(Math.max(r.left - x, 0, x - r.right), Math.max(r.top - y, 0, y - r.bottom));
    for (const el of targets) {
      const r = el.getBoundingClientRect();
      if (r.width >= 24 && r.height >= 24) continue;
      if (getComputedStyle(el).display === "inline" || uaSized(el)) continue;
      const c = centre(r);
      const crowded = targets.some((o) => o !== el && dist(c, o.getBoundingClientRect()) < 12);
      if (crowded) push("2.5.8", el, `target is ${Math.round(r.width)}x${Math.round(r.height)} CSS px with another target within 12px of its centre; needs 24x24 or 24px spacing`);
    }
    return out;
  }));
  for (const f of findings) f.criterion = SC_NAMES[f.sc] || "";
}

// Keyboard walk: axe cannot test 2.1.2 or real focus visibility.
const tabbable = await page.evaluate(() => {
  const q = "a[href], button:not([disabled]), input:not([disabled]):not([type=hidden]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex]";
  const radios = new Set();  // a radio group is one tab stop
  return [...document.querySelectorAll(q)].filter((el) => {
    const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    if (el.type === "radio" && el.name) { if (radios.has(el.name)) return false; radios.add(el.name); }
    return el.tabIndex >= 0 && r.width > 0 && r.height > 0 && s.visibility !== "hidden" && !el.closest("[hidden],[inert]");
  }).length;
});
const describeFocus = () => page.evaluate(() => {
  const el = document.activeElement;
  if (!el || el === document.body) return null;
  const s = getComputedStyle(el);
  const id = el.id ? `#${el.id}` : el.tagName.toLowerCase() + [...el.classList].slice(0, 2).map((c) => `.${c}`).join("");
  const ring = s.outlineStyle !== "none" && parseFloat(s.outlineWidth) > 0;
  if (!el.dataset.a11yWalk) el.dataset.a11yWalk = String(document.querySelectorAll("[data-a11y-walk]").length + 1);
  return { id, key: el.dataset.a11yWalk, visibleFocus: ring || s.boxShadow !== "none" };
});
const order = [];
await page.evaluate(() => { document.activeElement?.blur?.(); window.scrollTo(0, 0); });
await page.mouse.click(1, 1).catch(() => {});
for (let i = 0; i < tabbable * 2 + 4; i++) {
  await page.keyboard.press("Tab");
  order.push(await describeFocus());
}
// A page without a trap passes focus back to the browser (activeElement is body) and wraps, so the
// last tabbable+1 presses visit every stop. A trap keeps cycling a smaller set and never lets go.
const tailRaw = order.slice(-(tabbable + 1));
const tail = tailRaw.filter(Boolean);
const cycleKeys = [...new Set(tail.map((f) => f.key))];
const cycle = [...new Set(tail.map((f) => f.id))];
const outside = tabbable - cycleKeys.length;
if (tabbable > 1 && tail.length === tailRaw.length && cycleKeys.length > 0 && outside > 0) {
  await page.keyboard.press("Escape");
  await page.keyboard.press("Tab");
  const after = await describeFocus();
  const freed = after && !cycleKeys.includes(after.key);
  if (!freed) {
    findings.push({ sc: "2.1.2", criterion: SC_NAMES["2.1.2"], rule: "tab-walk", target: cycle.join(", "),
      html: "", message: `once focus reaches ${cycle.join(", ")}, Tab cycles there and never returns to the other ${outside} of ${tabbable} tab stops; Escape does not free it` });
  }
}
for (const f of order.filter(Boolean)) {
  if (!f.visibleFocus && !findings.some((x) => x.sc === "2.4.7" && x.target === f.id)) {
    findings.push({ sc: "2.4.7", criterion: SC_NAMES["2.4.7"], rule: "tab-walk", target: f.id, html: "",
      message: "keyboard focus shows no outline or box-shadow" });
  }
}

if (opt.screenshot) await page.screenshot({ path: opt.screenshot, fullPage: true });
await browser.close();

const tabOrder = order.filter(Boolean).map((f) => f.id);
if (opt.json) {
  console.log(JSON.stringify({ mode, url, tabbable, tabOrder, screenshot: opt.screenshot, findings }, null, 1));
} else {
  console.log(`mode: ${mode} + tab walk (${findings.length} finding(s)) on ${url}`);
  console.log(`tab order: ${tabOrder.slice(0, tabbable + 2).join(" > ") || "(nothing focusable)"}`);
  if (findings.length) {
    console.log("\n| SC | Criterion | Target | Rule | Finding |\n|---|---|---|---|---|");
    for (const f of findings) console.log(`| ${f.sc} | ${f.criterion} | \`${f.target}\` | ${f.rule} | ${f.message.replace(/\|/g, "/")} |`);
  }
  if (opt.screenshot) console.log(`\nscreenshot: ${opt.screenshot}`);
}
