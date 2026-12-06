# Fixes

## 1. Wrong job time for sites with non-zero timezone minutes (e.g. +05:30, +05:45, -03:30)

- **File/function:** `tomlkit/_utils.py`, `parse_rfc3339()`
- **Cause:** When computing the UTC offset from the hour/minute parts of a
  timezone designator, the minutes were subtracted instead of added:
  `timedelta(seconds=hour_offset * 3600 - minute_offset * 60)`.
  Timezones with zero minutes (+01:00, -05:00, Z) were unaffected, but
  +05:30 became +04:30, +05:45 became +04:15, -03:30 became -02:30, etc.
- **Fix:** Changed the sign to `+` so the offset is
  `hour_offset * 3600 + minute_offset * 60` (the existing sign handling for
  negative offsets still applies).

## 2. Firmware files with hex literals containing underscores fail to load

- **File/function:** `tomlkit/parser.py`, `_parse_number()`
- **Cause:** When stripping underscores from numeric literals, the regex
  required the characters surrounding an underscore to match the digit class
  of the number's base. For hexadecimal the class was `[0-9]`, so an
  underscore between two hex letters (e.g. `0xDEAD_BEEF`) was not stripped,
  the literal still contained `_`, and the parser rejected it with
  "Invalid value". `tomllib` accepts these fine.
- **Fix:** Use `[0-9a-f]` as the digit class for hex literals so underscores
  between hex digits are stripped like for the other bases.

## 3. Windows network paths written by the tool come back corrupted

- **File/function:** `tomlkit/_utils.py`, `escape_string()`
- **Cause:** The scan loop advanced the index by one extra character after a
  successful match (`i += seq_len` inside the loop, then an unconditional
  `i += 1` afterwards). For single-character escape sequences such as
  `\\`, this skipped the character immediately following an escaped
  backslash. In `\\\\fileserver\\builds\\nightly` the second backslash of the
  leading `\\\\` pair was never escaped and was emitted raw, so the written
  file contained `\\\\\\fileserver...`; re-parsing turned that into
  `\\` + form-feed (\f) + `ileserver...` — the invisible control character and
  wrong path start reported by ops. Single-backslash paths like
  `C:\\builds` were unaffected because no two escape characters are adjacent.
- **Fix:** Only advance the index when no escape sequence matched at the
  current position (`break` after a match, `else: i += 1`), so consecutive
  backslashes are each escaped correctly.

## 4. Deleting a host from a commented multi-line array removes the wrong one

- **File/function:** `tomlkit/items.py`, `Array._reindex()`
- **Cause:** `_index_map` maps logical list indices to positions in the
  internal `_value` group list, and must skip comment-only groups. Those
  groups store a `Null()` placeholder as their value, but the skip condition
  was `if v.value is None`, which is false for a `Null()` instance. Every
  comment-only group was therefore counted as a list element, shifting all
  indices. `del doc["cluster"]["hosts"][i]` then deleted the wrong group, so
  the saved file kept the "removed" host and lost a different one. Arrays
  without comments have no `Null` groups, which is why they behaved correctly.
- **Fix:** Skip groups whose value is `None` **or** a `Null` instance when
  building the index map, so logical indices line up with the actual values.
