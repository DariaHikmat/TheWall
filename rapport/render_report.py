"""Render the Markdown report's five page-separated sections to print HTML."""
from html import escape
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent
source = (ROOT / "projektrapport.md").read_text(encoding="utf-8")


def inline(text: str) -> str:
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def render_section(section: str) -> str:
    out = []
    in_list = False
    for raw in section.strip().splitlines():
        line = raw.strip()
        if not line:
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if line.startswith("### ") or line.startswith("## ") or line.startswith("# "):
            if in_list:
                out.append("</ul>")
                in_list = False
            level = len(line) - len(line.lstrip("#"))
            out.append(f"<h{min(level, 3)}>{inline(line[level:].strip())}</h{min(level, 3)}>")
        elif line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(line[2:])}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


sections = [render_section(part) for part in re.split(r"(?m)^---\s*$", source) if part.strip()]
pages = "\n".join(f'<section class="page">{section}</section>' for section in sections)
html = f"""<!doctype html>
<html lang="sv"><head><meta charset="utf-8"><title>The Wall — projektrapport</title>
<style>
@page {{ size: A4; margin: 16mm 18mm 17mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: Arial, Helvetica, sans-serif; font-size: 9.7pt; line-height: 1.24; color: #18212b; }}
.page {{ break-after: page; page-break-after: always; }}
.page:last-child {{ break-after: auto; page-break-after: auto; }}
h1 {{ font-size: 21pt; color: #123960; margin: 0 0 4mm; }}
h2 {{ font-size: 15pt; color: #123960; margin: 0 0 2mm; }}
h3 {{ font-size: 11.3pt; color: #245786; margin: 4mm 0 1.4mm; }}
p {{ margin: 0 0 2.4mm; text-align: justify; orphans: 2; widows: 2; }}
ul {{ margin: 0 0 2.4mm 5mm; padding-left: 4mm; }}
li {{ margin: 0 0 1.2mm; }}
code {{ font-family: Consolas, monospace; font-size: 9pt; color: #254664; }}
a {{ color: #145a91; text-decoration: none; }}
</style></head><body>{pages}</body></html>"""
(ROOT / "projektrapport-print.html").write_text(html, encoding="utf-8")
print(f"Rendered {len(sections)} report sections to projektrapport-print.html")
