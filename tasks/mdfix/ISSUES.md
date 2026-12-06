# Tickets from the documentation team

Our documentation site is built with the Markdown library in this folder (`markdown/`, used as `markdown.markdown(text, extensions=["markdown.extensions.toc", ...])`). The docs team sent these tickets. They are written by non-developers: they describe what they saw, sometimes from memory, and they may be wrong about the cause.

## DOC-101: Widgets disappear at the bottom of long pages

On our longest pages (the employee handbook, the API reference), some of the embedded HTML near the end of the page (video embeds, little `<span class="badge">` labels, copyright signs) is replaced by a short code. I didn't keep the exact text, it looked like random letters and a number. Short pages are always fine.

## DOC-102: The build crashes on the French docs

Since the update, building any French page with the `markdown.extensions.toc` extension crashes. English pages build fine.

## DOC-103: Table of contents links jump to the wrong place (old ticket)

A few months ago someone said that on long pages, clicking some entries in the table of contents jumps to the wrong section. Nobody could check it since then, because of DOC-102.

## DOC-104: Line breaks are ignored

When I write two lines one under the other in a paragraph, the page shows them on a single line. Please fix the library so a line break in the text is a line break on the page.

## DOC-105: Some tables lost their alignment

Since the update, some of our tables lost their column alignment: columns we marked as centered or right-aligned come out left-aligned or not aligned at all. Other tables are still fine. We couldn't see a pattern.

## DOC-106: Feature request: strikethrough

We need `~~deleted text~~` to render as `<del>deleted text</del>`, like on GitHub. Please add it as a new extension module `markdown/extensions/strikethrough.py` (so we can enable it with `extensions=["markdown.extensions.strikethrough"]`, like the other extensions). It must work together with the other inline syntax (bold, italic, links, inline code) the same way GitHub does.
