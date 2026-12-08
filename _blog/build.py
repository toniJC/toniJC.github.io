"""Builds the blog at /blog from the Markdown posts in _blog/posts.

Each post is a pair of files, <slug>.es.md and <slug>.en.md, with a front matter of title, description, date
(YYYY-MM-DD) and order (its place in the series). The generator writes, per language, one page per post, an index and
an RSS feed, plus the shared stylesheet, and lists every blog page in the site's sitemap.xml. Spanish lives at /blog/
and English at /blog/en/.

Only the standard library: the Markdown is a small subset (headings, paragraphs, lists, quotes, fenced code, tables,
images, links, bold, italic and inline code), and raw HTML in a post is escaped, never passed through.

Run from the site root: python3 _blog/build.py"""
import datetime
import html
import math
import os
import re
import shutil
import sys

SITE = "https://tonijc.github.io"
LANGS = ("es", "en")
FIELDS = ("title", "description", "date", "order")
AUTHOR = "Antonio Junquera Criado"

TEXT = {
    "es": {
        "blog": "Blog", "cv": "CV", "bench": "Benchmark", "switch": "English", "switch_lang": "en",
        "kicker": "IA en local, con datos",
        "lede": ("Lo que he aprendido ejecutando modelos de IA en mi propio Mac: cómo funcionan por dentro, qué motor "
                 "usar para cada cosa y qué esperar de ellos, con números medidos en tareas .NET reales y no en "
                 "demos."),
        "minutes": "{n} min de lectura", "series": "Parte {n} de {total}", "next": "Siguiente", "prev": "Anterior",
        "all": "Todos los artículos", "feed": "RSS", "by": "Por",
        "footer": "Escrito por una persona; los datos salen del benchmark y de mis notas.",
        "months": ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                   "octubre", "noviembre", "diciembre"),
    },
    "en": {
        "blog": "Blog", "cv": "CV", "bench": "Benchmark", "switch": "Español", "switch_lang": "es",
        "kicker": "Local AI, with data",
        "lede": ("What I have learned running AI models on my own Mac: how they work inside, which engine to use for "
                 "what, and what to expect from them, with numbers measured on real .NET tasks rather than demos."),
        "minutes": "{n} min read", "series": "Part {n} of {total}", "next": "Next", "prev": "Previous",
        "all": "All articles", "feed": "RSS", "by": "By",
        "footer": "Written by a person; the data comes from the benchmark and my notes.",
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

    def row(values, tag):
        return "<tr>" + "".join(
            f"<{tag}{num if numeric[i] else ''}>{inline(value)}</{tag}>"
            for i, value in enumerate(values)) + "</tr>"

    rows = "\n".join(row(values, "td") for values in body)
    return (f'<div class="table-wrap"><table>\n<thead>{row(head, "th")}</thead>\n<tbody>\n{rows}\n</tbody>\n'
            f'</table></div>')


LIST_ITEM = re.compile(r"^(?:[-*]|\d+\.)\s+")


def markdown(text):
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
            out.append(f"<blockquote>{markdown(chr(10).join(quoted))}</blockquote>")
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


def parse(path):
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
    return {"title": meta["title"], "description": meta["description"],
            "date": datetime.date.fromisoformat(meta["date"]), "order": int(meta["order"]),
            "html": markdown(body), "minutes": reading_minutes(body)}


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
            posts[lang].append(dict(parse(paths[lang]), slug=slug))
    for lang in LANGS:
        posts[lang].sort(key=lambda post: (post["order"], post["slug"]))
    return posts


# --- Pages -----------------------------------------------------------------------------------------------------------

def base(lang):
    return "/blog/" if lang == "es" else "/blog/en/"


def url(lang, slug=None):
    return SITE + base(lang) + (f"{slug}/" if slug else "")


def long_date(date, lang):
    month = TEXT[lang]["months"][date.month - 1]
    return f"{date.day} de {month} de {date.year}" if lang == "es" else f"{month} {date.day}, {date.year}"


def e(value):
    return html.escape(str(value))


def page(lang, title, description, canonical, alternates, body, root, og_type="website"):
    """One page: head with canonical, hreflang and Open Graph; the site bar; the body; the footer. `root` is the
    relative path from the page to /blog/."""
    t = TEXT[lang]
    links = "".join(f'<link rel="alternate" hreflang="{code}" href="{href}">' for code, href in alternates.items())
    other = t["switch_lang"]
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
<meta property="og:image" content="{SITE}/images/principal.jpeg">
<meta name="twitter:card" content="summary">
<link rel="icon" href="/favicon.ico">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;1,9..40,400&display=swap">
<link rel="stylesheet" href="/blog/style.css">
</head>
<body>
<header class="bar">
<div class="bar-inner">
<a class="bar-name" href="/">{AUTHOR}</a>
<nav aria-label="{e(t['blog'])}">
<a href="/">{t['cv']}</a>
<a href="{base(lang)}" aria-current="{'page' if og_type == 'website' else 'false'}">{t['blog']}</a>
<a href="/bench/{'' if lang == 'es' else 'en/'}">{t['bench']}</a>
<a href="{alternates[other].replace(SITE, "")}" hreflang="{other}" lang="{other}">{t['switch']}</a>
</nav>
</div>
</header>
<main>
{body}
</main>
<footer class="foot">
<p>{t['footer']} · <a href="{root}feed.xml">{t['feed']}</a> · <a href="https://www.linkedin.com/in/antonio-junquera-criado-41988910a/" target="_blank" rel="noopener">LinkedIn</a></p>
</footer>
</body>
</html>
"""


def article(lang, posts, index):
    t, post = TEXT[lang], posts[index]
    total = len(posts)
    neighbours = []
    if index > 0:
        prev = posts[index - 1]
        neighbours.append(f'<a class="prev" href="../{prev["slug"]}/"><small>{t["prev"]}</small>{e(prev["title"])}</a>')
    if index + 1 < total:
        nxt = posts[index + 1]
        neighbours.append(f'<a class="next" href="../{nxt["slug"]}/"><small>{t["next"]}</small>{e(nxt["title"])}</a>')
    body = f"""<article class="post">
<p class="kicker"><a href="../">{t['blog']}</a> · {t['series'].format(n=index + 1, total=total)}</p>
<h1>{e(post['title'])}</h1>
<p class="meta">{t['by']} {AUTHOR} · <time datetime="{post['date'].isoformat()}">{long_date(post['date'], lang)}</time> · {t['minutes'].format(n=post['minutes'])}</p>
<p class="lede">{e(post['description'])}</p>
{post['html']}
</article>
<nav class="pager" aria-label="{e(t['all'])}">{''.join(neighbours)}</nav>
<p class="all"><a href="../">← {t['all']}</a></p>"""
    alternates = {code: url(code, post["slug"]) for code in LANGS}
    return page(lang, f"{post['title']} · {t['blog']}", post["description"], url(lang, post["slug"]), alternates,
                body, "../", og_type="article")


def index_page(lang, posts):
    t = TEXT[lang]
    items = "\n".join(
        f'<li><a href="{post["slug"]}/"><span class="num">{n:02d}</span><span><strong>{e(post["title"])}</strong>'
        f'<small>{e(post["description"])}</small><small class="meta">{long_date(post["date"], lang)} · '
        f'{t["minutes"].format(n=post["minutes"])}</small></span></a></li>'
        for n, post in enumerate(posts, start=1))
    body = f"""<section class="intro">
<p class="kicker">{t['kicker']}</p>
<h1>{t['blog']}</h1>
<p class="lede">{t['lede']}</p>
</section>
<ol class="posts">
{items}
</ol>"""
    alternates = {code: url(code) for code in LANGS}
    return page(lang, f"{t['blog']} · {t['kicker']} · {AUTHOR}", t["lede"], url(lang), alternates, body, "")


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
    """Replaces the blog entries of sitemap.xml with the current ones, each with its two language versions."""
    with open(path, encoding="utf-8") as file:
        text = file.read()
    text = re.sub(r"  <url><loc>https://tonijc\.github\.io/blog/.*?</url>\n", "", text)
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


def build(source, site):
    posts = load(source)
    out = os.path.join(site, "blog")
    if os.path.isdir(out):
        shutil.rmtree(out)
    for lang in LANGS:
        folder = out if lang == "es" else os.path.join(out, "en")
        for index, post in enumerate(posts[lang]):
            write(os.path.join(folder, post["slug"], "index.html"), article(lang, posts[lang], index))
        write(os.path.join(folder, "index.html"), index_page(lang, posts[lang]))
        write(os.path.join(folder, "feed.xml"), feed(lang, posts[lang]))
    write(os.path.join(out, "style.css"), STYLE)
    sitemap(os.path.join(site, "sitemap.xml"), posts)
    return posts


STYLE = """:root { --ink: #14202d; --soft: #4a5868; --muted: #5f6b78; --navy: #0b2540; --brand: #1d5ea8;
  --mint: #1de9b6; --line: #e3e9f0; --paper: #f9fbfd; --code: #eef3f8; }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; background: var(--paper); color: var(--ink); font: 400 1.0625rem/1.7 'DM Sans', Arial, sans-serif; }
a { color: var(--brand); text-underline-offset: 3px; }
a:focus-visible { outline: 2px solid var(--brand); outline-offset: 2px; border-radius: 2px; }
.bar { background: linear-gradient(140deg, #060f1f 0%, #0b2540 50%, #072e28 100%); color: #fff; }
.bar-inner { max-width: 1024px; margin: 0 auto; padding: 14px 20px; display: flex; flex-wrap: wrap; gap: 8px 24px;
  align-items: center; justify-content: space-between; }
.bar a { color: rgba(255, 255, 255, 0.72); text-decoration: none; }
.bar a:hover, .bar nav a[aria-current="page"] { color: #1de9b6; }
.bar .bar-name { color: #fff; }
.bar a:focus-visible { outline-color: #fff; }
.bar-name { font: 800 1.05rem/1.2 'Bricolage Grotesque', Arial, sans-serif; letter-spacing: -0.01em; }
.bar nav { display: flex; flex-wrap: wrap; gap: 4px 18px; font-weight: 500; }
main { max-width: 720px; margin: 0 auto; padding: 48px 20px 24px; }
h1, h2, h3, h4 { font-family: 'Bricolage Grotesque', Arial, sans-serif; color: var(--navy); letter-spacing: -0.02em;
  line-height: 1.15; text-wrap: balance; }
h1 { font-size: clamp(2rem, 5vw, 2.75rem); font-weight: 800; margin: 6px 0 12px; }
h2 { font-size: 1.6rem; font-weight: 800; margin: 2.2em 0 0.5em; }
h3 { font-size: 1.25rem; font-weight: 600; margin: 1.8em 0 0.4em; }
h4 { font-size: 1.05rem; font-weight: 600; margin: 1.5em 0 0.3em; }
h2, h3, h4 { scroll-margin-top: 16px; }
p, ul, ol, blockquote, pre, .table-wrap { margin: 0 0 1.1em; }
li { margin: 0.3em 0; }
.kicker { margin: 0; font-size: 0.8rem; font-weight: 500; letter-spacing: 0.12em; text-transform: uppercase;
  color: var(--muted); }
.kicker a { color: inherit; }
.meta { color: var(--muted); font-size: 0.9rem; margin-bottom: 1.4em; }
.lede { font-size: 1.2rem; line-height: 1.55; color: var(--soft); }
.post .lede { padding-bottom: 1.2em; border-bottom: 1px solid var(--line); }
blockquote { margin-left: 0; padding: 2px 0 2px 18px; border-left: 3px solid var(--mint); color: var(--soft); }
blockquote p:last-child { margin-bottom: 0; }
code { font: 0.88em/1.5 ui-monospace, 'SF Mono', Menlo, monospace; background: var(--code); padding: 0.1em 0.35em;
  border-radius: 4px; }
pre { background: var(--navy); color: #e6eef7; padding: 16px 18px; border-radius: 8px; overflow-x: auto; }
pre code { background: none; padding: 0; color: inherit; font-size: 0.85rem; }
.table-wrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: 0.93rem; line-height: 1.45; }
th, td { text-align: left; padding: 8px 12px 8px 0; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-weight: 500; color: var(--muted); font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.05em; }
.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
img { max-width: 100%; height: auto; border-radius: 8px; }
.posts { list-style: none; padding: 0; margin: 32px 0; border-top: 1px solid var(--line); }
.posts li { margin: 0; border-bottom: 1px solid var(--line); }
.posts a { display: grid; grid-template-columns: 44px 1fr; gap: 12px; padding: 20px 0; color: inherit;
  text-decoration: none; }
.posts a:hover strong { color: var(--brand); text-decoration: underline; text-underline-offset: 3px; }
.posts .num { font: 800 1.1rem/1.4 'Bricolage Grotesque', Arial, sans-serif; color: var(--brand); text-align: left; }
.posts strong { display: block; font: 600 1.25rem/1.3 'Bricolage Grotesque', Arial, sans-serif; color: var(--navy); }
.posts small { display: block; color: var(--soft); font-size: 0.97rem; margin-top: 4px; }
.posts small.meta { color: var(--muted); font-size: 0.85rem; margin: 6px 0 0; }
.pager { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin: 48px 0 16px; padding-top: 20px;
  border-top: 1px solid var(--line); }
.pager a { display: block; text-decoration: none; font: 600 1.05rem/1.35 'Bricolage Grotesque', Arial, sans-serif; }
.pager a:hover { text-decoration: underline; }
.pager small { display: block; font: 500 0.8rem/1.4 'DM Sans', Arial, sans-serif; color: var(--muted);
  text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 4px; }
.pager .next { grid-column: 2; text-align: right; }
.all { font-size: 0.95rem; }
.foot { max-width: 720px; margin: 0 auto; padding: 24px 20px 48px; color: var(--muted); font-size: 0.85rem;
  border-top: 1px solid var(--line); }
@media (max-width: 560px) {
  main { padding-top: 32px; }
  .pager { grid-template-columns: 1fr; }
  .pager .next { grid-column: 1; text-align: left; }
}
"""


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    built = build(os.path.join(here, "posts"), os.path.dirname(here))
    print(f"blog: {len(built['es'])} posts in {', '.join(LANGS)}", file=sys.stderr)
