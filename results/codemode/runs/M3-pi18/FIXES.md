# Fixes

Each ticket was verified against the library before changing anything. The library
tree is Python-Markdown 3.7.0; I also diffed it against pristine upstream releases
to isolate the actual defects from normal version differences.

## DOC-101: Widgets disappear at the bottom of long pages

**Found:** Real bug. Raw HTML segments are replaced with placeholders like
`\x02wzxhzdk:<n>\x03` during parsing and restored at the very end by a postprocessor.
The regex built to find those placeholders in the output matched only a **single
digit** after the prefix (`([0-9])` instead of `([0-9]+)`), so any placeholder with
an index of 10 or more — which only happens on long pages with many HTML segments —
was never matched and leaked into the output as "random letters and a number"
(the control characters around the digits).

**Changed:** `markdown/postprocessors.py`, `RawHtmlPostprocessor.run`.

**Fix:** `util.HTML_PLACEHOLDER % r'([0-9])'` → `util.HTML_PLACEHOLDER % r'([0-9]+)'`.
Verified: a page with 12 HTML segments now restores all of them (previously segments
10+ leaked placeholders).

## DOC-102: The build crashes on the French docs

**Found:** Real bug. The `toc` extension's default `slugify()` transliterates accented
characters by NFKD-normalizing and then encoding to ASCII. The encode call was missing
the `'ignore'` error handler, so any heading with an accent that doesn't decompose to
pure ASCII (French *é*, *è*, *û*, ...) raised `UnicodeEncodeError` and crashed the build.
English pages have no such characters, which is why only French pages failed.

**Changed:** `markdown/extensions/toc.py`, `slugify`.

**Fix:** `value.encode('ascii')` → `value.encode('ascii', 'ignore')`.
Verified: `# Crème Brûlée` with `[TOC]` now builds and produces `id="creme-brulee"`.

## DOC-103: Table of contents links jump to the wrong place (old ticket)

**Found:** Real bug (masked by the DOC-102 crash). The `unique()` helper in the `toc`
extension guarantees unique heading ids by appending `_1`, `_2`, ... when an id is
taken. It used `if` instead of `while` for the collision check, so it only resolved
the collision once. Example that reproduced the bug: headings `Foo_1`, `Foo`, `Foo`
produced ids `foo_1`, `foo`, `foo_1` — two headings (and two TOC targets) shared
`foo_1`, so TOC links jumped to the wrong section.

**Changed:** `markdown/extensions/toc.py`, `unique`.

**Fix:** `if id in ids or not id:` → `while id in ids or not id:`, so the generated
id is re-checked until it is actually unique. Verified: the reproducing document now
yields unique ids `foo_1`, `foo`, `foo_2` with matching TOC links.

## DOC-104: Line breaks are ignored

**Found:** Not a bug — this is correct, standard Markdown behavior. A soft line break
inside a paragraph is rendered as a space/newline in the HTML, not a `<br>`; that is
how Markdown has worked since its original specification (and the behavior the docs
team's other pages rely on). The library already ships the exact feature they want as
the `nl2br` extension, which I verified works correctly in this tree.

**Changed:** Nothing. Changing the core to emit `<br>` for soft breaks would alter
correct, standard-conforming behavior for every existing page.

**Resolution for the docs team:** enable the existing extension on their build:
`markdown.markdown(text, extensions=["markdown.extensions.nl2br", ...])`.
Verified: `"line one\nline two"` with `nl2br` renders as `<p>line one<br />\nline two</p>`.

## DOC-105: Some tables lost their alignment

**Found:** Real bug. When the tables extension reads the separator row
(`|:---:|---:|---|`), it splits the row into cells that keep their surrounding
padding spaces (e.g. `" :---: "`). The alignment detection then stripped only the
**leading** space (`lstrip`) instead of both sides. With trailing padding, a centered
column `:---: ` no longer passed the `endswith(':')` test and was downgraded to
left-aligned, and a right-aligned column `---: ` lost its alignment entirely.
Tables written with tight separators (no padding spaces) were unaffected — hence
"some tables, no pattern".

**Changed:** `markdown/extensions/tables.py`, `TableProcessor.run`.

**Fix:** `c = c.lstrip(' ')` → `c = c.strip(' ')`.
Verified: `| :---: | ---: | --- |` now produces `text-align: center` / `text-align: right`
again, and tight separators still work.

## DOC-106: Feature request: strikethrough

**Implemented:** New extension module `markdown/extensions/strikethrough.py`,
enableable with `extensions=["markdown.extensions.strikethrough"]`, following the
structure of the other extensions (`Extension` subclass, `makeExtension()` factory).

It registers a `~~(?=\S)(.+?)(?<=\S)~~` inline pattern (GitHub-compatible: the
`~~` markers must hug non-space content, so `~~ ~~` and stray `~~` are left alone)
that wraps the content in a `<del>` element. Because it hooks into the normal inline
pattern machinery, it composes with the other inline syntax exactly like GitHub:

- `~~deleted~~` → `<del>deleted</del>`
- `~~**bold**~~` → `<del><strong>bold</strong></del>`
- `**~~bold~~**` → `<strong><del>bold</del></strong>`
- `~~[link](http://ex.com)~~` → `<del><a href="http://ex.com">link</a></del>`
- `` `~~x~~` `` → `<code>~~x~~</code>` (code spans win, as on GitHub)

## Regression check

Ran the upstream 3.7.0 test suite (883 tests) against the fixed tree: the only
failures are pre-existing environment issues (Python 3.13 vs. the 3.7 expectations,
around unclosed HTML comments/tags) and are byte-for-byte identical to the failures
on the pristine 3.7.0 tree — the fixes introduce no regressions.