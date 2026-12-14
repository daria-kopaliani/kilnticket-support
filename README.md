# Kiln Ticket support site

Support page, privacy policy and free printable kiln firing templates for the Kiln Ticket iPhone app.
GitHub Pages serves this repository from `main`, folder `/`: https://daria-kopaliani.github.io/kilnticket-support/

## Build

```sh
python3 build.py            # pages, sitemap.xml, robots.txt, then the PDFs and preview images
python3 build.py --no-pdf   # pages only
```

`build.py` owns every HTML page. Change the text there and run it again; do not edit the HTML files.
A second run gives no diff. The PDFs need Google Chrome or Chromium and `pdftoppm` (poppler).
The PDF bytes stay the same for the same Chrome version.

| Source | Output |
|---|---|
| `build.py` | `index.html`, `privacy/index.html`, `<template>/index.html`, `<template>/print.html`, `sitemap.xml`, `robots.txt`, `.nojekyll` |
| `make_pdfs.py` | `<template>/<template>.pdf` (US Letter, printed from `print.html`) and `<template>/preview.png` |

Templates:

- `kiln-firing-log-template/`: load record and running log (2 pages)
- `pottery-firing-services-order-form/`: firing order with a claim slip (1 page)
- `pottery-firing-fees/`: fee sheet and fee record (2 pages)

## Checks

```sh
python3 check.py
python3 -m http.server 8740 --directory ..   # in a second terminal
python3 check.py --base http://127.0.0.1:8740/kilnticket-support/ --widths
```

`check.py` parses every page, follows every internal link, searches all served files and the PDF text
for money amounts, checks the PDF page count, page size and 0.5 in margins, and measures each page
at 320 and 390 px.

## Rules

- No money amounts anywhere, not even as examples. Amount fields on the templates stay blank.
- Describe only what the app really does.
- No analytics, no cookies, no external scripts or fonts.
