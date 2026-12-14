#!/usr/bin/env python3
"""Checks for the Kiln Ticket support site. Run after build.py.

  python3 check.py                       # files only: HTML, money, PDFs, sitemap
  python3 check.py --base URL            # also follow every link on a running server
  python3 check.py --base URL --widths   # also measure page width at 320 and 390 px (headless Chrome)

Serve the folder *above* this repository so the paths match GitHub Pages, for example:
  python3 -m http.server 8740 --directory <parent folder>
  python3 check.py --base http://127.0.0.1:8740/kilnticket-support/ --widths

Exit status 1 when a check fails.
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

from build import SITE, TEMPLATES, APP_STORE

HERE = os.path.dirname(os.path.abspath(__file__))
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
# Money in any served file: currency signs and codes, and the words for money amounts.
MONEY_RAW = re.compile(r"[$€£¥₹]|\b(?:USD|EUR|GBP|CAD|AUD)\b|\bpric(?:e|es|ed|ing)\b|\bdollars?\b|\bcents?\b", re.I)
# Money in visible text and PDF text: numbers with two decimals, or a number next to a currency word.
MONEY_TEXT = re.compile(r"\b\d+[.,]\d{2}\b|\b\d+\s*(?:bucks|usd|eur|gbp)\b", re.I)
FAILS = []


def fail(message):
    FAILS.append(message)
    print("FAIL", message)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errors, self.links, self.text = [], [], [], []
        self.meta, self.titles, self.h1, self.canonical, self.lang = {}, [], 0, None, None
        self.in_title = self.in_style = False
        self.img_without_alt = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag not in VOID:
            self.stack.append(tag)
        if tag == "title":
            self.in_title = True
        if tag == "style":
            self.in_style = True
        if tag == "h1":
            self.h1 += 1
        if tag == "meta" and a.get("name"):
            self.meta[a["name"]] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "img" and not a.get("alt"):
            self.img_without_alt += 1
        for key in ("href", "src"):
            if a.get(key) and not (tag == "link" and a.get("rel") == "canonical"):
                self.links.append(a[key])
        for key in ("alt", "content", "aria-label", "title"):
            if a.get(key):
                self.text.append(a[key])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "style":
            self.in_style = False
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}> (open: {'/'.join(self.stack[-3:])})")
            if tag in self.stack:
                while self.stack and self.stack.pop() != tag:
                    pass
            return
        self.stack.pop()

    def handle_data(self, data):
        if self.in_title:
            self.titles.append(data)
        if not self.in_style:
            self.text.append(data)


def html_files():
    found = []
    for folder, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        found += [os.path.relpath(os.path.join(folder, f), HERE) for f in files if f.endswith(".html")]
    return sorted(found)


def served_files():
    found = []
    for folder, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if d != ".git" and d != "__pycache__"]
        found += [os.path.relpath(os.path.join(folder, f), HERE) for f in files if f != ".DS_Store"]
    return sorted(found)


def expected_canonical(rel):
    if rel == "index.html":
        return SITE
    folder = os.path.dirname(rel)
    return SITE + folder + "/"  # print.html points at its guide page


def check_html():
    pages = {}
    for rel in html_files():
        p = Page()
        with open(os.path.join(HERE, rel), encoding="utf-8") as handle:
            p.feed(handle.read())
        p.close()
        pages[rel] = p
        if p.errors or p.stack:
            fail(f"{rel}: markup {p.errors[:3]} unclosed={p.stack}")
        if p.h1 != 1 and not rel.endswith("print.html"):
            fail(f"{rel}: {p.h1} h1 elements")
        if not p.lang:
            fail(f"{rel}: no lang")
        if p.img_without_alt:
            fail(f"{rel}: {p.img_without_alt} images without alt")
        if p.canonical != expected_canonical(rel):
            fail(f"{rel}: canonical {p.canonical!r}")
        if not p.meta.get("description"):
            fail(f"{rel}: no meta description")
        if any(re.search(r"^https?://", l) and not (l.startswith(APP_STORE) or "github.com/daria-kopaliani/kilnticket-support" in l)
               for l in p.links):
            fail(f"{rel}: unexpected external link or resource")
        if re.search(r"<script", open(os.path.join(HERE, rel), encoding="utf-8").read(), re.I):
            fail(f"{rel}: script element")
    titles = ["".join(p.titles).strip() for p in pages.values()]
    descriptions = [p.meta.get("description") for p in pages.values()]
    if len(set(titles)) != len(titles):
        fail("titles are not unique")
    if len(set(descriptions)) != len(descriptions):
        fail("descriptions are not unique")
    for t in TEMPLATES:
        guide = pages[t["slug"] + "/index.html"]
        ctas = [l for l in guide.links if l.startswith("https://apps.apple.com/")]
        if ctas != [APP_STORE]:
            fail(f'{t["slug"]}: App Store links {ctas}')
    print(f"html: {len(pages)} pages parsed; {len(set(titles))} unique titles; "
          f"{len(set(descriptions))} unique descriptions")
    return pages


def check_money(pages):
    hits = 0
    files = served_files()
    for rel in files:
        path = os.path.join(HERE, rel)
        if rel.endswith((".pdf", ".png")) or rel == "check.py":  # check.py holds the patterns themselves
            continue
        with open(path, encoding="utf-8") as handle:
            for n, line in enumerate(handle, 1):
                for m in MONEY_RAW.finditer(line):
                    hits += 1
                    fail(f"money: {rel}:{n}: {m.group(0)!r}")
    for rel, p in pages.items():
        for m in MONEY_TEXT.finditer(" ".join(p.text)):
            hits += 1
            fail(f"money: {rel} text: {m.group(0)!r}")
    pdf_words = 0
    for t in TEMPLATES:
        pdf = os.path.join(HERE, t["slug"], t["slug"] + ".pdf")
        text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
        pdf_words += len(text.split())
        for m in list(MONEY_RAW.finditer(text)) + list(MONEY_TEXT.finditer(text)):
            hits += 1
            fail(f"money: {t['slug']}.pdf: {m.group(0)!r}")
    print(f"money: {len(files) - 1} served files (check.py skipped: it holds the patterns), "
          f"{len(pages)} pages of visible text, {pdf_words} PDF words; {hits} hits")


def check_pdfs():
    margin = 36.0  # 0.5 in
    slack = 1.0  # font ascent boxes and anti-aliased line edges can reach 1 pt past the content box
    for t in TEMPLATES:
        pdf = os.path.join(HERE, t["slug"], t["slug"] + ".pdf")
        info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
        pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
        size = re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", info)
        if pages != t["pages"] or (float(size.group(1)), float(size.group(2))) != (612.0, 792.0):
            fail(f"{t['slug']}.pdf: {pages} pages, size {size.groups()}")
        bbox = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, text=True, check=True).stdout
        words = [tuple(float(v) for v in w) for w in re.findall(
            r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)"', bbox)]
        if not words:
            fail(f"{t['slug']}.pdf: no text")
            continue
        text_box = (min(w[0] for w in words), min(w[1] for w in words), max(w[2] for w in words), max(w[3] for w in words))
        ink = ink_box(pdf)
        for name, box in (("text", text_box), ("ink", ink)):
            if (box[0] < margin - slack or box[1] < margin - slack
                    or box[2] > 612 - margin + slack or box[3] > 792 - margin + slack):
                fail(f"{t['slug']}.pdf: {name} outside the 0.5 in margins: {box}")
        print(f"pdf: {t['slug']}.pdf {pages} page(s) 612x792 pt; {len(words)} words; "
              f"text box {tuple(round(v, 1) for v in text_box)}; ink box {tuple(round(v, 1) for v in ink)} "
              f"(content box 36-576 x 36-756 pt, slack 1 pt)")


def ink_box(pdf, dpi=144):
    """Box of every non-white pixel on every page, in points."""
    folder = tempfile.mkdtemp(prefix="kiln-ink-")
    try:
        subprocess.run(["pdftoppm", "-gray", "-r", str(dpi), pdf, os.path.join(folder, "p")], check=True)
        box = [10 ** 6, 10 ** 6, 0, 0]
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), "rb") as handle:
                data = handle.read()
            header = re.match(rb"P5\s+(\d+)\s+(\d+)\s+(\d+)\s", data)
            width, height = int(header.group(1)), int(header.group(2))
            pixels = data[header.end():]
            for y in range(height):
                row = pixels[y * width:(y + 1) * width]
                dark = [x for x, v in enumerate(row) if v < 250]
                if dark:
                    box = [min(box[0], dark[0]), min(box[1], y), max(box[2], dark[-1] + 1), max(box[3], y + 1)]
        return tuple(v * 72 / dpi for v in box)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_sitemap():
    with open(os.path.join(HERE, "sitemap.xml"), encoding="utf-8") as handle:
        locs = re.findall(r"<loc>([^<]+)</loc>", handle.read())
    for loc in locs:
        rel = loc[len(SITE):]
        if not loc.startswith(SITE) or not os.path.isfile(os.path.join(HERE, rel, "index.html")):
            fail(f"sitemap: {loc}")
    with open(os.path.join(HERE, "robots.txt"), encoding="utf-8") as handle:
        if SITE + "sitemap.xml" not in handle.read():
            fail("robots.txt: no sitemap line")
    print(f"sitemap: {len(locs)} URLs, each with a page")


def check_links(base, pages):
    """Fetch every internal link and resource from a running server."""
    queue = [base]
    seen, ok, external = set(), 0, set()
    while queue:
        url = queue.pop()
        if url in seen:
            continue
        seen.add(url)
        try:
            with urllib.request.urlopen(url, timeout=20) as response:
                body = response.read()
                kind = response.headers.get("Content-Type", "")
        except urllib.error.URLError as error:
            fail(f"link: {url}: {error}")
            continue
        ok += 1
        if "html" not in kind:
            continue
        p = Page()
        p.feed(body.decode("utf-8"))
        for link in p.links:
            target = urllib.parse.urljoin(url, link).split("#")[0]
            if target.startswith(SITE):
                target = base + target[len(SITE):]
            if target.startswith(base):
                queue.append(target)
            else:
                external.add(target)
    for path in [base + "sitemap.xml", base + "robots.txt"]:
        try:
            urllib.request.urlopen(path, timeout=20).read()
            ok += 1
        except urllib.error.URLError as error:
            fail(f"link: {path}: {error}")
    print(f"links: {len(seen)} internal URLs fetched, {ok} returned 200 (with sitemap and robots); "
          f"external: {sorted(external)}")
    return sorted(u for u in seen if u.endswith("/") or u.endswith(".html"))


def check_widths(base, urls):
    chrome = next((c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                               shutil.which("google-chrome") or "", shutil.which("chromium") or "") if c and os.path.exists(c)), None)
    if not chrome:
        fail("widths: no Chrome")
        return
    folder = tempfile.mkdtemp(prefix="kiln-width-")
    try:
        for width in (320, 390):
            for url in urls:
                with urllib.request.urlopen(url, timeout=20) as response:
                    source = response.read().decode("utf-8")
                # Headless Chrome keeps windows at least 500 px wide, so the page goes into an
                # iframe of the exact width. srcdoc keeps the frame same-origin with the probe.
                source = source.replace("<head>", f'<head><base href="{url}">', 1)
                probe = (f'<!doctype html><body style="margin:0"><iframe width="{width}" height="900" '
                         f'style="border:0" srcdoc="{html.escape(source, quote=True)}"></iframe><script>'
                         "addEventListener('load',function(){var f=document.querySelector('iframe');"
                         "document.body.setAttribute('data-w',f.contentDocument.documentElement.scrollWidth"
                         "+'/'+f.contentWindow.innerWidth)})</script></body>")
                page = os.path.join(folder, "probe.html")
                with open(page, "w", encoding="utf-8") as handle:
                    handle.write(probe)
                dom = subprocess.run([chrome, "--headless", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                                      f"--user-data-dir={folder}/profile", "--window-size=800,1000",
                                      "--virtual-time-budget=5000", "--dump-dom", "file://" + page],
                                     capture_output=True, text=True, timeout=60).stdout
                m = re.search(r'data-w="(\d+)/(\d+)"', dom)
                if not m:
                    fail(f"widths: no result for {url} at {width}")
                    continue
                scroll, inner = int(m.group(1)), int(m.group(2))
                status = "ok" if scroll <= inner else "OVERFLOW"
                if scroll > inner:
                    fail(f"widths: {url} at {width}px: scrollWidth {scroll} > {inner}")
                print(f"width {width}: {url[len(base) - 1:]} scrollWidth {scroll} innerWidth {inner} {status}")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", help="URL of this folder on a running local server, ending with /")
    ap.add_argument("--widths", action="store_true", help="measure page width at 320 and 390 px")
    a = ap.parse_args()
    pages = check_html()
    check_money(pages)
    check_pdfs()
    check_sitemap()
    if a.base:
        urls = check_links(a.base, pages)
        if a.widths:
            check_widths(a.base, urls)
    print(f"\n{len(FAILS)} failure(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
