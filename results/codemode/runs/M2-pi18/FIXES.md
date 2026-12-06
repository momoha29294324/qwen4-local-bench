# Fixes

I verified every claim against the source. To pin down the root causes I also
compared this tree against the upstream `markdown` 3.7 release (the version this
codebase is based on, per `docs/changelog.md`); the diffs below are exactly the
introduced regressions. Each fix was then reproduced/fixed and verified with
small scripts run against the local package.

## DOC-101: Widgets disappear at the bottom of long pages

**Found:** Real bug. Raw HTML is stashed during parsing and replaced back at the
end by `RawHtmlPostprocessor` using placeholders of the form
`\x02wzxhzdk:<index>\x03`. In `markdown/postprocessors.py`,
`RawHtmlPostprocessor.run()` built its match pattern with
`util.HTML_PLACEHOLDER % r'([0-9])'` — a **single digit**. Placeholders with a
two-digit index (i.e. the 10th+ stashed HTML block, which only happens on long
pages) were never matched, so they leaked into the output as the "random letters
and numbers" the docs team saw. Short pages (fewer than 10 HTML blocks) were
unaffected, matching the report.

**Changed:** `markdown/postprocessors.py`, `RawHtmlPostprocessor.run()` —
pattern changed from `([0-9])` to `([0-9]+)`.

**Verified:** A page with 12 inline-HTML spans now renders all 12; no leftover
`wzxhzdk:` placeholders.

## DOC-102: Build crashes on French docs

**Found:** Real bug. `markdown/extensions/toc.py`, `slugify()` normalizes the
heading text with NFKD (which splits `é` into `e` + a combining accent mark) and
then calls `value.encode('ascii')` **without** `'ignore'`, so any non-ASCII
character (French accents, etc.) raises `UnicodeEncodeError` and crashes the
build. English pages are pure ASCII, hence fine.

**Changed:** `markdown/extensions/toc.py`, `slugify()` — now uses
`value.encode('ascii', 'ignore').decode('ascii')`, so accents are dropped from
the slug instead of crashing.

**Verified:** `# Café résumé` with the `toc` extension now produces
`<h1 id="cafe-resume">Café résumé</h1>` without error.

## DOC-103: TOC links jump to the wrong place

**Found:** Real bug, in the same file. `markdown/extensions/toc.py`,
`unique()` de-duplicates generated heading ids by appending `_1`, `_2`, ... but
used `if id in ids or not id:` instead of `while`. When the incremented candidate
was *also* already taken (e.g. a heading slugs to `foo`, `foo` and `foo_1` are
both already used by earlier headings or explicit ids), the function returned a
**duplicate** id. Two headers then shared one id, so the TOC link for the later
header resolved to the first element with that id — "jumps to the wrong section".

**Changed:** `markdown/extensions/toc.py`, `unique()` — `if` changed to `while`,
so it keeps incrementing until the id is actually unique.

**Verified:** With headings `Foo`, `Foo`, an explicit `<p id="foo_1">`, and
another `Foo`, ids are now `foo`, `foo_1`, `foo_2` (previously the last heading
collided with `foo_1`).

## DOC-104: Line breaks are ignored

**Found:** Not a bug — correct behaviour. In standard Markdown (John Gruber's
spec, which this library implements), a single line break inside a paragraph is
rendered as a space; that is intentional and must not be changed. The library
already ships the exact feature requested as the `markdown.extensions.nl2br`
extension (GitHub-style hard breaks). I verified it works:
`markdown.markdown("line one\nline two", extensions=["markdown.extensions.nl2br"])`
→ `<p>line one<br />\nline two</p>`.

**Changed:** Nothing. The docs team should add
`"markdown.extensions.nl2br"` to their `extensions` list (their build already
uses `extensions=[...]`), which gives them line breaks on the page without
altering correct Markdown semantics for everyone else.

## DOC-105: Some tables lost their alignment

**Found:** Real bug. In `markdown/extensions/tables.py`,
`TableProcessor.run()` computes column alignment from the separator row cells
with `c.lstrip(' ')` instead of `c.strip(' ')`. Cells are split on pipes and are
*not* pre-stripped, so a separator cell written with spaces on both sides
(e.g. `| :---: |`) kept its trailing space; `c.endswith(':')` then failed and
the column silently lost its alignment. Tables written compactly (`|:---:|`)
still worked — which is why the docs team "couldn't see a pattern".

**Changed:** `markdown/extensions/tables.py`, `TableProcessor.run()` —
`c.lstrip(' ')` changed to `c.strip(' ')`.

**Verified:** `|:--- | :---: | ---: |` now yields
`text-align: left/center/right` styles, and the compact form still works.

## DOC-106: Feature request — strikethrough

**Implemented:** New extension module `markdown/extensions/strikethrough.py`,
enabled with `extensions=["markdown.extensions.strikethrough"]`.

- `StrikethroughInlineProcessor` (an `InlineProcessor`) matches
  `~~(?=\S)(.+?)(?<=\S)~~` and returns a `<del>` element. The flanking
  requirements (non-space after the opening `~~`, non-space before the closing
  `~~`) mirror GitHub's delimiter rules: `~~foo~~` strikes through, `~~ ~~` and
  `~single~` do not.
- Registered in `md.inlinePatterns` at priority 40 — after backticks/links/HTML
  (so `` `~~x~~` `` stays literal code and links are resolved first) and after
  the emphasis processors (so `~~**bold**~~` nests correctly). Because the inline
  tree processor re-processes the text inside returned elements, the content of
  a strikethrough span still goes through the other inline patterns.

**Verified** (all produce GitHub-style output):

| Input | Output |
|---|---|
| `~~deleted~~` | `<del>deleted</del>` |
| `~~**bold**~~` | `<del><strong>bold</strong></del>` |
| `**~~bold~~**` | `<strong><del>bold</del></strong>` |
| `~~*italic*~~` | `<del><em>italic</em></del>` |
| `~~[link](http://x.com)~~` | `<del><a href="http://x.com">link</a></del>` |
| `` `~~code~~` `` | `<code>~~code~~</code>` |
| `~single~`, `~~ ~~` | unchanged (not strikethrough) |