"""Turn a digest page (docs/digests/DAY.md and similar) into an HTML email.

Usage: python3 scripts/email_html.py docs/digests/2026-12-11.md > /tmp/email.html

No extra packages. Styles are inline, because many mail apps drop <style>.
Handles what our pages use: front matter, #/##/### headings, paragraphs,
bold/italic, links, bullet lists with indented lines, tables, "N/ " items.
"""

import html
import re
import sys
from pathlib import Path

PAGES = "https://maxwellboss.github.io/Horizon-Claude"

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
C_TEXT, C_MUTED, C_LINK, C_LINE = "#1f2328", "#6b7280", "#0b57d0", "#e5e7eb"
S = {
    "p": f"margin:0 0 12px;font-size:15px;line-height:1.55;color:{C_TEXT}",
    "h2": (f"margin:28px 0 12px;padding:0 0 6px;font-size:13px;letter-spacing:.06em;"
           f"text-transform:uppercase;color:#111827;border-bottom:2px solid #111827"),
    "h3": "margin:18px 0 4px;font-size:16px;line-height:1.35;font-weight:700",
    "h4": f"margin:16px 0 6px;font-size:14px;font-weight:700;color:{C_TEXT}",
    "a": f"color:{C_LINK};text-decoration:none",
    "h3a": "color:#111827;text-decoration:none",
    "ul": "margin:0 0 14px;padding:0 0 0 20px",
    "li": f"margin:0 0 8px;font-size:15px;line-height:1.5;color:{C_TEXT}",
    "src": f"margin:2px 0 0;font-size:12px;line-height:1.5;color:{C_MUTED}",
    "table": f"border-collapse:collapse;width:100%;margin:0 0 14px;font-size:13px",
    "th": f"text-align:left;padding:6px 8px;border-bottom:2px solid {C_LINE};color:{C_MUTED};font-weight:600",
    "td": f"padding:6px 8px;border-bottom:1px solid {C_LINE};color:{C_TEXT};vertical-align:top",
}
BOX = {  # blocks that open with a bold label: colored cards
    "Вердикт дня": "#eef4ff",
    "Тиждень одним реченням": "#eef4ff",
    "Головне за день": "#ffffff",
    "Сигнали для NIX": "#fff8e6",
    "Що це означає для NIX": "#fff8e6",
    "Жарт дня": "#f0fdf4",
    "Прогноз": "#f5f3ff",
    "Передбачення дня": "#fdf2f8",
}


def inline(text, link_style=S["a"]):
    """Markdown inline -> HTML (escape first, then links, bold, italics)."""
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", text):
        out.append(_fmt(html.escape(text[pos:m.start()], quote=False)))
        out.append(f'<a href="{html.escape(m.group(2))}" style="{link_style}">'
                   f"{_fmt(html.escape(m.group(1), quote=False))}</a>")
        pos = m.end()
    out.append(_fmt(html.escape(text[pos:], quote=False)))
    s = "".join(out)
    # bare URLs left in text
    s = re.sub(r'(?<!["=>])(https?://[^\s<]+)', lambda m: f'<a href="{m.group(1)}" style="{S["a"]}">посилання</a>', s)
    return s


def _fmt(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<i>\1</i>", s)
    return s


def color_changes(cell):
    """Paint signed changes in market tables: − red, + green."""
    def paint(m):
        sign = m.group(0)[0]
        col = "#b42318" if sign in "−-" else "#067647"
        return f'<span style="color:{col}">{m.group(0)}</span>'
    return re.sub(r"[−+][0-9][0-9  ,.]*(?:%|\s?б\.п\.)", paint, cell)


def render(md, day_title=""):
    md = re.sub(r"\A---\n.*?\n---\n", "", md, flags=re.S)
    lines = md.splitlines()
    out, i, title = [], 0, day_title
    box_open = False

    def close_box():
        nonlocal box_open
        if box_open:
            out.append("</td></tr></table>")
            box_open = False

    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith("# "):
            title = line[2:].strip()
            i += 1
            continue
        if line.startswith("## "):
            close_box()
            out.append(f'<h2 style="{S["h2"]}">{inline(line[3:].strip())}</h2>')
            i += 1
            continue
        if line.startswith("### "):
            close_box()
            text = line[4:].strip()
            m = re.fullmatch(r"\[([^\]]+)\]\((https?://\S+)\)", text)
            if m:  # a news item: the title is the link
                out.append(f'<h3 style="{S["h3"]}"><a href="{html.escape(m.group(2))}" '
                           f'style="{S["h3a"]}">{html.escape(m.group(1))}</a></h3>')
            else:  # a sub-heading
                out.append(f'<h4 style="{S["h4"]}">{inline(text)}</h4>')
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            t = [f'<table role="presentation" style="{S["table"]}">']
            for r, cells in enumerate(rows):
                tag, st = ("th", S["th"]) if r == 0 else ("td", S["td"])
                t.append("<tr>" + "".join(
                    f'<{tag} style="{st}">{color_changes(inline(c)) if r else inline(c)}</{tag}>'
                    for c in cells) + "</tr>")
            out.append("".join(t) + "</table>")
            continue
        if re.match(r"^- ", line):
            items = []
            while i < len(lines) and (re.match(r"^- ", lines[i]) or
                                      (lines[i].startswith(("  ", "\t")) and lines[i].strip())):
                if lines[i].startswith("- "):
                    items.append([lines[i][2:].strip()])
                else:
                    items[-1].append(lines[i].strip())
                i += 1
            lis = []
            for it in items:
                main = inline(it[0])
                rest, sub = "", []
                for x in it[1:]:
                    if x.startswith("- "):
                        sub.append(x[2:])
                    elif x.startswith("*Джерел"):
                        rest += f'<div style="{S["src"]}">{inline(x.strip("*"))}</div>'
                    elif sub:
                        sub[-1] += " " + x
                    else:
                        rest += f'<div style="margin-top:4px">{inline(x)}</div>'
                if sub:
                    rest += (f'<ul style="margin:6px 0 0;padding:0 0 0 18px">' + "".join(
                        f'<li style="margin:0 0 6px;font-size:14px;line-height:1.5;color:{C_TEXT}">{inline(x)}</li>'
                        for x in sub) + "</ul>")
                lis.append(f'<li style="{S["li"]}">{main}{rest}</li>')
            out.append(f'<ul style="{S["ul"]}">' + "".join(lis) + "</ul>")
            continue
        # paragraph (until a blank line or a block start)
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||- |\*Джерел|\*Зібрано)", lines[i]):
            para.append(lines[i].strip())
            i += 1
        text = " ".join(para)
        label = re.match(r"^\*\*([^*]+?):?\*\*:?", text)
        if label and label.group(1).rstrip(":") in BOX:
            close_box()
            bg = BOX[label.group(1).rstrip(":")]
            border = "" if bg != "#ffffff" else f"border:1px solid {C_LINE};"
            out.append(f'<table role="presentation" width="100%" style="border-collapse:collapse;'
                       f'margin:0 0 14px"><tr><td style="background:{bg};{border}border-radius:8px;'
                       f'padding:14px 16px">')
            box_open = True
            out.append(f'<p style="{S["p"]}">{inline(text)}</p>')
            # a box keeps the bullets that follow it
            continue
        m = re.search(r"\s\*(Джерел.*)\*\s*$", text)
        if m:  # a source line glued to the end of the paragraph
            out.append(f'<p style="{S["p"]}">{inline(text[:m.start()])}</p>')
            text = "*" + m.group(1) + "*"
        if text.startswith("*Джерел") or text.startswith("*Зібрано"):
            out.append(f'<p style="{S["src"]};margin-bottom:12px">{inline(text.strip("*"))}</p>')
        else:
            if re.match(r"^\d+/ ", text):  # numbered weekly items
                text = re.sub(r"^(\d+/)", r"**\1**", text)
            out.append(f'<p style="{S["p"]}">{inline(text)}</p>')
    close_box()
    return title, "\n".join(out)


def page_link(md_path):
    p = Path(md_path)
    rel = p.relative_to("docs") if p.parts[0] == "docs" else p
    return f"{PAGES}/{rel.with_suffix('.html').as_posix()}"


def main():
    path = sys.argv[1]
    title, body = render(Path(path).read_text(encoding="utf-8"))
    link = page_link(path)
    print(f"""<!DOCTYPE html>
<html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{html.escape(title)}</title></head>
<body style="margin:0;padding:0;background:#f3f4f6">
<table role="presentation" width="100%" style="border-collapse:collapse;background:#f3f4f6"><tr><td align="center" style="padding:20px 10px">
<table role="presentation" width="100%" style="max-width:680px;border-collapse:collapse;background:#ffffff;border-radius:10px;font-family:{FONT}">
<tr><td style="background:#111827;border-radius:10px 10px 0 0;padding:18px 24px">
<div style="font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#9ca3af">Horizon</div>
<div style="font-size:22px;font-weight:700;color:#ffffff;margin-top:2px">{html.escape(title.replace('Horizon — ', ''))}</div>
</td></tr>
<tr><td style="padding:20px 24px 8px">
{body}
</td></tr>
<tr><td style="padding:8px 24px 22px;font-size:12px;color:{C_MUTED};border-top:1px solid {C_LINE}">
<a href="{link}" style="{S['a']}">Відкрити на сайті</a> · <a href="{PAGES}/" style="{S['a']}">Усі випуски</a>
</td></tr>
</table></td></tr></table>
</body></html>""")


if __name__ == "__main__":
    main()
