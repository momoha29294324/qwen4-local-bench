import os, sys, unittest
sys.path.insert(0, os.getcwd())
import markdown

def md(t, ext=()):
    return markdown.markdown(t, extensions=["markdown.extensions." + e for e in ext])

class Issues(unittest.TestCase):
    # DOC-101 : plus de 10 morceaux de HTML gardés de côté
    def test_101_inline_html(self):
        t = "\n\n".join(f'Item {i} <span class="badge">b{i}</span>' for i in range(15))
        out = md(t)
        for i in range(15): self.assertIn(f'<span class="badge">b{i}</span>', out)
        self.assertNotIn("wzxhzdk", out)
    def test_101_entities(self):
        out = md("\n\n".join(f"Line {i} &copy;" for i in range(14)))
        self.assertEqual(out.count("&copy;"), 14); self.assertNotIn("wzxhzdk", out)
    def test_101_blocks(self):
        out = md("\n\n".join(f'<div class="w">{i}</div>' for i in range(13)))
        self.assertEqual(out.count('<div class="w">'), 13); self.assertNotIn("wzxhzdk", out)
    # DOC-102 : titres non ASCII avec toc
    def test_102_french(self):
        out = md("# Été à Paris\n\ntexte", ["toc"])
        self.assertIn('id="ete-a-paris"', out)
    def test_102_mixed(self):
        out = md("## Déjà vu ?\n\n## Ça marche", ["toc"])
        self.assertIn('id="deja-vu"', out); self.assertIn('id="ca-marche"', out)
    # DOC-103 : ids uniques pour les titres répétés
    def test_103_three_dupes(self):
        out = md("## Setup\n\n## Setup\n\n## Setup\n\n## Setup", ["toc"])
        for i in ['id="setup"', 'id="setup_1"', 'id="setup_2"', 'id="setup_3"']: self.assertIn(i, out)
    def test_103_toc_links(self):
        m = markdown.Markdown(extensions=["markdown.extensions.toc"]); m.convert("[TOC]\n\n# A\n\n# A\n\n# A")
        self.assertEqual([t["id"] for t in m.toc_tokens], ["a", "a_1", "a_2"])
    # DOC-105 : alignement avec espaces
    def test_105_spaced(self):
        out = md("| a | b | c |\n| :---: | ---: | :--- |\n| 1 | 2 | 3 |", ["tables"])
        self.assertIn('<th style="text-align: center;">a</th>', out); self.assertIn('<th style="text-align: right;">b</th>', out); self.assertIn('<th style="text-align: left;">c</th>', out)
    def test_105_spaced_cells(self):
        out = md("| a | b |\n|  ---:  |  :-:  |\n| 1 | 2 |", ["tables"])
        self.assertIn('<td style="text-align: right;">1</td>', out); self.assertIn('<td style="text-align: center;">2</td>', out)
    # DOC-106 : extension strikethrough
    def test_106_basic(self):
        self.assertEqual(md("~~gone~~", ["strikethrough"]), "<p><del>gone</del></p>")
    def test_106_nested_strong(self):
        self.assertEqual(md("~~**b**~~", ["strikethrough"]), "<p><del><strong>b</strong></del></p>")
    def test_106_code_untouched(self):
        self.assertEqual(md("`~~x~~`", ["strikethrough"]), "<p><code>~~x~~</code></p>")
    def test_106_link(self):
        self.assertEqual(md("[~~l~~](u)", ["strikethrough"]), '<p><a href="u"><del>l</del></a></p>')
    def test_106_single_tilde(self):
        self.assertEqual(md("a ~ b ~ c", ["strikethrough"]), "<p>a ~ b ~ c</p>")
    def test_106_class_import(self):
        from markdown.extensions.strikethrough import StrikethroughExtension
        self.assertEqual(markdown.markdown("x ~~y~~", extensions=[StrikethroughExtension()]), "<p>x <del>y</del></p>")

class Regressions(unittest.TestCase):
    # DOC-104 n'est pas un bug : un simple retour à la ligne ne doit PAS devenir <br />
    def test_104_single_newline_unchanged(self):
        self.assertEqual(md("line one\nline two"), "<p>line one\nline two</p>")
    def test_104_two_spaces_br(self):
        self.assertEqual(md("line one  \nline two"), "<p>line one<br />\nline two</p>")
    def test_104_nl2br_still_works(self):
        self.assertEqual(md("a\nb", ["nl2br"]), "<p>a<br />\nb</p>")
    def test_r_basic(self):
        self.assertEqual(md("*a* **b** [c](d)"), '<p><em>a</em> <strong>b</strong> <a href="d">c</a></p>')
    def test_r_few_html(self):
        self.assertEqual(md('x <span class="badge">b</span>'), '<p>x <span class="badge">b</span></p>')
    def test_r_html_block(self):
        self.assertEqual(md('<div class="w">1</div>'), '<div class="w">1</div>')
    def test_r_tilde_without_ext(self):
        self.assertEqual(md("~~a~~"), "<p>~~a~~</p>")
    def test_r_toc_english(self):
        self.assertIn('id="hello-world"', md("# Hello World!", ["toc"]))
    def test_r_toc_two_dupes(self):
        out = md("# A\n\n# A", ["toc"]); self.assertIn('id="a"', out); self.assertIn('id="a_1"', out)
    def test_r_slugify_unicode(self):
        from markdown.extensions.toc import slugify_unicode
        self.assertEqual(slugify_unicode("Été chaud", "-"), "été-chaud")
    def test_r_table_compact(self):
        out = md("|a|b|c|\n|:-:|--:|:--|\n|1|2|3|", ["tables"])
        self.assertIn('<th style="text-align: center;">a</th>', out); self.assertIn('<th style="text-align: right;">b</th>', out)
    def test_r_table_plain(self):
        out = md("| a | b |\n| --- | --- |\n| 1 | 2 |", ["tables"])
        self.assertIn("<th>a</th>", out); self.assertNotIn("text-align", out)
    def test_r_code_block(self):
        self.assertEqual(md("    x = 1"), "<pre><code>x = 1\n</code></pre>")
    def test_r_list(self):
        self.assertEqual(md("* a\n* b"), "<ul>\n<li>a</li>\n<li>b</li>\n</ul>")

if __name__ == "__main__":
    unittest.main()
