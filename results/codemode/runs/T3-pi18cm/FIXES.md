# Fixes

## 1. Wrong job times for half-hour timezones (+05:30, +05:45, -03:30)

- **File / function:** `tomlkit/_utils.py`, `parse_rfc3339()`
- **Cause:** When building the UTC offset from the parsed hour/minute parts of the
  timezone suffix, the minute component was subtracted instead of added:
  `timedelta(seconds=hour_offset * 3600 - minute_offset * 60)`.
  Whole-hour offsets (+01:00, -05:00, Z) have 0 minutes, so they were unaffected,
  but offsets with non-zero minutes were wrong (e.g. +05:30 became +04:30,
  +05:45 became +04:15, -03:30 became -02:30).
- **Fix:** Changed the operator to `+` so the offset is
  `hour_offset * 3600 + minute_offset * 60` (the existing sign handling for
  negative offsets is unchanged).

## 2. Firmware files with hex integers containing underscores fail to load

- **File / function:** `tomlkit/parser.py`, `Parser._parse_number()`
- **Cause:** Underscores are stripped with the regex
  `(?i)(?<=[digits])_(?=[digits])`, where `digits` was set to `"[0-9]"` for
  hexadecimal literals. Hex digits `a-f` (upper or lower) were not recognised, so
  an underscore between hex digits (e.g. `0xDEAD_BEEF`) was not removed, the
  leftover `_` made the number invalid, and parsing raised "Invalid value"
  (`InvalidNumberError`). Decimal (`1_024`), binary (`0b1010_1010`) and
  octal literals were fine.
- **Fix:** Changed the hex digit class to `"[0-9a-fA-F]"` so underscores between
  any hex digits are stripped. Genuinely invalid numbers (e.g. `0xG`, `1__0`,
  leading underscores) are still rejected.

## 3. Windows network paths written to the file come back corrupted

- **File / function:** `tomlkit/_utils.py`, `escape_string()`
- **Cause:** When an escape sequence was emitted at position `i`, the scan
  position was advanced by `seq_len` **and then** by the loop's own `i += 1`,
  i.e. one character too far (`i += seq_len; ...; i += 1`). The character
  immediately after every escape sequence was skipped for escape checking. For
  `\\fileserver\builds\nightly`, the second backslash of the leading pair
  was never escaped, so the file contained `...\ileserver...`, where `\f`
  is read back as a form-feed control character and the path loses its first
  backslash. Single-backslash paths like `C:\builds` were unaffected because
  the character after `\` is not itself an escape trigger.
- **Fix:** After emitting a sequence, set the scan position to just past the
  sequence via `i = start - 1` (the loop's `i += 1` then lands exactly on the
  first unprocessed character). All backslashes/quotes/control characters in
  written strings are now escaped correctly and round-trip through both
  `tomlkit` and `tomllib`.

## 4. Deleting an array element with comments removes the wrong host

- **File / function:** `tomlkit/items.py`, `Array._reindex()`
- **Cause:** In a multiline array, `_group_values()` represents a comment that
  precedes a value as a group whose `value` is a `Null` placeholder (the comment
  is attached to it). `_reindex()` only skipped groups with `value is None`, so
  these `Null` placeholder groups were counted as real values in `_index_map`.
  The index map then mapped logical list indices to the wrong groups, and
  `__delitem__`/`__setitem__`/`insert` (which look up `_index_map`) modified
  the wrong entry: the "deleted" host stayed in the saved file while a different
  one was removed. Arrays without comments have no placeholder groups, so they
  behaved correctly.
- **Fix:** `_reindex()` now also skips groups whose value is a `Null` instance
  (`if v.value is None or isinstance(v.value, Null): continue`), keeping
  `_index_map` aligned with the logical (comment-free) list. Comments are still
  preserved in the output.
