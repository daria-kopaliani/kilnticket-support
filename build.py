#!/usr/bin/env python3
"""Generator for the Kiln Ticket support site (GitHub Pages, branch main, folder /).

Writes:
  index.html, privacy/index.html          support and privacy pages
  <slug>/index.html                       guide page for each printable template
  <slug>/print.html                       print-only version of the template
  sitemap.xml, robots.txt, .nojekyll
Then runs make_pdfs.py, which writes <slug>/<slug>.pdf and <slug>/preview.png.

Usage:
  python3 build.py           # pages, then PDFs and previews
  python3 build.py --no-pdf  # pages only

The output does not depend on the clock: a second run gives no diff.
Rules: no money amounts anywhere (amount fields stay blank), no analytics,
no cookies, no external scripts or fonts.
"""
import html
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://daria-kopaliani.github.io/kilnticket-support/"
SITE_SHORT = "daria-kopaliani.github.io/kilnticket-support"
APP_STORE = "https://apps.apple.com/us/app/kiln-ticket-firing-orders/id6838688754"
PREVIEW_W, PREVIEW_H = 640, 829  # pdftoppm size of a US Letter page at 640 px wide

# Last real change of each page, for sitemap.xml. Change a date only when the page changes.
LASTMOD = {
    "": "2026-12-14",
    "privacy/": "2026-11-24",
}


def esc(text):
    return html.escape(text, quote=True)


def write(rel, text):
    path = os.path.join(HERE, rel)
    os.makedirs(os.path.dirname(path) or HERE, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


# ---------------------------------------------------------------- site pages

SITE_CSS = """
:root{color-scheme:light dark;--bg:#f5f2ec;--ink:#17392f;--soft:#45594f;--link:#953f24;--rule:#b9c3b9;--card:#fffdf8}
@media (prefers-color-scheme:dark){:root{--bg:#121715;--ink:#e9e5dc;--soft:#b0bab3;--link:#f2a47c;--rule:#3d4d45;--card:#1a221e}}
*{box-sizing:border-box}
html{background:var(--bg);color:var(--ink);font:18px/1.65 system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-text-size-adjust:100%}
body{max-width:38rem;margin:8vh auto;padding:0 1.25rem}
a{color:var(--link)}
a:focus-visible{outline:3px solid var(--link);outline-offset:2px}
h1,h2,h3{font-family:Georgia,"Times New Roman",serif;line-height:1.15;font-weight:600}
h1{font-size:clamp(2.1rem,9vw,3rem);margin:.4em 0 .5em;overflow-wrap:break-word}
h2{font-size:1.55rem;margin:1.8em 0 .5em}
h3{font-size:1.2rem;margin:1.4em 0 .4em}
header,footer{border-bottom:1px solid var(--rule);padding:1rem 0}
footer{border-top:1px solid var(--rule);border-bottom:none;margin-top:3rem;color:var(--soft)}
footer a{color:inherit}
li{margin:.7em 0}
.brand{font-weight:700;color:inherit;text-decoration:none}
.skip{position:absolute;left:-999px}
.skip:focus{left:1rem;top:1rem;background:var(--card);padding:.4rem .8rem}
.crumb{font-size:.9rem;color:var(--soft);margin:1.5rem 0 0}
.lede{font-size:1.1rem}
figure{margin:1.5rem 0}
figure img{display:block;width:100%;height:auto;background:#fff;border:1px solid var(--rule);border-radius:6px}
figcaption{font-size:.9rem;color:var(--soft);margin-top:.4rem}
.get{display:flex;flex-wrap:wrap;gap:.6rem 1.2rem;align-items:center;margin:1.2rem 0}
.button{display:inline-block;background:var(--link);color:var(--bg);font-weight:600;text-decoration:none;padding:.55rem 1.1rem;border-radius:999px}
.cta{background:var(--card);border:2px solid var(--link);border-radius:14px;padding:.4rem 1.25rem 1rem;margin:2.5rem 0}
.cta h2{margin-top:.8em}
.cards{list-style:none;padding:0}
.cards li{border-top:1px solid var(--rule);padding-top:.7em}
.cards a{font-weight:600}
""".strip()


def page(path, title, description, body, og_image=None):
    """A complete site page. path is relative to the site root, for example 'privacy/'."""
    depth = path.count("/")
    root = "../" * depth if depth else "./"
    url = SITE + path
    image = f'\n<meta property="og:image" content="{esc(SITE + og_image)}">' if og_image else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(url)}">{image}
<meta name="color-scheme" content="light dark">
<style>
{SITE_CSS}
</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header><a class="brand" href="{root}">Kiln Ticket</a></header>
<main id="main">
{body.strip()}
</main>
<footer>Daria Kopaliani · <a href="{root}">Support</a> · <a href="{root}privacy/">Privacy</a></footer>
</body>
</html>
"""


def home():
    cards = "\n".join(
        f'<li><a href="{t["slug"]}/">{esc(t["h1"])}</a>: {esc(t["card"])}</li>' for t in TEMPLATES)
    body = f"""
<h1>Studio support</h1>
<p>Kiln Ticket tracks pottery from drop-off to pickup on iPhone.</p>
<h2>Using your firing desk</h2>
<ol>
<li>Set your usual firing fee in Studio. Each new ticket starts with that rate.</li>
<li>Open Tickets and select New firing order. Add the maker and a name for each piece.</li>
<li>Build a load from waiting pieces. When you unload the kiln, record the pickup shelf.</li>
<li>Open the ticket to share a pickup message. Record payment and collection separately.</li>
</ol>
<h2>Purchases and backups</h2>
<p>The first three orders are free. A single purchase unlocks unlimited orders. To restore a purchase, use the same Apple Account and select Studio → Studio purchase → Restore purchases.</p>
<p>Use Studio → Export studio backup to save tickets and photos. Restoring a backup replaces your current studio records.</p>
<h2>Free printable templates</h2>
<p>Paper forms for kiln owners who fire work for other makers. Each template has a short guide, a print version and a US Letter PDF.</p>
<ul class="cards">
{cards}
</ul>
<h2>Contact support</h2>
<p><a href="https://github.com/daria-kopaliani/kilnticket-support/issues/new">Send a support request</a> with your iOS version and the steps that caused the problem. Support requests on GitHub are public. Omit customer names, photographs and backup files.</p>
"""
    return page("", "Studio support · Kiln Ticket",
                "Help for Kiln Ticket, the iPhone app for pottery firing orders: setup, purchases, "
                "backups, support, and free printable kiln firing templates.", body)


def privacy():
    body = """
<h1>Privacy</h1>
<p>Kiln Ticket stores customer names, contact details, photographs and firing records on your device. The developer does not receive these records. The app contains no advertising or analytics tools.</p>
<h2>Photos and messages</h2>
<p>The app uses the camera only when you choose to take a picture. You can also select a photo with the system photo picker. You choose the destination for every pickup message and exported backup.</p>
<h2>Purchases and storage</h2>
<p>Apple processes purchases and supplies purchase status to the app. Apple device backups may include studio records, depending on your device settings. Exported files remain wherever you save them. To remove local studio data, delete the app. Delete exported backups separately.</p>
<h2>Questions</h2>
<p><a href="https://github.com/daria-kopaliani/kilnticket-support/issues/new">Contact Daria Kopaliani through support</a>. Please omit private studio records.</p>
"""
    return page("privacy/", "Privacy · Kiln Ticket",
                "Privacy policy for Kiln Ticket. Studio records and photos stay on your device. "
                "No advertising or analytics.", body)


# ---------------------------------------------------------------- printable sheets
# Each sheet is one US Letter page: 7.5 x 10 in inside 0.5 in margins.

SHEET_CSS = """
@page{size:letter;margin:.5in}
.sheet{width:7.5in;height:10in;display:flex;flex-direction:column;background:#fff;color:#000;
 font:9.5pt/1.3 "Helvetica Neue",Helvetica,Arial,sans-serif;print-color-adjust:exact;-webkit-print-color-adjust:exact}
.sheet h2{font:700 19pt/1.1 Georgia,"Times New Roman",serif;margin:0}
.sheet .top{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2pt solid #000;padding-bottom:5pt;margin-bottom:9pt}
.sheet .tag{font-size:8pt;letter-spacing:.06em;text-transform:uppercase}
.sheet .grid{display:grid;gap:7pt 14pt;margin-bottom:9pt}
.sheet .f{display:flex;align-items:flex-end;gap:5pt;min-height:19pt}
.sheet .f b{font-weight:600;font-size:7.5pt;letter-spacing:.05em;text-transform:uppercase;white-space:nowrap}
.sheet .f i{flex:1;border-bottom:.75pt solid #000;height:14pt}
.sheet .opts{display:flex;flex-wrap:wrap;gap:3pt 12pt;align-items:center;min-height:19pt}
.sheet .opts b{font-weight:600;font-size:7.5pt;letter-spacing:.05em;text-transform:uppercase}
.sheet .opts .w{display:inline-block;width:1.6in;height:11pt;border-bottom:.75pt solid #000;margin-left:4pt;vertical-align:-2pt}
.sheet .box{display:inline-block;width:8.5pt;height:8.5pt;border:.75pt solid #000;vertical-align:-1pt;margin-right:3pt}
.sheet h3{font:600 8pt/1.2 "Helvetica Neue",Helvetica,Arial,sans-serif;letter-spacing:.07em;text-transform:uppercase;margin:8pt 0 3pt}
.sheet table{width:100%;border-collapse:collapse;table-layout:fixed;margin-bottom:8pt}
.sheet caption{text-align:left;font:600 8pt/1.2 "Helvetica Neue",Helvetica,Arial,sans-serif;letter-spacing:.07em;text-transform:uppercase;padding:4pt 0 3pt}
.sheet th{font-weight:600;font-size:7pt;letter-spacing:.04em;text-transform:uppercase;text-align:left;vertical-align:bottom;border-bottom:1.2pt solid #000;padding:2pt 3pt}
.sheet td{border-bottom:.5pt solid #666;border-left:.5pt solid #bbb;height:var(--row,.3in);padding:0 3pt}
.sheet td:first-child{border-left:none}
.sheet tbody th{font-size:8.5pt;font-weight:600;text-align:left;vertical-align:middle;border-bottom:.5pt solid #666;padding:0 3pt}
.sheet .fees td,.sheet .fees tbody th{height:.5in}
.sheet td.n{font-size:7.5pt;color:#555;text-align:center}
.sheet td.c{text-align:center}
.sheet .note{border:.75pt solid #000;padding:4pt 6pt;flex:1;min-height:.6in;margin-bottom:9pt}
.sheet .note b{font-weight:600;font-size:7.5pt;letter-spacing:.05em;text-transform:uppercase}
.sheet .cut{border-top:1pt dashed #000;margin:12pt 0 9pt;text-align:center;font-size:7.5pt;line-height:0}
.sheet .cut span{background:#fff;padding:0 6pt}
.sheet .slip{border:1.2pt solid #000;padding:8pt 10pt}
.sheet .foot{margin-top:auto;padding-top:6pt;border-top:.5pt solid #000;display:flex;justify-content:space-between;font-size:7pt;color:#333}
""".strip()

PRINT_CSS = """
:root{color-scheme:light dark;--bg:#e4e0d8;--ink:#17392f;--link:#953f24;--bar:#f5f2ec}
@media (prefers-color-scheme:dark){:root{--bg:#0d1110;--ink:#e9e5dc;--link:#f2a47c;--bar:#1a221e}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
.bar{background:var(--bar);padding:.9rem 1.25rem;border-bottom:1px solid rgba(127,127,127,.4)}
.bar p{margin:.2rem 0;max-width:46rem}
.bar a{color:var(--link)}
.paper{overflow-x:auto;padding:1.25rem}
.sheet{margin:0 auto 1.25rem;padding:.5in;width:8.5in;height:11in;box-shadow:0 1px 6px rgba(0,0,0,.35)}
@media print{
 body{background:#fff}
 .bar{display:none}
 .paper{padding:0;overflow:visible}
 .sheet{margin:0;padding:0;width:7.5in;height:10in;box-shadow:none;break-after:page}
 .sheet:last-child{break-after:auto}
}
""".strip()


def field(label):
    return f'<div class="f"><b>{esc(label)}</b><i></i></div>'


def options(label, choices):
    """Check boxes in a row. A choice that ends with ':' gets a line to write on."""
    boxes = "".join(f'<span><span class="box"></span>{esc(c)}' + ('<i class="w"></i>' if c.endswith(":") else "")
                    + "</span>" for c in choices)
    return f'<div class="opts"><b>{esc(label)}</b>{boxes}</div>'


def note(label):
    """A box for free notes. It grows to fill the free space on the sheet."""
    return f'<div class="note"><b>{esc(label)}</b></div>'


def grid(cols, cells):
    return f'<div class="grid" style="grid-template-columns:{cols}">' + "".join(cells) + "</div>"


def table(caption, columns, rows, numbered=True, row_height=None, centered=()):
    """columns: list of (heading, width). Blank rows for writing by hand."""
    cols = "".join(f'<col style="width:{w}">' for _, w in columns)
    heads = "".join(f'<th scope="col">{esc(h)}</th>' for h, _ in columns)
    body = []
    for r in range(1, rows + 1):
        cells = []
        for i, (h, _) in enumerate(columns):
            if numbered and i == 0:
                cells.append(f'<td class="n">{r}</td>')
            elif i in centered:
                cells.append('<td class="c"><span class="box"></span></td>')
            else:
                cells.append("<td></td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    style = f' style="--row:{row_height}"' if row_height else ""
    return (f'<table{style}><caption>{esc(caption)}</caption><colgroup>{cols}</colgroup>'
            f'<thead><tr>{heads}</tr></thead><tbody>' + "".join(body) + "</tbody></table>")


def sheet(label, title, tag, inner, page_no, pages):
    return f"""<section class="sheet" aria-label="{esc(label)}">
<div class="top"><h2>{esc(title)}</h2><span class="tag">{esc(tag)}</span></div>
{inner}
<div class="foot"><span>{esc(title)} · page {page_no} of {pages}</span><span>Free template from Kiln Ticket · {SITE_SHORT}</span></div>
</section>"""


def fee_table(firings):
    """Rows are firing types, columns are the four fee bases. Every amount cell stays blank."""
    bases = ["Per piece", "Per kg", "Per cubic inch", "Flat order fee"]
    heads = '<th scope="col">Firing</th>' + "".join(f'<th scope="col">{esc(b)}</th>' for b in bases)
    rows = "".join(f'<tr><th scope="row">{esc(f)}</th>' + "<td></td>" * len(bases) + "</tr>" for f in firings)
    return ('<table class="fees"><caption>Firing fees</caption><colgroup><col style="width:24%">'
            + '<col style="width:19%">' * len(bases) + f"</colgroup><thead><tr>{heads}</tr></thead>"
            f"<tbody>{rows}</tbody></table>")


def firing_log_sheets():
    p1 = "".join([
        grid("1.4fr 1fr 1fr", [field("Load name"), field("Kiln"), field("Loaded by")]),
        grid("1fr", [options("Firing", ["Bisque", "Glaze", "Other:"])]),
        grid("1fr 1fr 1fr", [field("Target cone"), field("Date loaded"), field("Start time")]),
        grid("1fr 1fr 1fr", [field("End time"), field("Witness cone"), field("Date unloaded")]),
        table("Temperature readings (manual kilns)",
              [("Time", "16%"), ("Temp.", "17%"), ("Time", "16%"), ("Temp.", "17%"), ("Time", "16%"), ("Temp.", "18%")],
              3, numbered=False, row_height=".27in"),
        table("Pieces in this load",
              [("#", "5%"), ("Ticket no.", "11%"), ("Maker", "19%"), ("Piece", "21%"), ("Clay body", "13%"),
               ("Requested firing", "15%"), ("Kiln shelf", "8%"), ("Ready", "8%")],
              15, row_height=".29in", centered=(7,)),
        grid("1fr 1fr", [field("Pickup shelf"), field("Pieces ready")]),
        note("Results and problems"),
    ])
    p2 = table("One line for each firing",
               [("Date", "10%"), ("Kiln", "11%"), ("Load name", "17%"), ("Firing", "10%"), ("Cone", "7%"),
                ("Start", "8%"), ("End", "8%"), ("Pieces", "8%"), ("Result and notes", "21%")],
               26, numbered=False, row_height=".33in")
    return [
        sheet("Page 1: load record", "Kiln firing log", "Load record", p1, 1, 2),
        sheet("Page 2: running log", "Kiln firing log", "Running log", p2, 2, 2),
    ]


def order_form_sheets():
    inner = "".join([
        grid("1fr 1fr 1fr", [field("Ticket no."), field("Drop-off date"), field("Taken by")]),
        grid("1fr 1fr", [field("Maker"), field("Phone or email")]),
        table("Pieces",
              [("#", "5%"), ("Piece", "25%"), ("Clay body", "15%"), ("Requested firing", "18%"),
               ("Photo", "8%"), ("Condition at drop-off", "29%")],
              10, row_height=".3in", centered=(4,)),
        grid("1fr", [options("Fee basis", ["Per piece", "Per kg", "Per cubic inch", "Flat order fee"])]),
        grid("1fr 1fr 1fr", [field("Quantity"), field("Agreed fee"), field("Paid on")]),
        note("Studio notes"),
        "<h3>Firing and pickup</h3>",
        grid("1fr 1fr 1fr", [field("Kiln load"), field("Ready on"), field("Pickup shelf")]),
        grid("1fr 1fr 1fr", [field("Maker told on"), field("Collected on"), field("Signature")]),
        '<div class="cut"><span>Cut here · the maker keeps the slip below</span></div>',
        '<div class="slip">',
        '<div class="top"><h2>Claim slip</h2><span class="tag">Keep this slip</span></div>',
        grid("1fr 1fr 1fr", [field("Ticket no."), field("Drop-off date"), field("Pieces")]),
        grid("1fr 1fr", [field("Maker"), field("Studio contact")]),
        "<p>Bring this slip when you collect your work. We will tell you when your pieces are ready.</p>",
        "</div>",
    ])
    return [sheet("Page 1: firing order and claim slip", "Firing order", "Studio copy", inner, 1, 1)]


def fee_sheets():
    p1 = "".join([
        grid("1fr 1fr", [field("Studio"), field("Currency")]),
        fee_table(["Bisque", "Glaze", "Bisque and glaze", "Other:", "Other:"]),
        "<h3>How we measure</h3>",
        grid("1fr", [field("Weight"), field("Volume"), field("Rounding")]),
        "<h3>Studio rules</h3>",
        grid("1fr", [field("Clays and glazes we fire"), field("Drop-off days"), field("Pickup within"),
                     field("Payment"), field("Other")]),
        note("Notes for makers"),
        grid("1fr 1fr", [field("Fees valid from"), field("Questions")]),
    ])
    p2 = table("Agreed fee for each order",
               [("Date", "10%"), ("Ticket no.", "10%"), ("Maker", "18%"), ("Fee basis", "12%"), ("Quantity", "9%"),
                ("Agreed fee", "12%"), ("Paid", "7%"), ("Collected", "10%"), ("Notes", "12%")],
               26, numbered=False, row_height=".33in", centered=(6, 7))
    return [
        sheet("Page 1: fee sheet", "Firing fees", "Post at the studio", p1, 1, 2),
        sheet("Page 2: fee record", "Firing fees", "Fee record", p2, 2, 2),
    ]


# ---------------------------------------------------------------- templates

TEMPLATES = [
    {
        "slug": "kiln-firing-log-template",
        "title": "Kiln Firing Log Template: Free Printable Sheet (PDF)",
        "h1": "Kiln firing log template",
        "description": "Free printable kiln firing log for pottery studios. Record each load, its pieces "
                       "and makers, the cone, start and end times, and the pickup shelf. US Letter PDF.",
        "card": "record each load, its pieces and makers, the cone and the pickup shelf.",
        "pages": 2,
        "sheets": firing_log_sheets,
        "preview_alt": "Page 1 of the kiln firing log: fields for the load name, kiln, firing type, target cone, "
                       "dates and times, a small table for temperature readings and a table of pieces in the load.",
        "guide": """
<p class="lede">A free printable kiln firing log for pottery studios. Use one sheet for each firing. It records what went into the kiln, how the firing went and where the finished pieces are.</p>
{preview}
<h2>What the log records</h2>
<p><strong>Page 1 is the load record.</strong> Fill in one for each firing:</p>
<ul>
<li>the load name, the kiln and the person who loaded it;</li>
<li>bisque, glaze or another firing, and the target cone;</li>
<li>the loading date, the start and end times, the witness cone result and the unloading date;</li>
<li>temperature readings, if you fire a manual kiln;</li>
<li>one line for each piece: ticket number, maker, piece, clay body, requested firing and kiln shelf;</li>
<li>the pickup shelf for the finished work.</li>
</ul>
<p><strong>Page 2 is the running log.</strong> Write one line for each firing. Then the history of the kiln is on one page.</p>
<h2>How to use it</h2>
<ol>
<li>Give each load a name that you can recognize at the kiln. The date and the kiln name are enough.</li>
<li>When you load, write one line for each piece. Copy the ticket number from the maker's order, so each piece connects to its order.</li>
<li>When you start the firing, write the target cone and the start time. For a manual kiln, write a temperature reading at regular intervals.</li>
<li>When you unload, write the witness cone result and any problems, for example glaze runs, cracks or pieces that touched.</li>
<li>Put the finished work on a pickup shelf. Write the shelf on the sheet, and tick each piece that is ready.</li>
<li>Copy the main details to the running log on page 2. Keep the sheets in a binder near the kiln.</li>
</ol>
<h2>Tips</h2>
<ul>
<li>One order can go into more than one firing. Write the same ticket number on each load record.</li>
<li>When a maker asks about a piece, find the ticket number in the logs. The log shows the load and the pickup shelf.</li>
<li>Write problems on the sheet on the day you unload. Then you can tell the maker what happened.</li>
</ul>
""",
        "cta_title": "Keep load records on your iPhone",
        "cta": "Kiln Ticket records which pieces from which orders go into each kiln load. When you unload, "
               "it marks the pieces ready and saves the pickup shelf. It does not record temperatures or "
               "firing schedules.",
    },
    {
        "slug": "pottery-firing-services-order-form",
        "title": "Pottery Firing Services: Free Order Form for Studios (PDF)",
        "h1": "Order form for pottery firing services",
        "description": "Free printable order form for studios that offer pottery firing services: maker, pieces, "
                       "clay, requested firing, fee basis, pickup, and a claim slip for the maker. US Letter PDF.",
        "card": "take in work from other makers, with a claim slip for each maker.",
        "pages": 1,
        "sheets": order_form_sheets,
        "preview_alt": "The firing order form: fields for the ticket number, drop-off date, maker and contact, "
                       "a table of pieces, the fee basis and agreed fee, firing and pickup fields, and a claim slip "
                       "to cut off at the bottom.",
        "guide": """
<p class="lede">A free printable order form for kiln owners and studios that fire pottery for other makers. Use one form for each drop-off. The studio keeps the top part. The maker keeps the claim slip.</p>
{preview}
<h2>What the form records</h2>
<ul>
<li>a ticket number, the drop-off date and the person who took the order;</li>
<li>the maker's name and phone number or email address;</li>
<li>one line for each piece: piece, clay body, requested firing, a photo check box and the condition at drop-off;</li>
<li>the fee basis, the quantity and the agreed fee, with a blank field for each;</li>
<li>the kiln load, the ready date, the pickup shelf, the date you told the maker and the collection date;</li>
<li>a claim slip with the ticket number for the maker.</li>
</ul>
<h2>How to take in work</h2>
<ol>
<li>Number the forms in sequence before you use them. A short ticket number is easy to find later.</li>
<li>Write the maker's name and contact details. You need them when the work is ready.</li>
<li>Write one line for each piece. Ask for the clay body and the firing, for example a bisque firing or a glaze firing to a specified cone.</li>
<li>Look at each piece. Write any chips, cracks or thin glaze in the condition column. Take a photo and tick the photo box.</li>
<li>Agree the fee basis and the fee with the maker. Write them on the form before the maker leaves.</li>
<li>Fill in the claim slip, cut it off and give it to the maker.</li>
</ol>
<h2>When the work is ready</h2>
<ol>
<li>Write the kiln load, the ready date and the pickup shelf.</li>
<li>Tell the maker, and write the date.</li>
<li>When the maker collects the work, write the date and ask for a signature. Write the payment in the paid field. Payment and collection can happen on different days.</li>
</ol>
""",
        "cta_title": "Take firing orders on your iPhone",
        "cta": "Kiln Ticket records the maker, contact details, pieces, clay body, requested firing and a photo "
               "of each piece at drop-off, and gives each order a short ticket number. When the work is ready, "
               "it prepares a pickup message for you to send. The first three orders are free.",
    },
    {
        "slug": "pottery-firing-fees",
        "title": "Pottery Firing Fees: Free Printable Fee Sheet for Studios",
        "h1": "Firing fee sheet for pottery studios",
        "description": "Free printable firing fee sheet for pottery studios and kiln owners. Post your firing fees "
                       "per piece, per kg, per cubic inch or per order, and record the agreed fee. Blank US Letter PDF.",
        "card": "post your firing fees and record the agreed fee for each order.",
        "pages": 2,
        "sheets": fee_sheets,
        "preview_alt": "Page 1 of the firing fee sheet: a blank table of firing fees for bisque, glaze and other "
                       "firings, with columns per piece, per kg, per cubic inch and flat order fee, and blank "
                       "fields for measuring rules and studio rules.",
        "guide": """
<p class="lede">A free printable firing fee sheet for pottery studios and kiln owners who fire work for other makers. Page 1 shows your firing fees to makers. Page 2 records the agreed fee for each order. All amount fields are blank.</p>
{preview}
<h2>Choose how you charge</h2>
<p>You can charge on one or more of these four fee bases:</p>
<ul>
<li><strong>Per piece.</strong> Easy to explain. It works well when most pieces are a similar size, for example mugs and bowls.</li>
<li><strong>Per kg.</strong> Weigh the pieces at drop-off. Heavy work pays more than light work.</li>
<li><strong>Per cubic inch.</strong> Measure the height, the width and the depth of each piece in inches, and multiply them. This follows the kiln space that a piece uses. You can round each measurement up to the next whole inch. Write your rule on the sheet.</li>
<li><strong>Flat order fee.</strong> One fee for the full order. It is simple for small orders, for example test tiles.</li>
</ul>
<h2>Fill in page 1</h2>
<ol>
<li>Write your studio name and your currency.</li>
<li>Write a fee in each cell that you use. Leave the other cells empty or cross them out.</li>
<li>Write how you weigh and measure. Makers can then check the fee for themselves.</li>
<li>Write your studio rules, for example the clays and glazes that you fire, your drop-off days and how long you keep finished work.</li>
<li>Write the date from which the fees apply. Post the sheet where makers drop off their work.</li>
</ol>
<h2>Record the agreed fee on page 2</h2>
<ol>
<li>At drop-off, write one line for each order: the date, the ticket number, the maker, the fee basis and the quantity.</li>
<li>Agree the fee with the maker and write it in the agreed fee column. If your fees change later, the agreed fee on an existing order stays the same.</li>
<li>Tick paid and collected in separate columns. Some makers pay at drop-off and other makers pay at pickup.</li>
</ol>
""",
        "cta_title": "Calculate firing fees on your iPhone",
        "cta": "Kiln Ticket calculates the fee for each firing order from your studio rate: per piece, per kg, "
               "per cubic inch or a flat order fee. Each ticket keeps its agreed fee when you change your rate, "
               "and the app records payment and collection separately.",
    },
]

for _t in TEMPLATES:
    LASTMOD[_t["slug"] + "/"] = "2026-12-14"


def template_page(t):
    slug = t["slug"]
    pdf = f"{slug}.pdf"
    pages = "1 page" if t["pages"] == 1 else f'{t["pages"]} pages'
    preview = f"""<figure>
<a href="print.html"><img src="preview.png" width="{PREVIEW_W}" height="{PREVIEW_H}" alt="{esc(t["preview_alt"])}"></a>
<figcaption>Page 1 of the PDF. US Letter, {pages}.</figcaption>
</figure>
<p class="get"><a class="button" href="{pdf}" download>Download the PDF</a> <a href="print.html">Open the print version</a></p>"""
    others = "\n".join(f'<li><a href="../{o["slug"]}/">{esc(o["h1"])}</a>: {esc(o["card"])}</li>'
                       for o in TEMPLATES if o is not t)
    body = f"""
<p class="crumb"><a href="../">Studio support</a> › Free printable templates</p>
<h1>{esc(t["h1"])}</h1>
{t["guide"].strip().replace("{preview}", preview)}
<h2>Print it</h2>
<p>Open the <a href="{pdf}">PDF</a> or the <a href="print.html">print version</a>. Print on US Letter paper at 100% scale (actual size). In the print version, turn off the browser's headers and footers.</p>
<aside class="cta" aria-labelledby="cta-title">
<h2 id="cta-title">{esc(t["cta_title"])}</h2>
<p>{esc(t["cta"])}</p>
<p><a class="button" href="{APP_STORE}">Get Kiln Ticket on the App Store</a></p>
</aside>
<h2>More free templates</h2>
<ul class="cards">
{others}
</ul>
"""
    return page(slug + "/", t["title"] + " · Kiln Ticket", t["description"], body, og_image=slug + "/preview.png")


def print_page(t):
    slug = t["slug"]
    sheets = "\n".join(t["sheets"]())
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(t["h1"])} · Kiln Ticket</title>
<meta name="description" content="Print version of the {esc(t["h1"].lower())}. US Letter.">
<link rel="canonical" href="{esc(SITE + slug + "/")}">
<meta name="color-scheme" content="light dark">
<style>
{SHEET_CSS}
{PRINT_CSS}
</style>
</head>
<body>
<header class="bar">
<p><a href="./">Back to the guide</a> · <a href="{slug}.pdf">Download the PDF</a></p>
<p>Print with your browser's Print command. Select US Letter, 100% scale, and turn off headers and footers.</p>
</header>
<main class="paper">
{sheets}
</main>
</body>
</html>
"""


# ---------------------------------------------------------------- files

def sitemap():
    rows = "".join(f"<url><loc>{SITE}{path}</loc><lastmod>{day}</lastmod></url>\n" for path, day in LASTMOD.items())
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + rows + "</urlset>\n")


def robots():
    return f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n"


def main(argv):
    write("index.html", home())
    write("privacy/index.html", privacy())
    for t in TEMPLATES:
        write(f'{t["slug"]}/index.html', template_page(t))
        write(f'{t["slug"]}/print.html', print_page(t))
    write("sitemap.xml", sitemap())
    write("robots.txt", robots())
    write(".nojekyll", "")
    print(f"build.py: wrote {2 + 2 * len(TEMPLATES)} pages, sitemap.xml, robots.txt")
    if "--no-pdf" not in argv:
        import make_pdfs
        make_pdfs.main([t["slug"] for t in TEMPLATES])


if __name__ == "__main__":
    main(sys.argv[1:])
