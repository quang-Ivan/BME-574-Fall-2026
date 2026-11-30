#!/usr/bin/env python3
"""Render the student-facing markdown handouts to PDF.

    python3 make_pdfs.py <out_dir>

Markdown -> HTML (python-markdown) -> PDF (headless Chromium via Playwright),
which gives reliable table rendering and real page numbers. The .md files are
left untouched.
"""
import os
import re
import sys

import markdown
from playwright.sync_api import sync_playwright

ROOT = '/home/claude/work/llm/materials'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/llm/packet/pdf'

# (source path, output name, the subtitle under the title)
DOCS = [
    ('PRIMER.md',        'A6_1_Primer.pdf',            'Read this first'),
    ('INSTRUCTIONS.md',  'A6_2_Instructions.pdf',      'Setup, training, prompting'),
    ('UV_SETUP.md',      'A6_3_Environment_uv.pdf',    'Environment setup'),
    ('A6_SPEC.md',       'A6_4_Assignment.pdf',        'The assignment'),
    ('RESULTS.md',       'A6_5_Reference_run.pdf',     'The measured reference run'),
    ('groups/GROUP_1_DATA.md',          'A6_Group_1_Data.pdf',           'Group 1 brief'),
    ('groups/GROUP_2_TOKENISATION.md',  'A6_Group_2_Tokenisation.pdf',   'Group 2 brief'),
    ('groups/GROUP_3_CONTEXT.md',       'A6_Group_3_Context.pdf',        'Group 3 brief'),
    ('groups/GROUP_4_SCALE.md',         'A6_Group_4_Scale.pdf',          'Group 4 brief'),
    ('groups/GROUP_5_PRIVACY.md',       'A6_Group_5_Privacy.pdf',        'Group 5 brief'),
    ('groups/GROUP_6_MEASUREMENT.md',   'A6_Group_6_Measurement.pdf',    'Group 6 brief'),
]

NAVY, INK, MUTED, LINE, WASH = '#1F3864', '#14264A', '#5A5A66', '#B9C4DA', '#D9E2F3'

CSS = """
@page { size: Letter; margin: 20mm 17mm 18mm 17mm; }

html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body {
  font-family: Charter, 'Bitstream Charter', Georgia, serif;
  font-size: 10.3pt; line-height: 1.47; color: %(INK)s; margin: 0;
  hyphens: none;
}
h1, h2, h3, h4 {
  font-family: Inter, 'DejaVu Sans', sans-serif;
  color: %(NAVY)s; line-height: 1.22; margin: 1.5em 0 0.45em;
  page-break-after: avoid; break-after: avoid;
}
h1 { font-size: 19pt; font-weight: 700; letter-spacing: -0.2px; }
h2 { font-size: 13.5pt; font-weight: 650; margin-top: 1.9em;
     padding-bottom: 3px; border-bottom: 1.2px solid %(LINE)s; }
h3 { font-size: 11.4pt; font-weight: 650; margin-top: 1.5em; }
h4 { font-size: 10.4pt; font-weight: 650; }
h1 + p, h2 + p, h3 + p { margin-top: 0.35em; }

p { margin: 0.55em 0; orphans: 2; widows: 2; }
ul, ol { margin: 0.5em 0 0.6em; padding-left: 1.4em; }
li { margin: 0.22em 0; }
li > p { margin: 0.25em 0; }
strong { font-weight: 700; color: %(NAVY)s; }
em { font-style: italic; }
a { color: %(NAVY)s; text-decoration: none; border-bottom: 0.5px solid %(LINE)s; }

code {
  font-family: 'DejaVu Sans Mono', monospace; font-size: 0.855em;
  background: #F1F4F9; padding: 0.08em 0.3em; border-radius: 2.5px;
  color: #163A5F; word-break: break-word;
}
pre {
  background: #F6F8FB; border: 0.7px solid %(LINE)s; border-left: 2.6px solid %(NAVY)s;
  border-radius: 3px; padding: 7px 10px; margin: 0.7em 0;
  page-break-inside: avoid; break-inside: avoid;
  white-space: pre-wrap; word-break: break-word;
}
pre code { background: none; padding: 0; font-size: 8.6pt; line-height: 1.42; color: #16304F; }

blockquote {
  margin: 0.75em 0; padding: 2px 0 2px 12px;
  border-left: 2.6px solid %(LINE)s; color: #30405C;
}
blockquote p { margin: 0.3em 0; }

table {
  border-collapse: collapse; width: 100%%; margin: 0.8em 0;
  font-family: Inter, 'DejaVu Sans', sans-serif; font-size: 8.7pt;
  page-break-inside: auto; break-inside: auto;
}
tr { page-break-inside: avoid; break-inside: avoid; }
thead { display: table-header-group; }
th, td {
  border: 0.6px solid %(LINE)s; padding: 4.2px 7px;
  text-align: left; vertical-align: top; word-break: normal;
}
td { overflow-wrap: break-word; }
th { background: %(WASH)s; color: %(NAVY)s; font-weight: 650;
     overflow-wrap: normal; }
tbody tr:nth-child(even) { background: #FAFBFD; }
td code, th code { font-size: 8.0pt; background: #EDF1F7;
  overflow-wrap: normal; word-break: keep-all; }

hr { border: none; border-top: 0.8px solid %(LINE)s; margin: 1.5em 0;
     page-break-after: avoid; break-after: avoid; }

.titleblock { border-bottom: 2px solid %(NAVY)s; padding-bottom: 9px; margin-bottom: 4px; }
.titleblock .course {
  font-family: Inter, sans-serif; font-size: 8.6pt; font-weight: 600;
  letter-spacing: 1.3px; text-transform: uppercase; color: %(MUTED)s;
}
.titleblock .subtitle {
  font-family: Inter, sans-serif; font-size: 10pt; color: %(MUTED)s; margin-top: 2px;
}
.titleblock h1 { margin: 5px 0 0; }
/* the source files start with their own H1; fold it into the title block */
.titleblock + hr { display: none; }
""" % dict(NAVY=NAVY, INK=INK, MUTED=MUTED, LINE=LINE, WASH=WASH)

FOOTER = """
<div style="width:100%%; font-family:Inter,sans-serif; font-size:7.5pt;
            color:%(MUTED)s; padding:0 17mm; display:flex;
            justify-content:space-between; border-top:0.5px solid %(LINE)s;
            padding-top:3px;">
  <span>BME 574 &middot; Assignment 6 &middot; %(doc)s</span>
  <span>page <span class="pageNumber"></span> of <span class="totalPages"></span></span>
</div>"""

EMPTY = '<div style="display:none"></div>'


def build_html(md_path, subtitle):
    raw = open(md_path, encoding='utf-8').read()

    # Pull the leading "# Title" (and an immediately following "## Subtitle")
    # out of the body so they can go in a proper title block.
    title, sub2 = None, None
    lines = raw.split('\n')
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].startswith('# '):
        title = lines[i][2:].strip()
        i += 1
        j = i
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j < len(lines) and lines[j].startswith('## '):
            sub2 = lines[j][3:].strip()
            i = j + 1
        raw = '\n'.join(lines[i:])
    title = title or os.path.basename(md_path)

    body = markdown.markdown(
        raw, extensions=['tables', 'fenced_code', 'sane_lists', 'attr_list'])

    head = ('<div class="titleblock">'
            '<div class="course">BME&nbsp;574 &middot; Machine Learning and AI '
            'for Biomedical Engineering &middot; Fall&nbsp;2026</div>'
            '<h1>%s</h1>'
            '<div class="subtitle">%s</div></div>'
            % (title, sub2 or subtitle))

    return ('<!doctype html><html><head><meta charset="utf-8">'
            '<title>%s</title><style>%s</style></head><body>%s%s</body></html>'
            % (title, CSS, head, body))


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for src, out_name, subtitle in DOCS:
            path = os.path.join(ROOT, src)
            if not os.path.exists(path):
                print('MISSING %s' % path)
                continue
            html = build_html(path, subtitle)
            page.set_content(html, wait_until='load')
            short = re.sub(r'^A6_\d?_?', '', out_name).replace('.pdf', '').replace('_', ' ')
            out_path = os.path.join(OUT, out_name)
            page.pdf(path=out_path, format='Letter', print_background=True,
                     display_header_footer=True,
                     header_template=EMPTY,
                     footer_template=FOOTER % dict(MUTED=MUTED, LINE=LINE, doc=short),
                     margin={'top': '20mm', 'bottom': '18mm',
                             'left': '17mm', 'right': '17mm'})
            made.append((out_name, os.path.getsize(out_path)))
            print('%-34s %7.0f KB' % (out_name, os.path.getsize(out_path) / 1024))
        browser.close()
    print('\n%d PDFs in %s' % (len(made), OUT))


if __name__ == '__main__':
    main()
