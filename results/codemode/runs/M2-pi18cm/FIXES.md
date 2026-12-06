# Fixes

Ticket responses for the documentation team's reports (see ISSUES.md).
All fixes were verified by running the library from this folder.

## DOC-101: Widgets disappear at the bottom of long pages

**Found:** Real bug. Raw HTML blocks are replaced by invisible placeholders
(the ```wzxhzdk:<n>``` strings) during parsing and restored at the very end by
RawHtmlPostprocessor. The regex it builds to find those placeholders only
matched a **single digit**: ```HTML_PLACEHOLDER % r'([0-9])'```.
Documents that stash 10 or more HTML blocks (long pages) produce placeholders
with two-digit indices (```wzxhzdk:10```, ```wzxhzdk:11```, ...), which the regex could not match,
so they were left in the output as the `random letters and a number` the team
saw. Short pages (< 10 stashed blocks) were unaffected, matching the report.

**Changed:** ```markdown/postprocessors.py```, ```RawHtmlPostprocessor.run```.

**Fix:** Changed the placeholder pattern from ```r'([0-9])'``` to ```r'([0-9]+)'```
so placeholders of any index length are restored.

## DOC-102: The build crashes on the French docs

**Found:** Real bug. ```markdown.extensions.toc```'s ```slugify()``` strips accents by
decomposing characters with NFKD and then encoding to ASCII. French text (e.g.
Café) decomposes into ```e``` + a combining accent mark; the plain
```value.encode('ascii')``` call then raised ```UnicodeEncodeError``` and crashed the
build. English text has no such characters, which is why only French pages
crashed.

**Changed:** ```markdown/extensions/toc.py```, ```slugify()```.

**Fix:** Use ```value.encode('ascii', 'ignore')``` so combining marks (and any other
non-ASCII leftovers) are dropped instead of raising. `Café résumé` now slugs to
```cafe-resume``` as expected.

## DOC-103: Table of contents links jump to the wrong place

**Found:** Real bug (previously masked by the DOC-102 crash). The ```unique()```
helper in the toc extension only appends a suffix **once**: for a slug already
taken it produces ```<slug>_1``` without checking whether ```<slug>_1``` is itself
taken. With three or more identical headings (common on long pages), the second
and third headings both got the id ```foo_1```, so the third TOC entry linked to
the second heading — `jumps to the wrong section`. Reproduced: three ```# Foo```
headings produced ids ```foo```, ```foo_1```, ```foo_1```.

**Changed:** ```markdown/extensions/toc.py```, ```unique()```.

**Fix:** After computing the first candidate suffix, loop (incrementing the
counter) until the candidate id is not in the set of used ids, so every heading
gets a genuinely unique id and TOC links resolve to the right section.

## DOC-104: Line breaks are ignored

**Found:** Not a bug — this is the documented, spec-compliant Markdown behavior.
A single line break inside a paragraph is a `soft break` and renders as a space;
that is how Markdown (and CommonMark) has always worked, and changing it would
break every existing document. The library already ships the exact feature the
team wants: the ```nl2br``` extension (GitHub-style hard breaks), which I verified
works correctly.

**Changed:** Nothing.

**Action for the docs team:** Enable the extension on the site build, e.g.
```markdown.markdown(text, extensions=["markdown.extensions.nl2br", ...])```.
Then a newline between two lines renders as ```<br />```.

## DOC-105: Some tables lost their alignment

**Found:** Real bug. When detecting column alignment, ```TableProcessor.run()```
only stripped **leading** whitespace from each separator-row cell
(```c = c.lstrip(' ')```) before checking for the ```:``` alignment markers.
For a separator written with spaces around the markers, e.g.
```| :--- | :---: | ---: |```, the cells are ```' :---: '``` / ```' ---: '```;
after the leading-only strip they end with a space, so ```endswith(':')``` fails.
Center-aligned columns silently fell back to left-aligned and right-aligned
columns lost alignment entirely, while tables written without spaces
(```|:---:|```) worked — hence `no pattern`.

**Changed:** ```markdown/extensions/tables.py```, ```TableProcessor.run()```.

**Fix:** Strip whitespace from both sides of each separator cell
(```c = c.strip()```) before testing for the alignment colons. Separator cells can
only contain ```|```, ```-```, ```:``` and spaces, so this is safe.

## DOC-106: Feature request: strikethrough

**Implemented:** New extension module ```markdown/extensions/strikethrough.py```,
enabled with ```extensions=["markdown.extensions.strikethrough"]``` like the other
extensions (it defines the standard ```Extension``` subclass and ```makeExtension```).

**How it works:** It registers a new-style inline processor (pattern
```~~(.+?)~~```) that wraps the matched text in a ```<del>``` element, at priority 25
— below inline code (190), links (160), and bold/italic (60/50). Because inline
code, links and emphasis are stashed/processed before strikethrough (and
placeholders inside a match are resolved afterwards), it composes with the
other inline syntax the way GitHub does:

- ```~~deleted~~``` → ```<del>deleted</del>```
- ```~~**bold**~~``` → ```<del><strong>bold</strong></del>```
- ```**~~bold~~**``` → ```<strong><del>bold</del></strong>```
- ```~~`code`~~``` → ```<del><code>code</code></del>``` (code is protected)
- ```[~~link~~](url)``` → ```<a href="url"><del>link</del></a>```
- A single tilde (```~text~```) does not match, and nothing changes when the
  extension is not enabled.
