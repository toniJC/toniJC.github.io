"""Tests for the blog generator: the Markdown subset, the post loader and the built site."""
import datetime
import os
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET

import build


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


def post(title, date, order, body="Texto.", description="Resumen.", extra=""):
    return f"---\ntitle: {title}\ndescription: {description}\ndate: {date}\norder: {order}\n{extra}---\n{body}\n"


class MarkdownTests(unittest.TestCase):
    def test_headings_get_anchor_ids(self):
        self.assertEqual(build.markdown("## Qué es la caché KV"),
                         '<h2 id="que-es-la-cache-kv">Qué es la caché KV</h2>')

    def test_paragraphs_join_lines_and_split_on_blank_lines(self):
        self.assertEqual(build.markdown("uno\ndos\n\ntres"), "<p>uno dos</p>\n<p>tres</p>")

    def test_inline_formatting(self):
        html = build.markdown("**negrita**, *cursiva*, `a<b>` y [enlace](https://example.com/a?b=1&c=2)")
        self.assertEqual(html, '<p><strong>negrita</strong>, <em>cursiva</em>, <code>a&lt;b&gt;</code> y '
                               '<a href="https://example.com/a?b=1&amp;c=2" target="_blank" rel="noopener">enlace</a></p>')

    def test_code_spans_keep_markdown_characters(self):
        self.assertEqual(build.markdown("`**no**` y `[x](y)`"), "<p><code>**no**</code> y <code>[x](y)</code></p>")

    def test_external_links_open_in_a_new_tab_and_internal_links_do_not(self):
        html = build.markdown("[a](https://x.org) [b](/bench/)")
        self.assertIn('<a href="https://x.org" target="_blank" rel="noopener">a</a>', html)
        self.assertIn('<a href="/bench/">b</a>', html)

    def test_raw_html_is_escaped(self):
        self.assertEqual(build.markdown("<script>x</script> & más"), "<p>&lt;script&gt;x&lt;/script&gt; &amp; más</p>")

    def test_lists(self):
        self.assertEqual(build.markdown("- uno\n- **dos**"), "<ul>\n<li>uno</li>\n<li><strong>dos</strong></li>\n</ul>")
        self.assertEqual(build.markdown("1. uno\n2. dos"), "<ol>\n<li>uno</li>\n<li>dos</li>\n</ol>")

    def test_list_items_continue_on_indented_lines(self):
        self.assertEqual(build.markdown("- uno\n  sigue\n- dos"), "<ul>\n<li>uno sigue</li>\n<li>dos</li>\n</ul>")

    def test_blockquote(self):
        self.assertEqual(build.markdown("> cita\n> larga"), "<blockquote><p>cita larga</p></blockquote>")

    def test_fenced_code_is_escaped_verbatim(self):
        self.assertEqual(build.markdown("```bash\nls <dir> **x**\n```"),
                         '<pre><code class="language-bash">ls &lt;dir&gt; **x**</code></pre>')

    def test_table_with_alignment(self):
        html = build.markdown("| Modelo | tok/s |\n|---|---:|\n| `a` | 120 |")
        self.assertEqual(html, '<div class="table-wrap"><table>\n<thead><tr><th>Modelo</th>'
                               '<th class="num">tok/s</th></tr></thead>\n<tbody>\n<tr><td data-label="Modelo"><code>a</code></td>'
                               '<td class="num" data-label="tok/s">120</td></tr>\n</tbody>\n</table></div>')

    def test_image(self):
        self.assertEqual(build.markdown("![Gráfica](img/a.png)"),
                         '<p><img src="img/a.png" alt="Gráfica" loading="lazy"></p>')


class ComponentTests(unittest.TestCase):
    def test_single_series_chart_has_bars_and_values_without_repeating_them_in_a_table(self):
        html = build.markdown("```chart\ntitle: Generación\nunit: tok/s\nsource: Mi medición\nMLX | 76.5\nOllama | 48.6\n```")
        self.assertIn('<figure class="chart"', html)
        self.assertIn("<strong>Generación</strong>", html)
        self.assertIn("style=\"--w:100.0\"", html)
        self.assertIn("style=\"--w:63.5\"", html)
        self.assertIn("76,5 tok/s", html)
        self.assertIn("Mi medición", html)
        self.assertIn("48,6 tok/s", html)
        self.assertNotIn("<details", html)
        self.assertNotIn("<table", html)
        self.assertNotIn('class="legend"', html)

    def test_chart_numbers_follow_the_language(self):
        html = build.markdown("```chart\ntitle: T\nunit: tok/s\nA | 2631\n```", "en")
        self.assertIn("2,631 tok/s", html)
        self.assertIn("2.631 tok/s", build.markdown("```chart\ntitle: T\nunit: tok/s\nA | 2631\n```"))

    def test_two_series_chart_has_a_legend_and_a_fixed_max(self):
        html = build.markdown("```chart\ntitle: T\nunit: %\nmax: 100\nseries: GGUF, MLX\nCercanía | 94 | 67\n```")
        self.assertIn('class="legend"', html)
        self.assertIn('class="bar s1" style="--w:94.0"', html)
        self.assertIn('class="bar s2" style="--w:67.0"', html)
        self.assertIn("94 %", html)

    def test_stats(self):
        self.assertEqual(build.markdown("```stats\n2x | más rápido\n```"),
                         '<div class="stats"><div class="stat"><strong>2x</strong><span>más rápido</span></div></div>')

    def test_callout_labels_follow_the_language(self):
        es = build.markdown("```callout medido\nUn **dato**.\n```")
        self.assertEqual(es, '<aside class="callout callout-medido"><p class="callout-label">Lo que medí</p>'
                             "<p>Un <strong>dato</strong>.</p></aside>")
        self.assertIn("What I measured", build.markdown("```callout medido\nx\n```", "en"))

    def test_steps(self):
        self.assertEqual(build.markdown("```steps\nPropone | El borrador\nVerifica | El grande\n```"),
                         '<ol class="steps"><li><strong>Propone</strong><span>El borrador</span></li>'
                         "<li><strong>Verifica</strong><span>El grande</span></li></ol>")

    def test_stack_shows_each_part_and_the_total(self):
        html = build.markdown("```stack\ntitle: Memoria\nunit: GB\nPesos | 16\nCaché KV | 4\n```")
        self.assertIn('class="seg s1" style="--w:80.0"', html)
        self.assertIn('class="seg s2" style="--w:20.0"', html)
        self.assertIn("20 GB", html)
        self.assertIn('class="legend"', html)


class LoadTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def test_front_matter_is_read(self):
        write(os.path.join(self.dir, "motores.es.md"), post("Motores", "2026-12-08", 3, body="## Hola"))
        write(os.path.join(self.dir, "motores.en.md"), post("Engines", "2026-12-08", 3, body="## Hi"))
        posts = build.load(self.dir)
        self.assertEqual(posts["es"][0]["title"], "Motores")
        self.assertEqual(posts["en"][0]["slug"], "motores")
        self.assertEqual(posts["es"][0]["order"], 3)
        self.assertIn('<h2 id="hola">', posts["es"][0]["html"])

    def test_quoted_values_lose_their_quotes(self):
        write(os.path.join(self.dir, "q.es.md"), post('"Motores: LM Studio"', "2026-12-08", 1))
        write(os.path.join(self.dir, "q.en.md"), post("Engines: LM Studio", "2026-12-08", 1))
        posts = build.load(self.dir)
        self.assertEqual(posts["es"][0]["title"], "Motores: LM Studio")
        self.assertEqual(posts["en"][0]["title"], "Engines: LM Studio")

    def test_a_fence_inside_a_paragraph_is_an_error(self):
        write(os.path.join(self.dir, "f.es.md"), post("F", "2026-12-08", 1, body="Texto. ```chart\nA | 1\n```"))
        write(os.path.join(self.dir, "f.en.md"), post("F", "2026-12-08", 1))
        with self.assertRaisesRegex(ValueError, "f.es.md: line 1: a fence must start its own line"):
            build.load(self.dir)

    def test_a_post_without_its_translation_is_an_error(self):
        write(os.path.join(self.dir, "solo.es.md"), post("Solo", "2026-12-08", 1))
        with self.assertRaisesRegex(ValueError, "solo: missing en"):
            build.load(self.dir)

    def test_a_missing_field_is_an_error(self):
        write(os.path.join(self.dir, "a.es.md"), "---\ntitle: A\ndate: 2026-12-08\norder: 1\n---\nx\n")
        write(os.path.join(self.dir, "a.en.md"), post("A", "2026-12-08", 1))
        with self.assertRaisesRegex(ValueError, "a.es.md: missing description"):
            build.load(self.dir)

    def test_posts_sort_by_order(self):
        for slug, order in (("b", 2), ("a", 1)):
            for lang in ("es", "en"):
                write(os.path.join(self.dir, f"{slug}.{lang}.md"), post(slug, "2026-12-08", order))
        self.assertEqual([p["slug"] for p in build.load(self.dir)["es"]], ["a", "b"])

    def test_reading_time_rounds_up(self):
        self.assertEqual(build.reading_minutes("palabra " * 221), 2)
        self.assertEqual(build.reading_minutes("x"), 1)


    def test_a_try_it_callout_invites_the_reader(self):
        self.assertIn('<aside class="callout callout-pruebalo"><p class="callout-label">Pruébalo tú</p>',
                      build.markdown("```callout pruebalo\nHaz la cuenta.\n```"))
        self.assertIn('<p class="callout-label">Try it yourself</p>', build.markdown("```callout pruebalo\nDo it.\n```", "en"))

class GlossaryTests(unittest.TestCase):
    TERM = ('<span class="term" tabindex="0" aria-describedby="term-moe">MoE'
            '<span class="term-def" role="tooltip" id="term-moe">Mezcla de expertos.</span></span>')

    def test_only_the_first_occurrence_gets_the_definition(self):
        self.assertEqual(build.gloss("<p>Un modelo MoE y otro MoE.</p>", {"MoE": "Mezcla de expertos."}),
                         f"<p>Un modelo {self.TERM} y otro MoE.</p>")

    def test_headings_links_code_and_figures_are_left_alone(self):
        text = ('<h2 id="moe">MoE</h2><p><a href="#">MoE</a> <code>MoE</code></p>'
                '<figure class="chart"><span>MoE</span></figure><p>Un MoE.</p>')
        out = build.gloss(text, {"MoE": "Mezcla de expertos."})
        self.assertEqual(out.count('class="term"'), 1)
        self.assertTrue(out.endswith(f"<p>Un {self.TERM}.</p>"))

    def test_matches_ignore_case_and_plurals_and_prefer_the_longest_term(self):
        out = build.gloss("<p>La Caché KV guarda tokens.</p>", {"caché": "A", "caché KV": "B", "token": "C"})
        self.assertIn('aria-describedby="term-cache-kv">Caché KV<span class="term-def" role="tooltip" '
                      'id="term-cache-kv">B</span></span>', out)
        self.assertIn('>tokens<span class="term-def" role="tooltip" id="term-token">C</span>', out)
        self.assertNotIn("term-cache\"", out)

    def test_a_definition_is_never_glossed_again(self):
        out = build.gloss("<p>Usa MLX con GGUF.</p>", {"MLX": "Un framework.", "GGUF": "Formato de MLX."})
        self.assertEqual(out.count('class="term"'), 2)
        self.assertIn('id="term-gguf">Formato de MLX.</span>', out)


    def test_component_styles_do_not_reach_into_glossary_terms(self):
        self.assertEqual(re.findall(r"\.(?:stat|steps) (?:span|strong)\b", build.STYLE), [])
        self.assertIn(".term .term-def {", build.STYLE)

class BuildTests(unittest.TestCase):
    def setUp(self):
        self.src = tempfile.mkdtemp()
        self.site = tempfile.mkdtemp()
        write(os.path.join(self.site, "sitemap.xml"),
              '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
              'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n  <url><loc>https://tonijc.github.io/</loc></url>\n'
              '</urlset>\n')
        for slug, order, es, en in (("uno", 1, "Primero", "First"), ("dos", 2, "Segundo", "Second")):
            alt = "cover_alt: Una portada\n" if slug == "uno" else ""
            write(os.path.join(self.src, f"{slug}.es.md"), post(es, "2026-12-0" + str(order), order, extra=alt))
            write(os.path.join(self.src, f"{slug}.en.md"), post(en, "2026-12-0" + str(order), order))
        self.covers = tempfile.mkdtemp()
        for name in ("uno.webp", "uno-640.webp", "uno.jpg"):
            write(os.path.join(self.covers, name), "img")
        build.build(self.src, self.site, self.covers)

    def read(self, *parts):
        with open(os.path.join(self.site, *parts), encoding="utf-8") as file:
            return file.read()

    def test_article_pages_in_both_languages(self):
        es, en = self.read("letra-pequena", "uno", "index.html"), self.read("letra-pequena", "en", "uno", "index.html")
        self.assertIn('<html lang="es">', es)
        self.assertIn("<h1>Primero</h1>", es)
        self.assertIn('<html lang="en">', en)
        self.assertIn("<h1>First</h1>", en)
        self.assertIn('hreflang="en" href="https://tonijc.github.io/letra-pequena/en/uno/"', es)
        self.assertIn('<link rel="canonical" href="https://tonijc.github.io/letra-pequena/uno/">', es)
        self.assertIn("1 de diciembre de 2026", es)
        self.assertIn("December 1, 2026", en)

    def test_article_has_a_table_of_contents(self):
        write(os.path.join(self.src, "uno.es.md"), post("Primero", "2026-12-01", 1, body="## Uno\n\n## Dos\n\n## Tres"))
        build.build(self.src, self.site, self.covers)
        page = self.read("letra-pequena", "uno", "index.html")
        self.assertIn('<nav class="toc"', page)
        self.assertIn('<a href="#dos">Dos</a>', page)

    def test_index_card_shows_the_post_stat(self):
        write(os.path.join(self.src, "uno.es.md"), post("Primero", "2026-12-01", 1).replace(
            "order: 1", "order: 1\nstat: 2x\nstat_label: más rápido"))
        build.build(self.src, self.site, self.covers)
        index = self.read("letra-pequena", "index.html")
        self.assertIn('<span class="card-stat"><strong>2x</strong>', index)
        self.assertIn("más rápido", index)

    def test_article_links_to_the_next_one(self):
        self.assertIn('href="../dos/"', self.read("letra-pequena", "uno", "index.html"))

    def test_index_lists_posts_in_order(self):
        index = self.read("letra-pequena", "index.html")
        self.assertLess(index.index("Primero"), index.index("Segundo"))
        self.assertIn('href="uno/"', index)
        self.assertIn('href="/letra-pequena/en/" hreflang="en"', index)

    def test_feed_is_valid_rss(self):
        feed = ET.fromstring(self.read("letra-pequena", "feed.xml"))
        items = feed.findall("./channel/item")
        self.assertEqual([item.findtext("title") for item in items], ["Segundo", "Primero"])
        self.assertEqual(items[0].findtext("link"), "https://tonijc.github.io/letra-pequena/dos/")
        ET.fromstring(self.read("letra-pequena", "en", "feed.xml"))

    def test_sitemap_gets_the_blog_once(self):
        build.build(self.src, self.site, self.covers)
        sitemap = self.read("sitemap.xml")
        ET.fromstring(sitemap)
        self.assertEqual(sitemap.count("<loc>https://tonijc.github.io/letra-pequena/uno/</loc>"), 1)
        self.assertEqual(sitemap.count("<loc>https://tonijc.github.io/letra-pequena/en/</loc>"), 1)
        self.assertIn("<loc>https://tonijc.github.io/</loc>", sitemap)

    def test_the_old_blog_entries_leave_the_sitemap(self):
        path = os.path.join(self.site, "sitemap.xml")
        old = "  <url><loc>https://tonijc.github.io/blog/uno/</loc></url>\n"
        write(path, self.read("sitemap.xml").replace("</urlset>", old + "</urlset>"))
        build.build(self.src, self.site, self.covers)
        self.assertNotIn("tonijc.github.io/blog/", self.read("sitemap.xml"))

    def test_the_section_is_called_the_small_print(self):
        build.build(self.src, self.site, self.covers)
        self.assertIn("<h1>La letra pequeña</h1>", self.read("letra-pequena", "index.html"))
        self.assertIn("<h1>The Small Print</h1>", self.read("letra-pequena", "en", "index.html"))

    def test_a_post_with_a_cover_shows_it(self):
        article, index = self.read("letra-pequena", "uno", "index.html"), self.read("letra-pequena", "index.html")
        self.assertIn('<img class="cover" src="/letra-pequena/covers/uno.webp" alt="Una portada"', article)
        self.assertIn('srcset="/letra-pequena/covers/uno-640.webp 640w, /letra-pequena/covers/uno.webp 1280w"', index)
        self.assertIn('<meta property="og:image" content="https://tonijc.github.io/letra-pequena/covers/uno.jpg">', article)
        self.assertTrue(os.path.exists(os.path.join(self.site, "letra-pequena", "covers", "uno-640.webp")))

    def test_a_post_without_a_cover_has_no_image(self):
        self.assertNotIn("<img", self.read("letra-pequena", "dos", "index.html"))

    def test_articles_explain_glossary_terms_but_feeds_do_not(self):
        build.build(self.src, self.site, self.covers, {"es": {"texto": "Una definición."}, "en": {}})
        self.assertIn('class="term"', self.read("letra-pequena", "uno", "index.html"))
        self.assertNotIn("term-def", self.read("letra-pequena", "feed.xml"))

    def test_a_part_zero_keeps_its_number_and_the_rest_keep_theirs(self):
        write(os.path.join(self.src, "cero.es.md"), post("Cero", "2026-12-08", 0))
        write(os.path.join(self.src, "cero.en.md"), post("Zero", "2026-12-08", 0))
        build.build(self.src, self.site, self.covers)
        self.assertIn("Parte 0 de 2", self.read("letra-pequena", "cero", "index.html"))
        self.assertIn("Parte 1 de 2", self.read("letra-pequena", "uno", "index.html"))
        index = self.read("letra-pequena", "index.html")
        self.assertLess(index.index('<span class="card-num">00</span>'), index.index('<span class="card-num">01</span>'))
        self.assertIn("<span>00</span>Cero", self.read("letra-pequena", "dos", "index.html"))

    def test_a_post_dated_in_the_future_waits_and_links_to_it_stay_plain_text(self):
        write(os.path.join(self.src, "uno.es.md"), post("Primero", "2026-12-01", 1, body="Lee [la parte 3](../tres/#datos)."))
        write(os.path.join(self.src, "tres.es.md"), post("Tercero", "2026-12-20", 3))
        write(os.path.join(self.src, "tres.en.md"), post("Third", "2026-12-20", 3))
        build.build(self.src, self.site, self.covers, today=datetime.date(2026, 12, 10))
        self.assertFalse(os.path.exists(os.path.join(self.site, "letra-pequena", "tres")))
        self.assertFalse(os.path.exists(os.path.join(self.site, "letra-pequena", "en", "tres")))
        uno = self.read("letra-pequena", "uno", "index.html")
        self.assertIn("Lee la parte 3.", uno)
        self.assertNotIn("../tres/", uno)
        self.assertIn("Parte 1 de 3", uno)
        self.assertNotIn("Tercero", self.read("letra-pequena", "index.html"))
        self.assertNotIn("Tercero", self.read("letra-pequena", "feed.xml"))
        self.assertNotIn("/tres/", self.read("sitemap.xml"))
        build.build(self.src, self.site, self.covers, today=datetime.date(2026, 12, 20))
        self.assertIn('href="../tres/#datos"', self.read("letra-pequena", "uno", "index.html"))
        self.assertIn("Tercero", self.read("letra-pequena", "index.html"))

    def test_the_header_matches_the_benchmark_header(self):
        es, en = self.read("letra-pequena", "uno", "index.html"), self.read("letra-pequena", "en", "index.html")
        self.assertIn('<a class="site-back" href="/">← Antonio Junquera Criado · CV</a>', es)
        self.assertIn('<a href="/letra-pequena/" aria-current="false">La letra pequeña</a>', es)
        self.assertIn('<a href="/letra-pequena/en/" aria-current="page">The Small Print</a>', en)
        self.assertIn('<a href="/bench/en/">Benchmark</a>', en)
        self.assertIn('<a href="/#sobre-mi">Sobre mí</a><a href="/#ia">IA</a><a href="/#experiencia">Experiencia</a>'
                      '<a href="/bench/">Benchmark</a><a href="/letra-pequena/" aria-current="false">La letra pequeña</a>', es)
        self.assertIn('<a href="/?lang=en#sobre-mi">About</a><a href="/?lang=en#ia">AI</a>'
                      '<a href="/?lang=en#experiencia">Experience</a>', en)
        self.assertIn('<a class="site-back" href="/?lang=en">', en)
        self.assertIn('<div class="lang-toggle" role="group" aria-label="Idioma"><a href="/letra-pequena/uno/" '
                      'hreflang="es" lang="es" aria-current="true">ES</a><a href="/letra-pequena/en/uno/" '
                      'hreflang="en" lang="en">EN</a></div>', es)

    def test_the_rss_link_opens_a_page_that_explains_how_to_subscribe(self):
        es, en = self.read("letra-pequena", "rss", "index.html"), self.read("letra-pequena", "en", "rss", "index.html")
        self.assertIn('<code id="feed-url">https://tonijc.github.io/letra-pequena/feed.xml</code>', es)
        self.assertIn('https://feedly.com/i/subscription/feed%2Fhttps%3A%2F%2Ftonijc.github.io%2Fletra-pequena%2Ffeed.xml', es)
        self.assertIn('<code id="feed-url">https://tonijc.github.io/letra-pequena/en/feed.xml</code>', en)
        self.assertIn('<a href="../rss/">RSS</a>', self.read("letra-pequena", "uno", "index.html"))
        self.assertIn('<a href="rss/">RSS</a>', self.read("letra-pequena", "index.html"))

    def test_a_removed_post_disappears(self):
        os.remove(os.path.join(self.src, "dos.es.md"))
        os.remove(os.path.join(self.src, "dos.en.md"))
        build.build(self.src, self.site, self.covers)
        self.assertFalse(os.path.exists(os.path.join(self.site, "letra-pequena", "dos")))
        self.assertNotIn("/letra-pequena/dos/", self.read("sitemap.xml"))


if __name__ == "__main__":
    unittest.main()
