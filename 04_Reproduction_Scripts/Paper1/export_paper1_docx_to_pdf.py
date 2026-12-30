import os, html, base64, subprocess
import docx
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

CSS = """
@page {
  size: A4 portrait;
  margin: 24mm 22mm 24mm 22mm;
  @bottom-center {
    content: counter(page);
    font-family: "Times New Roman", Georgia, serif;
    font-size: 10pt;
    color: #222;
  }
}
* { box-sizing: border-box; }
body {
  font-family: "Times New Roman", "Liberation Serif", Georgia, serif;
  font-size: 10.5pt;
  line-height: 1.43;
  color: #111;
  font-variant-ligatures: none;
  font-feature-settings: "liga" 0, "clig" 0;
  margin: 0; padding: 0;
}
h1.doc-title {
  font-size: 14.6pt; line-height: 1.28; font-weight: bold; text-align: center; margin: 0 0 10pt 0;
}
.author-block { text-align: center; font-size: 10pt; line-height: 1.38; margin: 0 0 12pt 0; }
h2 { font-size: 12pt; font-weight: bold; margin: 14pt 0 5pt 0; break-after: avoid; page-break-after: avoid; }
h3 { font-size: 10.8pt; font-weight: bold; margin: 10pt 0 4pt 0; break-after: avoid; page-break-after: avoid; }
p { text-align: justify; hyphens: none; -webkit-hyphens: none; margin: 0 0 6.5pt 0; orphans: 3; widows: 3; }
p.caption { font-size: 9.2pt; line-height: 1.32; margin: 6pt 0 4pt 0; break-after: avoid; page-break-after: avoid; }
p.img-cap { font-size: 9.2pt; line-height: 1.32; margin: 4pt 0 0 0; }
p.bib { font-size: 9.2pt; line-height: 1.34; padding-left: 20pt; text-indent: -20pt; margin: 0 0 4pt 0; text-align: left; }
.fig-block { text-align: center; margin: 9pt 0 11pt 0; break-inside: avoid; page-break-inside: avoid; }
.fig-block img { max-width: 98%; max-height: 178mm; width: auto; height: auto; display: block; margin: 0 auto 4pt auto; }
table.booktabs {
  width: 100%; border-collapse: collapse; font-size: 7.8pt; line-height: 1.22;
  margin: 3pt 0 10pt 0;
  border-top: 1.2pt solid #000; border-bottom: 1.2pt solid #000;
}
table.booktabs thead { display: table-header-group; }
table.booktabs th {
  font-weight: bold; text-align: left; padding: 3.5pt 3.2pt;
  border-bottom: 0.75pt solid #000; vertical-align: bottom;
}
table.booktabs td { padding: 2.6pt 3.2pt; vertical-align: top; border-bottom: 0.3pt solid #E5E7EB; }
table.booktabs tbody tr:last-child td { border-bottom: none; }
table.booktabs tr { break-inside: avoid; page-break-inside: avoid; }
"""

def iter_block_items(doc):
    body = doc.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, doc)
        elif isinstance(child, CT_Tbl):
            yield Table(child, doc)

def render_paragraph_xml_html(p):
    """Walk ALL descendant w:r nodes including those inside w:hyperlink / w:sdt so cross-refs NEVER drop!"""
    out = []
    has_img = False
    for r_el in p._p.xpath(".//*[local-name()='r']"):
        blips = r_el.xpath(".//*[local-name()='blip']")
        if blips:
            for b in blips:
                rid = b.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
                if rid and rid in p.part.related_parts:
                    part = p.part.related_parts[rid]
                    ct = part.content_type
                    b64 = base64.b64encode(part.blob).decode("ascii")
                    out.append(f'<img src="data:{ct};base64,{b64}"/>')
                    has_img = True
        # Collect text, tabs, and line breaks inside this run
        run_txt = []
        for ch in r_el:
            tag = ch.tag.split("}")[-1]
            if tag == "t" and ch.text:
                run_txt.append(ch.text)
            elif tag == "tab":
                run_txt.append(" ")
            elif tag == "br":
                run_txt.append("\n")
        txt = "".join(run_txt)
        if not txt:
            continue
        esc = html.escape(txt).replace("\n", "<br/>")
        rPr = r_el.find(qn("w:rPr"))
        is_b = rPr is not None and rPr.find(qn("w:b")) is not None and rPr.find(qn("w:b")).get(qn("w:val")) not in ("0", "false")
        is_i = rPr is not None and rPr.find(qn("w:i")) is not None and rPr.find(qn("w:i")).get(qn("w:val")) not in ("0", "false")
        va = rPr.find(qn("w:vertAlign")).get(qn("w:val")) if (rPr is not None and rPr.find(qn("w:vertAlign")) is not None) else None
        if va == "superscript":
            esc = f"<sup>{esc}</sup>"
        elif va == "subscript":
            esc = f"<sub>{esc}</sub>"
        if is_b and is_i:
            out.append(f"<b><i>{esc}</i></b>")
        elif is_b:
            out.append(f"<b>{esc}</b>")
        elif is_i:
            out.append(f"<i>{esc}</i>")
        else:
            out.append(esc)
    full_plain = "".join(p._p.xpath(".//*[local-name()='t']/text()")).strip()
    return "".join(out), full_plain, has_img

def docx_to_pdf_chrome(docx_path, pdf_path):
    doc = docx.Document(docx_path)
    blocks = list(iter_block_items(doc))
    parts = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{CSS}</style></head><body>"]
    first_nonempty = True
    second_nonempty = False
    i = 0
    while i < len(blocks):
        blk = blocks[i]
        if isinstance(blk, Paragraph):
            inner, raw, has_img = render_paragraph_xml_html(blk)
            if not inner.strip():
                i += 1
                continue
            st = blk.style.name if blk.style else ""

            # Pair (Image paragraph + immediately following Figure caption) into indivisible .fig-block!
            if has_img and not raw:
                cap_html = ""
                j = i + 1
                while j < len(blocks) and isinstance(blocks[j], Paragraph):
                    ni, nr, nhi = render_paragraph_xml_html(blocks[j])
                    if not ni.strip():
                        j += 1
                        continue
                    if (blocks[j].style and blocks[j].style.name == "Image Caption") or nr.startswith(("Figure ", "Fig.")):
                        cap_html = f"<p class='img-cap'>{ni}</p>"
                        i = j
                    break
                parts.append(f"<div class='fig-block'>{inner}{cap_html}</div>")
                i += 1
                continue

            # Pair (Figure caption + immediately following Image paragraph, e.g. Supplement Fig S9/S10!)
            if (st == "Image Caption" or raw.startswith(("Figure ", "Fig."))) and not has_img:
                j = i + 1
                img_html = ""
                while j < len(blocks) and isinstance(blocks[j], Paragraph):
                    ni, nr, nhi = render_paragraph_xml_html(blocks[j])
                    if not ni.strip():
                        j += 1
                        continue
                    if nhi and not nr:
                        img_html = ni
                        i = j
                    break
                if img_html:
                    parts.append(f"<div class='fig-block'>{img_html}<p class='img-cap'>{inner}</p></div>")
                    i += 1
                    continue

            if first_nonempty:
                parts.append(f"<h1 class='doc-title'>{inner}</h1>")
                first_nonempty = False
                second_nonempty = True
            elif second_nonempty and ("Wallelgn" in raw or "Climate-change" in raw or "PAUWES" in raw):
                parts.append(f"<div class='author-block'>{inner}</div>")
                if "PAUWES" in raw or "hanielcj" in raw:
                    second_nonempty = False
            elif st in ("Heading 1",) or raw in ("References", "Abstract", "Highlights"):
                if raw in ("Abstract", "Highlights"):
                    parts.append(f"<h3>{inner}</h3>")
                else:
                    parts.append(f"<h2>{inner}</h2>")
            elif st in ("Heading 2", "Heading 3"):
                parts.append(f"<h3>{inner}</h3>")
            elif st == "Bibliography":
                parts.append(f"<p class='bib'>{inner}</p>")
            elif st == "Table Caption" or raw.startswith("Table "):
                parts.append(f"<p class='caption'>{inner}</p>")
            elif st == "Image Caption" or raw.startswith(("Figure ", "Fig.")):
                parts.append(f"<p class='img-cap'>{inner}</p>")
            else:
                parts.append(f"<p>{inner}</p>")
        elif isinstance(blk, Table):
            rows = blk.rows
            if rows:
                parts.append("<table class='booktabs'><thead><tr>")
                for c in rows[0].cells:
                    parts.append(f"<th>{html.escape(c.text.strip())}</th>")
                parts.append("</tr></thead><tbody>")
                for r in rows[1:]:
                    parts.append("<tr>")
                    for c in r.cells:
                        parts.append(f"<td>{html.escape(c.text.strip())}</td>")
                    parts.append("</tr>")
                parts.append("</tbody></table>")
        i += 1
    parts.append("</body></html>")
    tmp_html = os.path.abspath(docx_path + "._tmp_render.html")
    with open(tmp_html, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    cmd = [
        CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
        f"--print-to-pdf={os.path.abspath(pdf_path)}",
        "file:///" + tmp_html.replace("\\", "/"),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if os.path.exists(tmp_html):
        os.remove(tmp_html)
    if res.returncode != 0 or not os.path.exists(pdf_path):
        raise RuntimeError(f"Chrome failed for {pdf_path}: {res.stderr}")
    print(f"Exported clean justified PDF: {pdf_path} ({os.path.getsize(pdf_path)/1024:.0f} KB)")

if __name__ == "__main__":
    docx_to_pdf_chrome("Manuscript_FINAL_4320_Validated.docx", "Manuscript_FINAL_4320_Validated.pdf")
    docx_to_pdf_chrome("Supplementary_Material_FINAL_4320_Validated.docx", "Supplementary_Material_FINAL_4320_Validated.pdf")
