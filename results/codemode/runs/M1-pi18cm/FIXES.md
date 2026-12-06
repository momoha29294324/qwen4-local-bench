# FIXES

Fixes for the tickets in `ISSUES.md`. Each claim was reproduced/verified against the library
source before changing anything. Only real bugs were changed; fixes are minimal.

## DOC-101: Widgets disappear at the bottom of long pages — FIXED (real bug)

**Found:** Raw HTML (inline HTML spans, block divs, etc.) is stashed during parsing and replaced
by placeholders like `\x02wzxhzdk:<n>\x03`, which a postprocessor swaps back for the real HTML
at the end. In `markdown/postprocessors.py`, `RawHtmlPostprocessor.run()` built its matching
regex with `util.HTML_PLACEHOLDER % r'([0-9])'` — a **single digit**. Any placeholder with an
index of 10 or more (i.e. any document that stashes 10+ HTML blocks, which long pages do) was
never matched and stayed in the output as the "random letters and a number" the team saw
(reproduced: 15 stashed spans left `wzxhzdk:10`-style garbage in the output).

**Changed:** `markdown/postprocessors.py`, `RawHtmlPostprocessor.run()`:
regex pattern `r'([0-9])'` → `r'([0-9]+)'` (matches the upstream implementation).

## DOC-102: The build crashes on the French docs — FIXED (real bug)

**Found:** With `markdown.extensions.toc` enabled, any heading containing non-ASCII characters
crashed with `UnicodeEncodeError: 'ascii' codec can't encode character '\u0301'`. The default
`slugify()` in `markdown/extensions/toc.py` normalizes the heading with NFKD (which splits
`é` into `e` + combining accent) and then called `value.encode('ascii')` **without** the
`'ignore'` error handler, so the combining marks raised. English headings are pure ASCII,
which is why only French pages crashed.

**Changed:** `markdown/extensions/toc.py`, `slugify()`:
`value.encode('ascii').decode('ascii')` → `value.encode('ascii', 'ignore').decode('ascii')`
(combining marks are dropped, `Café` → `cafe`, matching upstream).

## DOC-103: Table of contents links jump to the wrong place — FIXED (real bug)

**Found:** `unique()` in `markdown/extensions/toc.py` (which assigns unique heading ids like
`foo`, `foo_1`, `foo_2`…) used an `if` where a loop is needed: when a generated id was already
taken, it appended the suffix only **once**. Reproduced with `# Foo / # Foo / # Foo_1 / # Foo`:
the fourth heading got id `foo_1` — a duplicate of the second heading — so its TOC entry jumped
to the wrong section. (This was only observable once DOC-102 was fixed.)

**Changed:** `markdown/extensions/toc.py`, `unique()`: `if id in ids or not id:` →
`while id in ids or not id:` so suffixes are appended until the id is unique (matches upstream).

## DOC-104: Line breaks are ignored — NOT A BUG (no change)

**Found:** Verified the library behaves correctly and exactly as standard Markdown specifies:

- `a  \nb` (two trailing spaces) → `<p>a<br />\nb</p>` — a hard break works.
- `a\nb` (single newline) → `<p>a\nb</p>` — a soft break, i.e. one line of text. This is
  Gruber's Markdown spec and is why the docs team's two-lines-in-a-paragraph source renders
  on one line.

Making single newlines render as `<br>` would change the meaning of every existing document
(paragraphs would no longer wrap as prose), so this is correct behaviour that must not be
changed. The reporter should end lines with two spaces (or use a blank line for a new
paragraph) — or enable the bundled `nl2br` extension if they truly want every newline to
become `<br>`.

**Changed:** nothing.

## DOC-105: Some tables lost their alignment — FIXED (real bug)

**Found:** In `markdown/extensions/tables.py`, `TableProcessor.run()` computed each column's
alignment from the separator row with `c = c.lstrip(' ')`, which only removed **leading**
spaces. For a separator cell like `' :---: '` (spaces around the colons — very common, e.g.
`| :--- | :---: | ---: |`), the trailing space made `endswith(':')` fail, so centered columns
fell through to `left` and right-aligned columns (`' ---: '`) got **no** alignment at all —
exactly the reported symptom. Tables written without spaces around the colons were unaffected,
which is why the team saw "no pattern". Reproduced before the fix: all columns came out
left-aligned; after: correct left/center/right.

**Changed:** `markdown/extensions/tables.py`, `TableProcessor.run()`:
`c = c.lstrip(' ')` → `c = c.strip(' ')` (matches upstream).

## DOC-106: Feature request: strikethrough — IMPLEMENTED

**Added:** new extension module `markdown/extensions/strikethrough.py`:

- `STRIKETHROUGH_RE = r'~~(.+?)~~'` and `StrikethroughInlineProcessor`, an
  `InlineProcessor` that returns a `<del>` element whose text is the matched content.
- `StrikethroughExtension.extendMarkdown()` registers it in `md.inlinePatterns` under the
  name `strikethrough` at priority 65 — after the backtick/link/autolink/inline-HTML
  processors (which must run first) and before the emphasis processors, so the inline tree
  processor recursively processes the content of the `<del>` element like any other inline
  element.
- Also registered the `strikethrough` entry point in `pyproject.toml`
  (`[project.entry-points.'markdown.extensions']`), like the other extensions.

Enable with `extensions=["markdown.extensions.strikethrough"]`. Verified GitHub-like behaviour:

- `~~deleted~~` → `<del>deleted</del>`
- `~~**bold**~~` → `<del><strong>bold</strong></del>`, `~~*em*~~` → `<del><em>em</em></del>`
- `~~`code`` → `<del><code>code</code></del>`
- `~~[link](url)~~` → `<del><a href="url">link</a></del>`
- `**~~both~~**` → `<strong><del>both</del></strong>`; multiple spans per line work;
  without the extension `~~` stays literal.
