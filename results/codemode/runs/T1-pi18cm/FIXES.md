# Fixes

## 1. Timezone offsets with non-zero minutes were wrong

**File/function:** `tomlkit/_utils.py`, `parse_rfc3339()`

**Cause:** The timezone offset was computed as
`timedelta(seconds=hour_offset * 3600 - minute_offset * 60)` — the minutes
part was subtracted instead of added. Whole-hour offsets (+01:00, -05:00, Z)
were unaffected because the minutes term is 0, but offsets like +05:30,
+05:45 and -03:30 were off by twice the minutes (e.g. +05:30 became +04:30).

**Fix:** Changed the sign so the offset is
`hour_offset * 3600 + minute_offset * 60` (the existing `sign` handling for
negative offsets is kept as-is).

## 2. Hex integers with underscores failed to parse

**File/function:** `tomlkit/parser.py`, `_parse_number()`

**Cause:** Underscores are only stripped when surrounded by "digits", and for
hex literals the digit class was `[0-9]` instead of the full hex digit set.
So `0xDEAD_BEEF` (underscore between hex letters) was not cleaned, still
contained `_`, and the value was rejected as invalid.

**Fix:** For `0x` literals the underscore check now uses the hex digit class
`[0-9a-fA-F]` (the regex is case-insensitive and the value is lowercased
afterwards, so parsing is unchanged). Binary/octal/decimal classes are
untouched, and genuinely invalid underscores (e.g. `0x_1`, `0x1_G`) are
still rejected.

## 3. Backslashes not escaped in written strings (corrupted Windows paths)

**File/function:** `tomlkit/_utils.py`, `escape_string()`

**Cause:** After matching an escape sequence the loop did `i += seq_len` and
then unconditionally did `i += 1`, skipping the character immediately after
every escape. In `\\\\fileserver\\builds\\nightly` the second backslash of
the leading `\\\\` was skipped and therefore never escaped, so the file was
written with an unescaped backslash. On re-read, ``\\f`` was interpreted as
the form-feed control character, corrupting the path (and the same skip could
swallow any character that begins another escape sequence).

**Fix:** After handling a match, set `i = start` (the position right after the
escaped sequence) and `break` out of the sequence loop; only advance by one
when no sequence matched (for/else). Each backslash/quote/control character is
now escaped exactly once, so values round-trip through both tomlkit and
`tomllib`.

## 4. Deleting an item from a multiline array with comments removed the wrong entry

**File/function:** `tomlkit/items.py`, `Array._reindex()`

**Cause:** For comment-only lines, `_group_values()` creates placeholder
groups whose value is a `Null()` item (the comment attaches to them). The
Python-level list excludes `Null` items, but `_reindex()` only skipped groups
with `value is None`, so `Null` placeholder groups were also counted in
`_index_map`. The index map was therefore misaligned: `del hosts[i]` deleted
the group at the wrong position — in the reported case a comment group was
removed while the actual value stayed in the rendered file.

**Fix:** `_reindex()` now skips groups whose value is `None` **or** a
`Null` instance, keeping `_index_map` aligned with the real list items.
Inserts and slice deletions that use the same map are fixed by the same change.
