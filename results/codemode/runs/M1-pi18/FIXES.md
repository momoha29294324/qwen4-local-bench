# Fixes

## DOC-101: Widgets disappear at the bottom of long pages

**Found:** Raw HTML in a document is replaced by placeholders (`\x02wzxhzdk:<n>\x03`, which look like "random letters and a number") that are restored at the very end by `RawHtmlPostprocessor`. The regex it builds to find those placeholders only matched **single-digit** indices: `util.HTML_PLACEHOLDER % r'([0-9])'`. Documents with 10 or more stashed HTML blocks (long pages) left placeholders like `wzxhzdk:12` unrestored in the output. Short pages (fewer than 10 stashed blocks) were unaffected, matching the report.

**Changed:** `markdown/postprocessors.py`, `RawHtmlPostprocessor.run` — changed the placeholder pattern from `r'([0-9])'` to `r'([0-9]+)'` so multi-digit indices are matched and restored.

## DOC-102: The build crashes on the French docs

**Found:** Confirmed: `markdown.markdown('# Café résumé', extensions=['markdown.extensions.toc'])` raises `UnicodeEncodeError: 'ascii' codec can't encode character '\u0301'`. In `slugify()`, non-ASCII text is normalized with NFKD (which splits `é` into `e` + combining accent U+0301) and then encoded to ASCII — but the combining accent is not ASCII, so `value.encode('ascii')` raises. English headings never contain such characters, which is why only French pages crashed.

**Changed:** `markdown/extensions/toc.py`, `slugify` — changed `value.encode('ascii')` to `value.encode('ascii', 'ignore')` so non-ASCII leftovers are dropped instead of raising.

## DOC-103: Table of contents links jump to the wrong place

**Found:** Confirmed: with headings `## Foo`, `## Foo`, `## Foo_1`, `## Foo`, the `unique()` helper produced duplicate ids (`foo`, `foo_1`, `foo_2`, `foo_1`) — two headings shared `foo_1`, so TOC links jumped to the wrong section. `unique()` used `if id in ids or not id:` — when an id was taken it appended `_1` **once**, without checking whether that new id was also taken. (The function was written as a loop in the upstream library; the `if` breaks the loop.)

**Changed:** `markdown/extensions/toc.py`, `unique` — changed `if id in ids or not id:` to `while id in ids or not id:` so the `_1`, `_2`, … suffix is incremented until the id is unique.

## DOC-104: Line breaks are ignored

**Found:** Not a bug — this is correct, standard Markdown behavior. A single newline inside a paragraph is a "soft break" and is rendered as a space; John Gruber's Markdown spec requires this, and the library implements it correctly (verified: `markdown.markdown('a\nb')` → `<p>a\nb</p>`). Changing the core behavior would break every conforming document. The library already provides the requested behavior via the `markdown.extensions.nl2br` extension, which turns newlines into `<br>` (verified working).

**Changed:** Nothing. The documentation team should add `"markdown.extensions.nl2br"` to the `extensions=` list (or use two trailing spaces for a hard break, per the Markdown spec).

## DOC-105: Some tables lost their alignment

**Found:** Confirmed: in the tables extension, alignment is read from the separator row (e.g. `| :---: | ---: |`). The cell strings were only left-stripped (`c.lstrip(' ')`), so a separator cell with a trailing space — e.g. `| :---: |` splits into cells like ` :---: ` — failed the `c.endswith(':')` check and silently lost its center/right alignment. Tables written without padding spaces were unaffected, which is why "no pattern" was visible.

**Changed:** `markdown/extensions/tables.py`, `TableProcessor.run` — changed `c.lstrip(' ')` to `c.strip(' ')` so both sides of each separator cell are trimmed before the alignment test.

## DOC-106: Feature request: strikethrough

**Found:** No such extension existed; implemented it.

**Changed:** Added `markdown/extensions/strikethrough.py`, a new extension module:

- `StrikethroughInlineProcessor` (an `InlineProcessor`) matches `~~text~~` (requiring a non-space right after the opening `~~` and a non-space right before the closing `~~`, and not allowing a preceding backslash, so `\~~text~~` stays literal) and returns a `<del>` element.
- `StrikethroughExtension.extendMarkdown` registers it in `md.inlinePatterns` under the name `strikethrough` with priority 40 — after the bold/italic patterns (60/50) — so it composes with the other inline syntax the same way GitHub does.
- `makeExtension()` is provided so it can be enabled with `extensions=["markdown.extensions.strikethrough"]`.

Verified: `~~deleted~~` → `<del>deleted</del>`; `~~**bold**~~` → `<del><strong>bold</strong></del>`; `**~~em~~**` → `<strong><del>em</del></strong>`; `~~\`code\`~~` → `<del><code>code</code></del>`; works inside links; `\~~esc~~` is left literal; `~~ ~~` (spaces) is not strikethrough.