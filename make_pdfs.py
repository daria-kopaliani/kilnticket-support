#!/usr/bin/env python3
"""Turn each template's print page into a US Letter PDF and a preview image.

Input:  <slug>/print.html   (written by build.py; @page sets US Letter and the margins)
Output: <slug>/<slug>.pdf   (headless Chrome, print media)
        <slug>/preview.png  (page 1, drawn by pdftoppm, shown on the guide page)

Chrome writes the current time into the PDF Info dictionary. This script replaces
those 14 digits with STAMP, which has the same length, so no byte offset moves.
The result: the same Chrome version gives the same PDF bytes on every run.

Requirements: Google Chrome or Chromium, and pdftoppm from poppler.
Set KILN_CHROME=/path/to/browser to select a browser.

Usage: python3 make_pdfs.py [slug ...]   (no slug: all templates in build.py)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STAMP = b"20261214000000"  # yyyymmddHHMMSS, the same length as the value Chrome writes
PREVIEW_PX = 640
BROWSERS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome-stable",
    "google-chrome",
    "chromium",
    "chromium-browser",
)


def browser():
    for name in (os.environ.get("KILN_CHROME"),) + BROWSERS:
        if not name:
            continue
        if os.path.isfile(name):
            return name
        found = shutil.which(name)
        if found:
            return found
    sys.exit("make_pdfs.py: no Chrome or Chromium found. Set KILN_CHROME.")


def to_pdf(chrome, html_file, pdf_file):
    profile = tempfile.mkdtemp(prefix="kiln-pdf-")  # a throwaway profile, never a real one
    command = [
        chrome,
        "--headless",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--hide-scrollbars",
        "--user-data-dir=" + profile,
        "--no-pdf-header-footer",
        "--print-to-pdf=" + pdf_file,
        "file://" + html_file,
    ]
    try:
        subprocess.run(command, check=True, timeout=180,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    with open(pdf_file, "rb") as handle:
        data = handle.read()
    data, count = re.subn(rb"(/(?:CreationDate|ModDate) ?\(D:)\d{14}",
                          lambda m: m.group(1) + STAMP, data)
    if count == 0:
        print(f"make_pdfs.py: warning: no PDF dates found in {pdf_file}")
    with open(pdf_file, "wb") as handle:
        handle.write(data)


def to_png(pdf_file, png_file):
    if not shutil.which("pdftoppm"):
        print("make_pdfs.py: pdftoppm not found; preview.png is unchanged")
        return
    subprocess.run(["pdftoppm", "-png", "-f", "1", "-l", "1", "-singlefile",
                    "-scale-to-x", str(PREVIEW_PX), "-scale-to-y", "-1",
                    pdf_file, png_file[:-len(".png")]], check=True)


def main(slugs=None):
    if not slugs:
        slugs = sys.argv[1:]
    if not slugs:
        from build import TEMPLATES
        slugs = [t["slug"] for t in TEMPLATES]
    chrome = browser()
    for slug in slugs:
        folder = os.path.join(HERE, slug)
        pdf_file = os.path.join(folder, slug + ".pdf")
        to_pdf(chrome, os.path.join(folder, "print.html"), pdf_file)
        to_png(pdf_file, os.path.join(folder, "preview.png"))
        print(f"make_pdfs.py: {slug}/{slug}.pdf ({os.path.getsize(pdf_file)} bytes) and {slug}/preview.png")


if __name__ == "__main__":
    main()
