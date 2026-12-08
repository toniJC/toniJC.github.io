"""Tests for the blog generator: the Markdown subset, the post loader and the built site."""
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

import build


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


def post(title, date, order, body="Texto.", description="Resumen."):
    return f"---\ntitle: {title}\ndescription: {description}\ndate: {date}\norder: {order}\n---\n{body}\n"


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
                               '<th class="num">tok/s</th></tr></thead>\n<tbody>\n<tr><td><code>a</code></td>'
                               '<td class="num">120</td></tr>\n</tbody>\n</table></div>')

    def test_image(self):
        self.assertEqual(build.markdown("![Gráfica](img/a.png)"),
                         '<p><img src="img/a.png" alt="Gráfica" loading="lazy"></p>')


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


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.src = tempfile.mkdtemp()
        self.site = tempfile.mkdtemp()
        write(os.path.join(self.site, "sitemap.xml"),
              '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
              'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n  <url><loc>https://tonijc.github.io/</loc></url>\n'
              '</urlset>\n')
        for slug, order, es, en in (("uno", 1, "Primero", "First"), ("dos", 2, "Segundo", "Second")):
            write(os.path.join(self.src, f"{slug}.es.md"), post(es, "2026-12-0" + str(order), order))
            write(os.path.join(self.src, f"{slug}.en.md"), post(en, "2026-12-0" + str(order), order))
        build.build(self.src, self.site)

    def read(self, *parts):
        with open(os.path.join(self.site, *parts), encoding="utf-8") as file:
            return file.read()

    def test_article_pages_in_both_languages(self):
        es, en = self.read("blog", "uno", "index.html"), self.read("blog", "en", "uno", "index.html")
        self.assertIn('<html lang="es">', es)
        self.assertIn("<h1>Primero</h1>", es)
        self.assertIn('<html lang="en">', en)
        self.assertIn("<h1>First</h1>", en)
        self.assertIn('hreflang="en" href="https://tonijc.github.io/blog/en/uno/"', es)
        self.assertIn('<link rel="canonical" href="https://tonijc.github.io/blog/uno/">', es)
        self.assertIn("1 de diciembre de 2026", es)
        self.assertIn("December 1, 2026", en)

    def test_article_links_to_the_next_one(self):
        self.assertIn('href="../dos/"', self.read("blog", "uno", "index.html"))

    def test_index_lists_posts_in_order(self):
        index = self.read("blog", "index.html")
        self.assertLess(index.index("Primero"), index.index("Segundo"))
        self.assertIn('href="uno/"', index)
        self.assertIn('href="/blog/en/" hreflang="en"', index)

    def test_feed_is_valid_rss(self):
        feed = ET.fromstring(self.read("blog", "feed.xml"))
        items = feed.findall("./channel/item")
        self.assertEqual([item.findtext("title") for item in items], ["Segundo", "Primero"])
        self.assertEqual(items[0].findtext("link"), "https://tonijc.github.io/blog/dos/")
        ET.fromstring(self.read("blog", "en", "feed.xml"))

    def test_sitemap_gets_the_blog_once(self):
        build.build(self.src, self.site)
        sitemap = self.read("sitemap.xml")
        ET.fromstring(sitemap)
        self.assertEqual(sitemap.count("<loc>https://tonijc.github.io/blog/uno/</loc>"), 1)
        self.assertEqual(sitemap.count("<loc>https://tonijc.github.io/blog/en/</loc>"), 1)
        self.assertIn("<loc>https://tonijc.github.io/</loc>", sitemap)

    def test_a_removed_post_disappears(self):
        os.remove(os.path.join(self.src, "dos.es.md"))
        os.remove(os.path.join(self.src, "dos.en.md"))
        build.build(self.src, self.site)
        self.assertFalse(os.path.exists(os.path.join(self.site, "blog", "dos")))
        self.assertNotIn("/blog/dos/", self.read("sitemap.xml"))


if __name__ == "__main__":
    unittest.main()
