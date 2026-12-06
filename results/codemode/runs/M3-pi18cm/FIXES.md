# Fixes for the documentation team tickets

All fixes were verified by running the library directly (there is no test suite in this
folder). The library is Python-Markdown 3.7.0.

## DOC-101: Widgets disappear at the bottom of long pages

**Found:** Real bug, but not where the reporters thought. Raw HTML blocks (video embeds,
`<span>` badges, etc.) are replaced with placeholder codes of the form
`wzxhzdk:<number>` while the document is processed and restored at the very end by
`RawHtmlPostprocessor`. The regex used to find those placeholders only matched a
**single digit**: `HTML_PLACEHOLDER % r'([0-9])'`. On long pages more than 9 HTML
blocks get stashed, so every placeholder with a two-digit index (10, 11, ...) was never
matched and leaked into the output as the "random letters and number" the team saw.
Short pages never reached 10 stashed blocks, which is why they were fine.

**Changed:** `markdown/postprocessors.py`, `RawHtmlPostprocessor.run`:
`r'([0-9])'` → `r'([0-9]+)'`.

**Verified:** A 100-paragraph page with 15 stashed HTML blocks (spans + iframes) at the
end now renders all of them; no placeholder text remains in the output.

## DOC-102: The build crashes on the French docs

**Found:** Real bug in the TOC extension. `slugify()` converts header text to an ASCII
slug by stripping accents, but it encoded the string with plain `value.encode('ascii')`,
which raises `UnicodeEncodeError` for non-ASCII characters that NFKD normalization does
not decompose to pure ASCII (e.g. certain accented or special characters). English text
never hits this, French does.

**Changed:** `markdown/extensions/toc.py`, `slugify()`:
`value.encode('ascii').decode('ascii')` → `value.encode('ascii', 'ignore').decode('ascii')`,
so unencodable characters are dropped instead of crashing (this is also the upstream
behaviour: "Café été" → `cafe-ete`).

**Verified:** `markdown.markdown('# Café été', extensions=['markdown.extensions.toc'])`
no longer crashes and produces `<h1 id="cafe-ete">`.

## DOC-103: Table of contents links jump to the wrong place

**Found:** Real bug in the TOC extension, independent of DOC-102. `unique()` is supposed
to guarantee unique header ids by appending `_1`, `_2`, ... until the id is free, but
the loop had been changed from `while` to `if`, so the suffix was only incremented
**once**. With more than two headers of the same name (or a name that collides with an
existing `_1` id), duplicate ids were emitted; browsers then resolve `#overview`
links to the first match, so TOC entries jumped to the wrong section.

**Changed:** `markdown/extensions/toc.py`, `unique()`: `if id in ids or not id:` →
`while id in ids or not id:`.

**Verified:** A document with three `# Overview` headers plus `# Overview_1` now gets
unique ids `overview`, `overview_1`, `overview_2`, `overview_3`, and the TOC hrefs
match the header ids one-to-one.

## DOC-104: Line breaks are ignored

**Found:** Not a bug — this is correct, spec-compliant behaviour. In standard Markdown
(the original spec by John Gruber, which this library implements), a single newline inside
a paragraph is a "soft break" and is rendered as a space; only a blank line starts a new
paragraph, and a hard break requires two trailing spaces or a backslash. Changing the
default would break the documented Markdown semantics and every existing document.

The library already ships the exact feature the team wants: the **nl2br extension**
(`markdown/extensions/nl2br.py`), which renders every newline as `<br />`, like
GitHub-flavored Markdown. It is intact and working.

**Changed:** Nothing in the library. The fix for the docs team is to enable the extension:

```python
markdown.markdown(text, extensions=["markdown.extensions.nl2br", ...])
```

**Verified:** `markdown.markdown('line one\nline two')` keeps the soft break (per spec),
while with `extensions=['markdown.extensions.nl2br']` it outputs
`<p>line one<br />\nline two</p>`.

## DOC-105: Some tables lost their alignment

**Found:** Real bug in the tables extension. When parsing the separator row
(`| :--- | :---: | ---: |`), each cell is stripped before checking for leading/trailing
colons, but the code only **left**-stripped spaces (`c.lstrip(' ')`). Any separator cell
with trailing whitespace (e.g. `---: `) failed the `endswith(':')` check, so right- and
center-aligned columns silently fell back to left-aligned. Tables whose separator rows had
no stray spaces were unaffected — hence "no pattern" for the team.

**Changed:** `markdown/extensions/tables.py`, separator-row handling in
`TableProcessor`: `c.lstrip(' ')` → `c.strip(' ')`.

**Verified:** Tables with `| :--- | :---: | ---: |` (with and without trailing spaces in
the separator row) now produce `text-align: center` / `text-align: right` on the right
columns.

## DOC-106: Feature request: strikethrough

**Found:** Feature did not exist; implemented it.

**Changed:** Added a new extension module `markdown/extensions/strikethrough.py`:

- `StrikethroughInlineProcessor` matches `~~text~~` (regex
  `~~(?=\S)(.+?)(?<=\S)~~`, i.e. the tildes must hug non-space characters, like GitHub)
  and wraps the content in a `<del>` element.
- `StrikethroughExtension` registers the pattern in `md.inlinePatterns` at priority 75
  (after links/code/HTML, before emphasis), so it composes with the other inline syntax.

Enable it with `extensions=["markdown.extensions.strikethrough"]`. It is off by default,
so documents without the extension are unaffected.

**Verified** (all render as expected, matching GitHub):

- `~~deleted~~` → `<del>deleted</del>`
- `~~**bold**~~` → `<del><strong>bold</strong></del>`
- `~~*em*~~` → `<del><em>em</em></del>`
- `~~[link](http://x.com)~~` → `<del><a href="http://x.com">link</a></del>`
- `~~`code`~~` → `<del><code>code</code></del>`
- `~~ not strike~~`, `~~strike~~ not ~~, `a ~ b ~ c`, lone `~~` are left untouched.
- Works in combination with the toc, tables and strikethrough extensions enabled together.
