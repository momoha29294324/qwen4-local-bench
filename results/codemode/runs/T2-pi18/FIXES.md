# Fixes

## 1. Sites with half-hour/45-minute timezones run at the wrong time

- **File/function:** `tomlkit/_utils.py`, `parse_rfc3339()`
- **Cause:** When building the `timedelta` for a numeric UTC offset, the
  minute component was subtracted instead of added:
  `timedelta(seconds=hour_offset * 3600 - minute_offset * 60)`.
  Offsets with a zero minute part (`+01:00`, `-05:00`, `Z`) were unaffected,
  which is why only Mumbai (`+05:30`), Kathmandu (`+05:45`) and St. John's
  (`-03:30`) broke (e.g. `+05:30` was parsed as `+04:30`).
- **Fix:** Added the minutes:
  `timedelta(seconds=hour_offset * 3600 + minute_offset * 60)`.

## 2. Firmware files with hex literals containing underscores fail to load

- **File/function:** `tomlkit/parser.py`, `_parse_number()`
- **Cause:** The regex used to strip underscores that are surrounded by valid
  digits was built from `digits = "[0-9]"` for hexadecimal literals. Hex
  digits include `a-f`, so underscores between hex letters (e.g.
  `0xDEAD_BEEF`) were not stripped; the leftover `_` then hit the
  `if "_" in clean: return None` check and the value was rejected with an
  "Invalid value"/parse error.
- **Fix:** Use hex digits for the underscore-stripping regex when the literal
  starts with `0x`: `digits = "[0-9a-f]"` (the regex is already applied with
  `(?i)`). Underscores that are genuinely invalid (e.g. `0x_1`, `0x1_g`) are
  still rejected.

## 3. Windows network paths written to the config come back corrupted

- **File/function:** `tomlkit/_utils.py`, `escape_string()`
- **Cause:** After emitting an escape sequence for a matched character, the
  loop advanced with `i += seq_len` and then `i += 1` at the end of the
  iteration, skipping the character immediately after every escape. For
  `\\fileserver\builds\nightly` this meant the backslash before `builds` was
  escaped but the following characters were misaligned, producing the file
  content `\\\fileserver\\builds\\nightly`. Re-parsed, `\\` + `\f` yields a
  backslash plus an invisible form-feed control character and drops the `f`
  ("the beginning of the path is wrong"). Paths like `C:\builds` only skip a
  non-escape character, so they appeared fine.
- **Fix:** Fast-forward only past the escape sequence itself:
  `i += seq_len - 1` (the loop's own `i += 1` then lands exactly after the
  sequence). Round-trip now matches `tomllib` for both network and local
  paths.

## 4. Deleting a host from an array containing comments removes the wrong one

- **File/function:** `tomlkit/items.py`, `Array._reindex()`
- **Cause:** Comment-only lines inside a multi-line array are stored as
  placeholder groups whose `value` is `Null`. `_reindex()` only skipped
  groups with `value is None`, so `Null` placeholder groups were also given
  logical indices in `_index_map`. The map was therefore shifted:
  `del doc["cluster"]["hosts"][i]` removed the correct item from the Python
  list but deleted the wrong group from the render data (`_value`) — e.g.
  the comment group or the preceding host — so the saved file kept the
  "removed" host and lost a different one. Arrays without comments have no
  placeholder groups, which is why they behaved correctly.
- **Fix:** Skip placeholder groups when building the index map:
  `if v.value is None or isinstance(v.value, Null): continue`.
