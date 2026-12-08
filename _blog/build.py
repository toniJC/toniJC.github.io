"""Builds "La letra pequeña" (the site's articles) at /letra-pequena from the Markdown posts in _blog/posts.

Each post is a pair of files, <slug>.es.md and <slug>.en.md, with a front matter of title, description, date
(YYYY-MM-DD) and order (its place in the series). The generator writes, per language, one page per post, an index and
an RSS feed, plus the shared stylesheet, and lists every blog page in the site's sitemap.xml. Spanish lives at
/letra-pequena/ and English at /letra-pequena/en/.

Only the standard library: the Markdown is a small subset (headings, paragraphs, lists, quotes, fenced code, tables,
images, links, bold, italic and inline code), and raw HTML in a post is escaped, never passed through.

Run from the site root: python3 _blog/build.py"""
import datetime
import html
import json
import math
import os
import re
import shutil
import sys
import urllib.parse

SITE = "https://tonijc.github.io"
LANGS = ("es", "en")
FIELDS = ("title", "description", "date", "order")
AUTHOR = "Antonio Junquera Criado"
SECTION = "letra-pequena"

TEXT = {
    "es": {
        "blog": "La letra pequeña", "cv": "CV", "bench": "Benchmark", "cv_links": (("sobre-mi", "Sobre mí"), ("ia", "IA"), ("experiencia", "Experiencia")), "switch_lang": "en", "nav": "Secciones", "lang_group": "Idioma",
        "kicker": "IA en local, con datos",
        "lede": ("IA en local: lo que los anuncios no cuentan, medido en mi Mac. Cómo funcionan los modelos por "
                 "dentro, qué motor usar para cada cosa y qué esperar de ellos, con números de tareas .NET reales y "
                 "no de demos."),
        "minutes": "{n} min de lectura", "series": "Parte {n} de {total}", "next": "Siguiente", "prev": "Anterior",
        "all": "Todos los artículos", "feed": "RSS", "by": "Por",
        "toc": "En este artículo", "series_title": "La serie",
        "facts": (("7 meses", "con modelos en local, desde mayo de 2026"), ("6 motores", "probados en el mismo Mac"),
                  ("117", "ejecuciones medidas en tareas .NET reales")),
        "rss": ("Sigue la serie por RSS", "Cada martes sale una parte nueva. Con un lector de RSS te llega sola, sin depender de redes sociales ni del correo.",
                "Copia esta dirección y pégala en tu lector de RSS:", "Copiar", "Copiada", "O ábrela directamente en:",
                "¿Qué es RSS? Una forma de seguir webs sin algoritmos de por medio: tu lector te avisa cuando hay algo nuevo, y nada más."),
        "footer": "Los datos salen de mi benchmark y de mis notas. Redactado con ayuda de IA y revisado por mí.",
        "months": ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                   "octubre", "noviembre", "diciembre"),
    },
    "en": {
        "blog": "The Small Print", "cv": "CV", "bench": "Benchmark", "cv_links": (("sobre-mi", "About"), ("ia", "AI"), ("experiencia", "Experience")), "switch_lang": "es", "nav": "Sections", "lang_group": "Language",
        "kicker": "Local AI, with data",
        "lede": ("Local AI: what the announcements leave out, measured on my Mac. How models work inside, which "
                 "engine to use for what, and what to expect from them, with numbers from real .NET tasks rather "
                 "than demos."),
        "minutes": "{n} min read", "series": "Part {n} of {total}", "next": "Next", "prev": "Previous",
        "all": "All articles", "feed": "RSS", "by": "By",
        "toc": "In this article", "series_title": "The series",
        "facts": (("7 months", "with local models, since May 2026"), ("6 engines", "tried on the same Mac"),
                  ("117", "runs measured on real .NET tasks")),
        "rss": ("Follow the series by RSS", "A new part comes out every Tuesday. With an RSS reader it reaches you on its own, without relying on social networks or email.",
                "Copy this address and paste it into your RSS reader:", "Copy", "Copied", "Or open it directly in:",
                "What is RSS? A way to follow websites with no algorithm in between: your reader tells you when there is something new, and nothing else."),
        "footer": "The data comes from my benchmark and my notes. Written with AI help and reviewed by me.",
        "months": ("January", "February", "March", "April", "May", "June", "July", "August", "September",
                   "October", "November", "December"),
    },
}


# --- Markdown subset -------------------------------------------------------------------------------------------------

def slugify(text):
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).lower()
    for plain, accented in (("a", "áàä"), ("e", "éèë"), ("i", "íìï"), ("o", "óòö"), ("u", "úùü"), ("n", "ñ")):
        for char in accented:
            text = text.replace(char, plain)
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def link(href, label):
    target = ' target="_blank" rel="noopener"' if re.match(r"https?://", href) else ""
    return f'<a href="{html.escape(href)}"{target}>{label}</a>'


def inline(text):
    """Escapes the text, then applies inline code, images, links, bold and italic. Code spans are set aside first so
    nothing inside them is formatted."""
    spans = []

    def keep(match):
        spans.append(f"<code>{html.escape(match.group(1), quote=False)}</code>")
        return f"\x00{len(spans) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)",
                  lambda m: f'<img src="{html.escape(html.unescape(m.group(2)))}" alt="{m.group(1)}" loading="lazy">', text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: link(html.unescape(m.group(2)), m.group(1)), text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: spans[int(m.group(1))], text)


def cells(row):
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def table(lines):
    head, rule, body = cells(lines[0]), cells(lines[1]), [cells(line) for line in lines[2:]]
    numeric = [cell.endswith(":") and not cell.startswith(":") for cell in rule]

    num = ' class="num"'

    labels = [re.sub(r"<[^>]+>", "", inline(value)) for value in head]

    def row(values, tag):
        return "<tr>" + "".join(
            f"<{tag}{num if numeric[i] else ''}"
            f"{' data-label=' + chr(34) + labels[i] + chr(34) if tag == 'td' and i < len(labels) and labels[i] else ''}>"
            f"{inline(value)}</{tag}>"
            for i, value in enumerate(values)) + "</tr>"

    rows = "\n".join(row(values, "td") for values in body)
    return (f'<div class="table-wrap"><table>\n<thead>{row(head, "th")}</thead>\n<tbody>\n{rows}\n</tbody>\n'
            f'</table></div>')


# --- Visual components (fenced blocks: chart, stack, stats, steps, callout <kind>) ----------------------------------

CALLOUTS = {
    "medido": {"es": "Lo que medí", "en": "What I measured"},
    "fabricante": {"es": "Dato del fabricante", "en": "Vendor claim"},
    "ojo": {"es": "Ojo", "en": "Watch out"},
    "clave": {"es": "La idea clave", "en": "The key idea"},
    "pruebalo": {"es": "Pruébalo tú", "en": "Try it yourself"},
}
def number(value, lang):
    """A number as the language writes it: 2.631,5 in Spanish, 2,631.5 in English."""
    text = f"{value:,.1f}" if value != int(value) else f"{int(value):,}"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".") if lang == "es" else text


def with_unit(value, unit, lang):
    return f"{number(value, lang)} {unit}".strip()


def block_fields(lines):
    """Splits a component block into its `key: value` header and its `a | b | c` rows."""
    fields, rows = {}, []
    for line in lines:
        if "|" in line:
            rows.append([cell.strip() for cell in line.split("|")])
        elif ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields, rows


def caption(fields):
    source = f"<span>{inline(fields['source'])}</span>" if fields.get("source") else ""
    return f"<figcaption><strong>{inline(fields.get('title', ''))}</strong>{source}</figcaption>"


def legend(names):
    return ('<ul class="legend">' + "".join(
        f'<li><i class="sw s{n}"></i>{inline(name)}</li>' for n, name in enumerate(names, start=1)) + "</ul>")


def chart(lines, lang):
    """Horizontal bars from zero, one per row and series; the value is printed at each bar's end, so no table repeats it."""
    fields, rows = block_fields(lines)
    unit = fields.get("unit", "")
    series = [name.strip() for name in fields["series"].split(",")] if fields.get("series") else [fields.get("title", "")]
    values = [[float(cell) for cell in row[1:]] for row in rows]
    top = float(fields["max"]) if fields.get("max") else max(max(v) for v in values)
    out = []
    for row, vals in zip(rows, values):
        bars = "".join(
            f'<div class="bar-line"><span class="bar s{n}" style="--w:{v / top * 100:.1f}" '
            f'title="{html.escape(row[0])} · {html.escape(series[n - 1])}: {with_unit(v, unit, lang)}"></span>'
            f'<span class="val">{with_unit(v, unit, lang)}</span></div>'
            for n, v in enumerate(vals, start=1))
        out.append(f'<div class="bar-row"><span class="bar-label">{inline(row[0])}</span><div class="bars">{bars}</div></div>')
    return (f'<figure class="chart" role="group" aria-label="{html.escape(fields.get("title", ""))}">'
            f'{caption(fields)}{legend(series) if len(series) > 1 else ""}<div class="bar-rows">{"".join(out)}</div></figure>')


def stack(lines, lang):
    """One bar split into parts (at most three), with a legend carrying each part's value and the total."""
    fields, rows = block_fields(lines)
    unit = fields.get("unit", "")
    values = [float(row[1]) for row in rows]
    total = sum(values)
    segs = "".join(
        f'<span class="seg s{n}" style="--w:{v / total * 100:.1f}" title="{html.escape(row[0])}: {with_unit(v, unit, lang)}"></span>'
        for n, (row, v) in enumerate(zip(rows, values), start=1))
    names = [f"{row[0]} · {with_unit(v, unit, lang)}" for row, v in zip(rows, values)]
    total_label = "Total" if lang == "en" else "Total"
    return (f'<figure class="chart stack" role="group" aria-label="{html.escape(fields.get("title", ""))}">'
            f'{caption(fields)}<div class="stack-bar">{segs}</div>{legend(names)}'
            f'<p class="stack-total">{total_label}: <strong>{with_unit(total, unit, lang)}</strong></p></figure>')


def stats(lines):
    tiles = "".join(f'<div class="stat"><strong>{inline(row[0])}</strong><span>{inline(row[1])}</span></div>'
                    for row in block_fields(lines)[1])
    return f'<div class="stats">{tiles}</div>'


def steps(lines):
    items = "".join(f"<li><strong>{inline(row[0])}</strong><span>{inline(row[1])}</span></li>"
                    for row in block_fields(lines)[1])
    return f'<ol class="steps">{items}</ol>'


def callout(kind, lines, lang):
    label = CALLOUTS[kind][lang]
    return (f'<aside class="callout callout-{kind}"><p class="callout-label">{label}</p>'
            f"{markdown(chr(10).join(lines), lang)}</aside>")


def component(language, lines, lang):
    name, _, arg = language.partition(" ")
    if name == "chart":
        return chart(lines, lang)
    if name == "stack":
        return stack(lines, lang)
    if name == "stats":
        return stats(lines)
    if name == "steps":
        return steps(lines)
    if name == "callout" and arg in CALLOUTS:
        return callout(arg, lines, lang)
    return None


# --- Glossary: the first mention of a term in an article explains itself on hover or focus ----------------------

GLOSS_SKIP = {"h1", "h2", "h3", "h4", "a", "code", "pre", "figure", "details"}


def gloss(text, terms):
    """Wraps the first occurrence of each term (longest first, any case, plain plural) in a tooltip, outside headings,
    links, code and figures. Inserted markup is never searched again, so definitions are not glossed."""
    tokens = [("tag" if part.startswith("<") else "text", part) for part in re.split(r"(<[^>]+>)", text) if part]
    for term in sorted(terms, key=len, reverse=True):
        pattern = re.compile(r"(?<![\w-])" + re.escape(term) + r"(?:e?s)?(?![\w-])", re.IGNORECASE)
        depth = 0
        for i, (kind, part) in enumerate(tokens):
            if kind == "tag":
                name = re.match(r"</?([a-zA-Z0-9]+)", part)
                if name and name.group(1).lower() in GLOSS_SKIP:
                    depth += -1 if part.startswith("</") else 1
                continue
            match = pattern.search(part) if kind == "text" and depth == 0 else None
            if match:
                anchor = "term-" + slugify(term)
                markup = (f'<span class="term" tabindex="0" aria-describedby="{anchor}">{match.group(0)}'
                          f'<span class="term-def" role="tooltip" id="{anchor}">{html.escape(terms[term])}</span></span>')
                tokens[i:i + 1] = [("text", part[:match.start()]), ("done", markup), ("text", part[match.end():])]
                break
    return "".join(part for _, part in tokens)


LIST_ITEM = re.compile(r"^(?:[-*]|\d+\.)\s+")


def markdown(text, lang="es"):
    lines = text.replace("\r\n", "\n").split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            language = line[3:].strip()
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            rendered = component(language, body, lang)
            if rendered is not None:
                out.append(rendered)
                continue
            attribute = f' class="language-{html.escape(language)}"' if language else ""
            out.append(f"<pre><code{attribute}>{html.escape(chr(10).join(body), quote=False)}</code></pre>")
        elif re.match(r"^#{2,4}\s", line):
            level = len(line) - len(line.lstrip("#"))
            content = inline(line[level:].strip())
            out.append(f'<h{level} id="{slugify(content)}">{content}</h{level}>')
            i += 1
        elif line.startswith(">"):
            quoted = []
            while i < len(lines) and lines[i].startswith(">"):
                quoted.append(lines[i][1:].strip())
                i += 1
            out.append(f"<blockquote>{markdown(chr(10).join(quoted), lang)}</blockquote>")
        elif line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?\s*$", lines[i + 1]):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            out.append(table(rows))
        elif LIST_ITEM.match(line):
            tag = "ol" if line[0].isdigit() else "ul"
            items = []
            while i < len(lines) and (LIST_ITEM.match(lines[i]) or (lines[i].startswith("  ") and items)):
                if LIST_ITEM.match(lines[i]):
                    items.append(LIST_ITEM.sub("", lines[i]).strip())
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append(f"<{tag}>\n" + "\n".join(f"<li>{inline(item)}</li>" for item in items) + f"\n</{tag}>")
        else:
            paragraph = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,4}\s|>|```|\|)", lines[i]) \
                    and not LIST_ITEM.match(lines[i]):
                paragraph.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(paragraph))}</p>")
    return "\n".join(out)


# --- Posts -----------------------------------------------------------------------------------------------------------

def reading_minutes(text):
    return max(1, math.ceil(len(re.findall(r"\w+", text)) / 220))


def parse(path, lang="es"):
    with open(path, encoding="utf-8") as file:
        text = file.read()
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match:
        raise ValueError(f"{os.path.basename(path)}: no front matter")
    meta = dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
    meta = {key.strip(): re.sub(r'^"(.*)"$', r"\1", value.strip()) for key, value in meta.items()}
    for field in FIELDS:
        if not meta.get(field):
            raise ValueError(f"{os.path.basename(path)}: missing {field}")
    body = match.group(2)
    for number_, line in enumerate(body.split("\n"), start=1):
        if "```" in line and not line.startswith("```"):
            raise ValueError(f"{os.path.basename(path)}: line {number_}: a fence must start its own line")
    return {"title": meta["title"], "description": meta["description"],
            "date": datetime.date.fromisoformat(meta["date"]), "order": int(meta["order"]),
            "html": markdown(body, lang), "minutes": reading_minutes(re.sub(r"```.*?```", "", body, flags=re.S)),
            "stat": meta.get("stat"), "stat_label": meta.get("stat_label"), "cover_alt": meta.get("cover_alt") or ""}


def load(directory):
    """Every post in both languages, sorted by its place in the series. A post missing a language is an error."""
    found = {}
    for name in sorted(os.listdir(directory)):
        match = re.match(r"^(.+)\.(es|en)\.md$", name)
        if match:
            found.setdefault(match.group(1), {})[match.group(2)] = os.path.join(directory, name)
    posts = {lang: [] for lang in LANGS}
    for slug, paths in found.items():
        for lang in LANGS:
            if lang not in paths:
                raise ValueError(f"{slug}: missing {lang}")
            posts[lang].append(dict(parse(paths[lang], lang), slug=slug))
    for lang in LANGS:
        posts[lang].sort(key=lambda post: (post["order"], post["slug"]))
    return posts


def unlink(text, slugs):
    """Turns links to the given posts into their plain text."""
    if not slugs:
        return text
    pattern = r'<a href="\.\./(?:' + "|".join(re.escape(slug) for slug in sorted(slugs)) + r')/(?:#[^"]*)?">(.*?)</a>'
    return re.sub(pattern, r"\1", text)


# --- Pages -----------------------------------------------------------------------------------------------------------

def base(lang):
    return f"/{SECTION}/" if lang == "es" else f"/{SECTION}/en/"


def url(lang, slug=None):
    return SITE + base(lang) + (f"{slug}/" if slug else "")


def long_date(date, lang):
    month = TEXT[lang]["months"][date.month - 1]
    return f"{date.day} de {month} de {date.year}" if lang == "es" else f"{month} {date.day}, {date.year}"


def e(value):
    return html.escape(str(value))


def page(lang, title, description, canonical, alternates, body, root, og_type="website", image=None):
    """One page: head with canonical, hreflang and Open Graph; the site bar; the body; the footer. `root` is the
    relative path from the page to the section root."""
    t = TEXT[lang]
    links = "".join(f'<link rel="alternate" hreflang="{code}" href="{href}">' for code, href in alternates.items())
    cv = "/" if lang == "es" else "/?lang=en"
    cv_links = "".join(f'<a href="{cv}#{anchor}">{label}</a>' for anchor, label in t["cv_links"])
    toggle = "".join(
        f'<a href="{alternates[code].replace(SITE, "")}" hreflang="{code}" lang="{code}"'
        f'{" aria-current=" + chr(34) + "true" + chr(34) if code == lang else ""}>{code.upper()}</a>' for code in LANGS)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="author" content="{AUTHOR}">
<link rel="canonical" href="{canonical}">
{links}<link rel="alternate" hreflang="x-default" href="{alternates['es']}">
<link rel="alternate" type="application/rss+xml" title="{e(t['blog'])} · {AUTHOR}" href="{SITE}{base(lang)}feed.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{image or SITE + "/images/principal.jpeg"}">
<meta name="twitter:card" content="{"summary_large_image" if image else "summary"}">
<link rel="icon" href="/favicon.ico">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;1,9..40,400&display=swap">
<link rel="stylesheet" href="/{SECTION}/style.css">
</head>
<body>
<header class="site-head">
<div class="site-top">
<a class="site-back" href="{cv}">← {AUTHOR} · {t['cv']}</a>
<nav class="site-nav" aria-label="{e(t['nav'])}">{cv_links}<a href="/bench/{'' if lang == 'es' else 'en/'}">{t['bench']}</a><a href="{base(lang)}" aria-current="{'page' if og_type == 'website' else 'false'}">{t['blog']}</a></nav>
<div class="lang-toggle" role="group" aria-label="{e(t['lang_group'])}">{toggle}</div>
</div>
</header>
<main>
{body}
</main>
<footer class="foot">
<p>{t['footer']} · <a href="{root}rss/">{t['feed']}</a> · <a href="https://www.linkedin.com/in/antonio-junquera-criado-41988910a/" target="_blank" rel="noopener">LinkedIn</a></p>
</footer>
</body>
</html>
"""


def article(lang, posts, index, terms=None):
    t, post = TEXT[lang], posts[index]
    total = len(posts)
    neighbours = []
    if index > 0:
        prev = posts[index - 1]
        neighbours.append(f'<a class="prev" href="../{prev["slug"]}/"><small>{t["prev"]}</small>{e(prev["title"])}</a>')
    if index + 1 < total:
        nxt = posts[index + 1]
        neighbours.append(f'<a class="next" href="../{nxt["slug"]}/"><small>{t["next"]}</small>{e(nxt["title"])}</a>')
    headings = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', post["html"])
    toc = ""
    if len(headings) >= 3:
        links = "".join(f'<li><a href="#{anchor}">{text}</a></li>' for anchor, text in headings)
        toc = f'<nav class="toc" aria-label="{e(t["toc"])}"><p class="side-title">{t["toc"]}</p><ol>{links}</ol></nav>'
    series = "".join(
        f'<li{" aria-current=" + chr(34) + "page" + chr(34) if n == index else ""}><a href="../{other["slug"]}/">'
        f'<span>{other["order"]:02d}</span>{e(other["title"])}</a></li>' for n, other in enumerate(posts))
    cover = ""
    if post.get("cover"):
        cover = (f'<img class="cover" src="/{SECTION}/covers/{post["slug"]}.webp" alt="{e(post["cover_alt"])}" '
                 'width="1280" height="704">')
    body = f"""<div class="article-layout">
<aside class="side">{toc}<nav class="series" aria-label="{e(t['series_title'])}"><p class="side-title">{t['series_title']}</p><ol>{series}</ol></nav></aside>
<div class="article-main">
<article class="post">
<p class="kicker"><a href="../">{t['blog']}</a> · {t['series'].format(n=post['order'], total=post['last'])}</p>
<h1>{e(post['title'])}</h1>
<p class="meta">{t['by']} {AUTHOR} · <time datetime="{post['date'].isoformat()}">{long_date(post['date'], lang)}</time> · {t['minutes'].format(n=post['minutes'])}</p>
<p class="lede">{e(post['description'])}</p>
{cover}
{gloss(post['html'], terms or {})}
</article>
<nav class="pager" aria-label="{e(t['all'])}">{''.join(neighbours)}</nav>
<p class="all"><a href="../">← {t['all']}</a></p>
</div>
</div>"""
    alternates = {code: url(code, post["slug"]) for code in LANGS}
    image = f"{SITE}/{SECTION}/covers/{post['slug']}.jpg" if post.get("cover") else None
    return page(lang, f"{post['title']} · {t['blog']}", post["description"], url(lang, post["slug"]), alternates,
                body, "../", og_type="article", image=image)


def index_page(lang, posts):
    t = TEXT[lang]
    def card(n, post):
        stat = ""
        if post.get("stat"):
            stat = (f'<span class="card-stat"><strong>{e(post["stat"])}</strong>'
                    f'<small>{e(post.get("stat_label") or "")}</small></span>')
        image = ""
        if post.get("cover"):
            path = f'/{SECTION}/covers/{post["slug"]}'
            image = (f'<img class="card-img" src="{path}-640.webp" srcset="{path}-640.webp 640w, {path}.webp 1280w" '
                     f'sizes="(min-width: 760px) 50vw, 100vw" alt="" loading="lazy" width="1280" height="704">')
        return (f'<li class="card"><a href="{post["slug"]}/">{image}{stat}<span class="card-num">{n:02d}</span>'
                f'<strong class="card-title">{e(post["title"])}</strong><small>{e(post["description"])}</small>'
                f'<small class="meta">{long_date(post["date"], lang)} · {t["minutes"].format(n=post["minutes"])}'
                f"</small></a></li>")

    items = "\n".join(card(post["order"], post) for post in posts)
    facts = "".join(f'<div class="stat"><strong>{value}</strong><span>{label}</span></div>' for value, label in t["facts"])
    body = f"""<section class="intro">
<div>
<p class="kicker">{t['kicker']}</p>
<h1>{t['blog']}</h1>
<p class="lede">{t['lede']}</p>
</div>
<div class="stats intro-stats">{facts}</div>
</section>
<ol class="cards">
{items}
</ol>"""
    alternates = {code: url(code) for code in LANGS}
    return page(lang, f"{t['blog']} · {t['kicker']} · {AUTHOR}", t["lede"], url(lang), alternates, body, "")


def rss_page(lang):
    """Where the RSS link leads: a browser shows a feed as raw XML, so this page explains how to subscribe."""
    t = TEXT[lang]
    title, lede, how, copy, copied, open_in, what = t["rss"]
    feed_url = f"{SITE}{base(lang)}feed.xml"
    quoted = urllib.parse.quote(feed_url, safe="")
    body = f"""<article class="post rss">
<p class="kicker"><a href="../">{t['blog']}</a> · RSS</p>
<h1>{e(title)}</h1>
<p class="lede">{e(lede)}</p>
<p>{e(how)}</p>
<p class="feed-box"><code id="feed-url">{feed_url}</code> <button type="button" class="copy" data-done="{e(copied)}">{e(copy)}</button></p>
<p>{e(open_in)} <a href="https://feedly.com/i/subscription/feed%2F{quoted}" target="_blank" rel="noopener">Feedly</a> · <a href="https://www.inoreader.com/?add_feed={quoted}" target="_blank" rel="noopener">Inoreader</a></p>
<p class="meta">{e(what)}</p>
</article>
<script>document.querySelector(".copy").addEventListener("click", function () {{ var b = this;
navigator.clipboard.writeText(document.getElementById("feed-url").textContent).then(function () {{ b.textContent = b.dataset.done; }}); }});</script>"""
    alternates = {code: url(code, "rss") for code in LANGS}
    return page(lang, f"{title} · {t['blog']}", lede, url(lang, "rss"), alternates, body, "../")


def feed(lang, posts):
    t = TEXT[lang]
    items = "\n".join(
        f"<item><title>{e(post['title'])}</title><link>{url(lang, post['slug'])}</link>"
        f"<guid>{url(lang, post['slug'])}</guid><description>{e(post['description'])}</description>"
        f"<pubDate>{datetime.datetime.combine(post['date'], datetime.time(9)).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate></item>"
        for post in sorted(posts, key=lambda post: (post["date"], post["order"]), reverse=True))
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{e(t["blog"])} · {AUTHOR}'
            f'</title><link>{url(lang)}</link><description>{e(t["lede"])}</description><language>{lang}</language>\n'
            f"{items}\n</channel></rss>\n")


def sitemap(path, posts):
    """Replaces the section's entries (and those of its old /blog/ address) in sitemap.xml with the current ones, each with its two language versions."""
    with open(path, encoding="utf-8") as file:
        text = file.read()
    text = re.sub(rf"  <url><loc>https://tonijc\.github\.io/(?:blog|{SECTION})/.*?</url>\n", "", text)
    pairs = [(url("es"), url("en"))] + [(url("es", post["slug"]), url("en", post["slug"])) for post in posts["es"]]
    entries = "".join(
        f'  <url><loc>{loc}</loc><xhtml:link rel="alternate" hreflang="es" href="{es}"/>'
        f'<xhtml:link rel="alternate" hreflang="en" href="{en}"/></url>\n'
        for es, en in pairs for loc in (es, en))
    with open(path, "w", encoding="utf-8") as file:
        file.write(text.replace("</urlset>", entries + "</urlset>"))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


def build(source, site, covers, glossary=None, today=None):
    """Writes the section into `site`. A post's cover is covers/<slug>.webp (plus <slug>-640.webp for cards and
    <slug>.jpg for link previews), copied next to the pages. A post dated after `today` is left out until its day,
    and links to it from published posts stay as plain text; "Part N of T" still counts the whole series."""
    every = load(source)
    today = today or datetime.date.today()
    posts = {lang: [post for post in every[lang] if post["date"] <= today] for lang in LANGS}
    waiting = {post["slug"] for post in every["es"] if post["date"] > today}
    last = max((post["order"] for post in every["es"]), default=0)
    for lang in LANGS:
        for post in posts[lang]:
            post["html"] = unlink(post["html"], waiting)
            post["last"] = last
    out = os.path.join(site, SECTION)
    if os.path.isdir(out):
        shutil.rmtree(out)
    for lang in LANGS:
        for post in posts[lang]:
            post["cover"] = os.path.exists(os.path.join(covers, post["slug"] + ".webp"))
    if os.path.isdir(covers):
        os.makedirs(os.path.join(out, "covers"))
        for name in sorted(os.listdir(covers)):
            if name.endswith((".webp", ".jpg")) and re.sub(r"(-640)?\.(webp|jpg)$", "", name) not in waiting:
                shutil.copy(os.path.join(covers, name), os.path.join(out, "covers", name))
    for lang in LANGS:
        folder = out if lang == "es" else os.path.join(out, "en")
        for index, post in enumerate(posts[lang]):
            write(os.path.join(folder, post["slug"], "index.html"), article(lang, posts[lang], index, (glossary or {}).get(lang)))
        write(os.path.join(folder, "index.html"), index_page(lang, posts[lang]))
        write(os.path.join(folder, "feed.xml"), feed(lang, posts[lang]))
        write(os.path.join(folder, "rss", "index.html"), rss_page(lang))
    write(os.path.join(out, "style.css"), STYLE)
    sitemap(os.path.join(site, "sitemap.xml"), posts)
    return posts


STYLE = """:root { --ink: #14202d; --soft: #4a5868; --muted: #5f6b78; --navy: #0b2540; --brand: #1d5ea8;
  --mint: #1de9b6; --line: #e3e9f0; --paper: #f9fbfd; --card: #ffffff; --code: #eef3f8;
  --s1: #257de0; --s2: #f47230; --s3: #00b894; }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; scroll-behavior: smooth; }
body { margin: 0; background: var(--paper); color: var(--ink); font: 400 1.0625rem/1.7 'DM Sans', Arial, sans-serif; }
a { color: var(--brand); text-underline-offset: 3px; }
a:focus-visible, summary:focus-visible { outline: 2px solid var(--brand); outline-offset: 2px; border-radius: 2px; }
.site-head { background: linear-gradient(140deg, #060f1f 0%, #0b2540 50%, #072e28 100%); color: #fff; }
.site-top { max-width: 1160px; margin: 0 auto; padding: 18px 24px; display: flex; flex-wrap: wrap; align-items: center;
  gap: 14px 28px; }
.site-back { color: rgba(255, 255, 255, 0.72); text-decoration: none; font-size: 0.9rem; font-weight: 500; }
.site-nav { display: flex; flex-wrap: wrap; gap: 8px 26px; margin-left: auto; }
.site-nav a { color: rgba(255, 255, 255, 0.6); text-decoration: none; font-size: 0.78rem; font-weight: 500;
  letter-spacing: 1.8px; text-transform: uppercase; padding: 4px 0; border-bottom: 2px solid transparent; }
.site-back:hover, .site-nav a:hover { color: #1de9b6; }
.site-nav a[aria-current="page"] { color: #1de9b6; border-bottom-color: #1de9b6; }
.lang-toggle { display: inline-flex; gap: 4px; padding: 3px; border-radius: 999px;
  background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.2); }
.lang-toggle a { padding: 3px 10px; border-radius: 999px; color: rgba(255, 255, 255, 0.7); text-decoration: none;
  font-size: 0.74rem; font-weight: 700; letter-spacing: 1px; }
.lang-toggle a[aria-current="true"] { background: #1de9b6; color: #0b2540; }
.site-head a:focus-visible { outline-color: #fff; }
@media (max-width: 600px) {
  .post .table-wrap { overflow: visible; }
  .post table, .post tbody, .post tr, .post td { display: block; width: 100%; }
  .post thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  .post tr { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 10px 14px; margin-bottom: 10px; }
  .post td { display: grid; grid-template-columns: 42% 1fr; gap: 12px; padding: 4px 0; border: 0; text-align: left; white-space: normal; }
  .post td::before { content: attr(data-label); color: var(--muted); font-size: 0.8rem; }
  .post td:first-child { display: block; font-weight: 600; color: var(--navy); padding-bottom: 6px; }
  .post td:first-child::before { content: none; }
}
@media (max-width: 720px) { .site-top { padding: 14px 18px; } .site-nav { margin-left: 0; width: 100%; order: 3; gap: 8px 16px; }
  .site-nav a { font-size: 0.68rem; letter-spacing: 0.8px; } }
main { max-width: 1160px; margin: 0 auto; padding: 48px 24px 24px; }
h1, h2, h3, h4 { font-family: 'Bricolage Grotesque', Arial, sans-serif; color: var(--navy); letter-spacing: -0.02em;
  line-height: 1.15; text-wrap: balance; }
h1 { font-size: clamp(2rem, 5vw, 3rem); font-weight: 800; margin: 6px 0 12px; }
h2 { font-size: 1.65rem; font-weight: 800; margin: 2.2em 0 0.5em; }
h3 { font-size: 1.25rem; font-weight: 600; margin: 1.8em 0 0.4em; }
h4 { font-size: 1.05rem; font-weight: 600; margin: 1.5em 0 0.3em; }
h2, h3, h4 { scroll-margin-top: 24px; }
p, ul, ol, blockquote, pre, .table-wrap { margin: 0 0 1.1em; }
li { margin: 0.3em 0; }
.kicker { margin: 0; font-size: 0.8rem; font-weight: 500; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); }
.kicker a { color: inherit; }
.meta { color: var(--muted); font-size: 0.9rem; margin-bottom: 1.4em; }
.lede { font-size: 1.22rem; line-height: 1.55; color: var(--soft); }
.post .lede { padding-bottom: 1.2em; border-bottom: 1px solid var(--line); }
blockquote { margin-left: 0; padding: 2px 0 2px 18px; border-left: 3px solid var(--mint); color: var(--soft); }
blockquote p:last-child { margin-bottom: 0; }
code { font: 0.88em/1.5 ui-monospace, 'SF Mono', Menlo, monospace; background: var(--code); padding: 0.1em 0.35em; border-radius: 4px; }
pre { background: var(--navy); color: #e6eef7; padding: 16px 18px; border-radius: 8px; overflow-x: auto; }
pre code { background: none; padding: 0; color: inherit; font-size: 0.85rem; }
.table-wrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: 0.93rem; line-height: 1.45; }
th, td { text-align: left; padding: 8px 12px 8px 0; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-weight: 500; color: var(--muted); font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.05em; }
.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
img { max-width: 100%; height: auto; border-radius: 8px; }
.rss { max-width: 44rem; }
.feed-box { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.feed-box code { padding: 8px 12px; font-size: 0.9rem; overflow-wrap: anywhere; }
.copy { font: 600 0.9rem/1 'DM Sans', Arial, sans-serif; padding: 9px 16px; border: 0; border-radius: 999px;
  background: var(--navy); color: #fff; cursor: pointer; }
.copy:hover { background: var(--brand); }

/* index */
.intro { display: grid; gap: 32px; align-items: center; margin-bottom: 40px; }
.intro h1 { font-size: clamp(2.6rem, 7vw, 4.2rem); }
.intro .lede { max-width: 38em; margin-bottom: 0; }
.intro-stats { margin: 0; }
.cards { list-style: none; padding: 0; margin: 0; display: grid; gap: 20px; }
.card { margin: 0; }
.card a { position: relative; display: flex; flex-direction: column; gap: 8px; height: 100%; padding: 26px 26px 22px;
  background: var(--card); border: 1px solid var(--line); border-radius: 14px; color: inherit; text-decoration: none;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s; }
.card a:hover { border-color: #b9cde3; box-shadow: 0 14px 30px -18px rgba(11, 37, 64, 0.35); transform: translateY(-2px); }
.card-img { display: block; width: calc(100% + 52px); max-width: none; height: auto; aspect-ratio: 16 / 9; object-fit: cover;
  margin: -26px -26px 14px; border-radius: 13px 13px 0 0; background: var(--navy); }
.cover { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; margin: 0 0 2em;
  border-radius: 14px; background: var(--navy); box-shadow: 0 24px 48px -28px rgba(11, 37, 64, 0.55); }
.card-stat { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; padding-bottom: 14px; margin-bottom: 6px;
  border-bottom: 1px solid var(--line); }
.card-stat strong { font: 800 2.4rem/1 'Bricolage Grotesque', Arial, sans-serif; color: var(--brand); letter-spacing: -0.03em; }
.card-stat small { color: var(--muted); font-size: 0.88rem; line-height: 1.35; }
.card-num { font: 800 0.85rem/1 'Bricolage Grotesque', Arial, sans-serif; color: var(--muted); letter-spacing: 0.08em; }
.card-title { font: 600 1.35rem/1.25 'Bricolage Grotesque', Arial, sans-serif; color: var(--navy); }
.card a:hover .card-title { color: var(--brand); }
.card small { color: var(--soft); font-size: 0.97rem; line-height: 1.55; }
.card small.meta { margin: auto 0 0; padding-top: 8px; color: var(--muted); font-size: 0.85rem; }

/* article */
.article-layout { display: grid; gap: 40px; }
.article-main { min-width: 0; max-width: 760px; }
.side { display: none; }
.side-title { margin: 0 0 10px; font-size: 0.75rem; font-weight: 500; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); }
.side ol { list-style: none; margin: 0 0 32px; padding: 0; font-size: 0.9rem; line-height: 1.4; }
.side li { margin: 0; }
.side a { display: block; padding: 6px 0 6px 12px; border-left: 2px solid var(--line); color: var(--soft); text-decoration: none; }
.side a:hover { color: var(--brand); border-left-color: var(--brand); }
.series a { display: grid; grid-template-columns: 26px 1fr; padding-left: 12px; }
.series span { font-weight: 600; color: var(--muted); }
.series li[aria-current="page"] a { color: var(--navy); font-weight: 600; border-left-color: var(--mint); }

/* components */
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 1.6em 0; }
.stat { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 16px 18px; }
.stat > strong { display: block; font: 800 2rem/1.1 'Bricolage Grotesque', Arial, sans-serif; color: var(--brand); letter-spacing: -0.02em; }
.stat > span { display: block; margin-top: 6px; color: var(--soft); font-size: 0.9rem; line-height: 1.4; }
.callout { margin: 1.6em 0; padding: 16px 20px; border-radius: 12px; background: #eef6ff; border: 1px solid #d4e5f8; }
.callout p:last-child, .callout ul:last-child { margin-bottom: 0; }
.callout-label { margin: 0 0 4px; font-size: 0.75rem; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase; color: var(--brand); }
.callout-fabricante { background: #fff6ec; border-color: #f6dfc4; }
.callout-fabricante .callout-label { color: #a0510f; }
.callout-ojo { background: #fff1f1; border-color: #f4d3d3; }
.callout-ojo .callout-label { color: #b3261e; }
.callout-pruebalo { background: linear-gradient(140deg, #060f1f 0%, #0b2540 55%, #072e28 100%); border-color: #0b2540; color: #fff; }
.callout-pruebalo .callout-label { color: var(--mint); }
.callout-pruebalo a { color: var(--mint); font-weight: 600; }
.callout-pruebalo a:focus-visible { outline-color: #fff; }
.callout-clave { background: #eafaf5; border-color: #c4ecdf; }
.callout-clave .callout-label { color: #0b6e55; }
.steps { list-style: none; counter-reset: step; padding: 0; margin: 1.6em 0; display: grid; gap: 12px; }
.steps li { counter-increment: step; position: relative; margin: 0; padding: 16px 18px 16px 56px; background: var(--card);
  border: 1px solid var(--line); border-radius: 12px; }
.steps li::before { content: counter(step); position: absolute; left: 16px; top: 16px; width: 26px; height: 26px; border-radius: 50%;
  background: var(--navy); color: #fff; font: 700 0.85rem/26px 'DM Sans', Arial, sans-serif; text-align: center; }
.steps li > strong { display: block; font-family: 'Bricolage Grotesque', Arial, sans-serif; color: var(--navy); }
.steps li > span { display: block; color: var(--soft); font-size: 0.95rem; line-height: 1.5; }
.chart { margin: 1.8em 0; padding: 20px 22px 14px; background: var(--card); border: 1px solid var(--line); border-radius: 14px; }
.chart figcaption { margin-bottom: 14px; }
.chart figcaption strong { display: block; font: 600 1.05rem/1.3 'Bricolage Grotesque', Arial, sans-serif; color: var(--navy); }
.chart figcaption span { display: block; margin-top: 2px; font-size: 0.85rem; color: var(--muted); }
.legend { list-style: none; display: flex; flex-wrap: wrap; gap: 6px 18px; margin: 0 0 12px; padding: 0; font-size: 0.85rem; color: var(--soft); }
.legend li { margin: 0; display: flex; align-items: center; gap: 6px; }
.sw { display: inline-block; width: 12px; height: 12px; border-radius: 3px; }
.s1 { background: var(--s1); } .s2 { background: var(--s2); } .s3 { background: var(--s3); }
.bar-rows { display: grid; gap: 12px; }
.bar-row { display: grid; grid-template-columns: minmax(7rem, 30%) 1fr; gap: 14px; align-items: center; }
.bar-label { font-size: 0.9rem; line-height: 1.3; color: var(--ink); }
.bars { display: grid; gap: 3px; min-width: 0; }
.bar-line { display: flex; align-items: center; gap: 8px; min-height: 22px; }
.bar-line .bar { display: block; height: 18px; width: calc(var(--w) * 0.78%); min-width: 2px; border-radius: 0 4px 4px 0; background: var(--s1); }
.bar-line .bar.s2 { background: var(--s2); } .bar-line .bar.s3 { background: var(--s3); }
.bar-line:hover .bar { filter: brightness(0.92); }
.val { font-size: 0.85rem; font-variant-numeric: tabular-nums; color: var(--ink); white-space: nowrap; }
.stack-bar { display: flex; gap: 2px; height: 28px; margin-bottom: 12px; }
.seg { display: block; width: calc(var(--w) * 1%); }
.seg:first-child { border-radius: 4px 0 0 4px; } .seg:last-child { border-radius: 0 4px 4px 0; }
.stack-total { margin: 0 0 6px; font-size: 0.9rem; color: var(--soft); }

.term { display: inline; position: relative; border-bottom: 1px dotted var(--brand); cursor: help; }
.term:focus-visible { outline: 2px solid var(--brand); outline-offset: 2px; border-radius: 2px; }
.term .term-def { display: none; position: absolute; left: 0; top: calc(100% + 8px); z-index: 20; width: max-content; max-width: 300px;
  padding: 10px 14px; border-radius: 10px; background: var(--navy); color: #fff; font: 400 0.88rem/1.5 'DM Sans', Arial, sans-serif;
  letter-spacing: 0; text-transform: none; box-shadow: 0 14px 30px -12px rgba(11, 37, 64, 0.55); }
.term:hover .term-def, .term:focus .term-def { display: block; }
@media (max-width: 760px) {
  .term .term-def { position: fixed; left: 16px; right: 16px; top: auto; bottom: 16px; width: auto; max-width: none; }
}
.pager { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin: 48px 0 16px; padding-top: 20px; border-top: 1px solid var(--line); }
.pager a { display: block; text-decoration: none; font: 600 1.05rem/1.35 'Bricolage Grotesque', Arial, sans-serif; }
.pager a:hover { text-decoration: underline; }
.pager small { display: block; font: 500 0.8rem/1.4 'DM Sans', Arial, sans-serif; color: var(--muted);
  text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 4px; }
.pager .next { grid-column: 2; text-align: right; }
.all { font-size: 0.95rem; }
.foot { max-width: 1160px; margin: 24px auto 0; padding: 24px 24px 48px; color: var(--muted); font-size: 0.85rem; border-top: 1px solid var(--line); }

@media (min-width: 760px) {
  .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .cards .card:first-child, .cards .card:last-child:nth-child(even) { grid-column: 1 / -1; }
  .cards .card:first-child .card-title, .cards .card:last-child:nth-child(even) .card-title { font-size: 1.7rem; }
}
@media (min-width: 980px) {
  .intro { grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); }
  .intro-stats { grid-template-columns: 1fr; }
  .cards .card:first-child:has(.card-img) a, .cards .card:last-child:nth-child(even):has(.card-img) a { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); column-gap: 36px;
    align-content: center; }
  .cards .card:first-child:has(.card-img) a > :not(.card-img), .cards .card:last-child:nth-child(even):has(.card-img) a > :not(.card-img) { grid-column: 2; }
  .cards .card:first-child:has(.card-img) .card-img, .cards .card:last-child:nth-child(even):has(.card-img) .card-img { grid-column: 1; grid-row: 1 / span 6; width: calc(100% + 26px); height: calc(100% + 48px);
    aspect-ratio: auto; margin: -26px 0 -22px -26px; border-radius: 13px 0 0 13px; }
  .cards .card:first-child .card-stat strong, .cards .card:last-child:nth-child(even) .card-stat strong { font-size: 3rem; }
}
@media (min-width: 1080px) {
  .article-layout { grid-template-columns: 240px minmax(0, 760px); gap: 64px; justify-content: center; }
  .side { display: block; position: sticky; top: 24px; align-self: start; max-height: calc(100vh - 48px); overflow-y: auto; padding-top: 8px; }
}
@media (max-width: 560px) {
  main { padding-top: 32px; }
  .pager { grid-template-columns: 1fr; }
  .pager .next { grid-column: 1; text-align: left; }
  .chart { padding: 16px 14px 10px; }
  .bar-row { grid-template-columns: 1fr; gap: 4px; }
}
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } .card a { transition: none; } }
"""


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "glossary.json"), encoding="utf-8") as file:
        glossary = json.load(file)
    built = build(os.path.join(here, "posts"), os.path.dirname(here), os.path.join(here, "covers"), glossary)
    print(f"blog: {len(built['es'])} posts in {', '.join(LANGS)}", file=sys.stderr)
