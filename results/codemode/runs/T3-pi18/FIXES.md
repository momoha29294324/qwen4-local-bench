# Fixes

Four root-cause fixes, one per reported problem.

## 1. Wrong job times for sites with non-zero minute offsets

- **File/function:** `tomlkit/_utils.py`, `parse_rfc3339()`
- **Cause:** When building the `timedelta` for a numeric UTC offset, the minutes
  were subtracted instead of added:
  `timedelta(seconds=hour_offset * 3600 - minute_offset * 60)`.
  Offsets with a zero minute part (`+01:00`, `-05:00`) were unaffected, but any
  offset with minutes (`+05:30`, `+05:45`, `-03:30`) was computed wrong.
- **Fix:** Changed `-` to `+` so the offset is `hour_offset * 3600 + minute_offset * 60`
  (the sign is still applied afterwards via `offset = -offset` for `-` zones).

## 2. Firmware files with hex integers containing underscores fail to parse

- **File/function:** `tomlkit/parser.py`, `_parse_number()`
- **Cause:** For base-16 literals the digit class used to strip underscores was
  `"[0-9]"` instead of including hex letters. In `0xDEAD_BEEF` the underscore is
  surrounded by letters (`D_B`), so it was not removed, the leftover `_` made the
  number invalid, and the parser raised "Invalid value".
- **Fix:** Changed the hex digit class to `"[0-9a-f]"` (the substitution regex
  already runs with `(?i)`, so uppercase hex digits are covered too).

## 3. Windows network paths corrupted on write

- **File/function:** `tomlkit/_utils.py`, `escape_string()`
- **Cause:** Off-by-one in the escape scan loop. After matching an escape
  sequence at position `i`, the code advanced with `i += seq_len` and then the
  loop's own `i += 1`, skipping the character right after every escaped
  sequence. For `\\fileserver\builds\nightly` the first backslash was escaped but
  the second was copied raw, so the file contained `\\\f...`; reading it back
  yielded `\` + form feed (`\f`) + `ileserver` — an invisible control character
  and a corrupted path start. Consecutive backslashes (and any adjacent escape
  characters) were affected; single backslashes like in `C:\builds` were fine.
- **Fix:** Changed `i += seq_len` to `i += seq_len - 1` so that, together with
  the loop's `i += 1`, scanning advances by exactly `seq_len` and no character
  is skipped.

## 4. Deleting an array element removes the wrong one in the saved file

- **File/function:** `tomlkit/items.py`, `Array._reindex()`
- **Cause:** In a multi-line array, a line containing only a comment is stored
  internally as a group whose value is a `Null` placeholder. `_reindex()` only
  skipped groups with `value is None`, so `Null` placeholder groups were counted
  as real elements in `_index_map`. That shifted the mapping: `del hosts[i]`
  removed the wrong entry from the rendered `_value` list (e.g. the comment line
  or a neighbouring host) while the Python list itself was updated correctly, so
  the saved file kept the deleted host and lost a different one.
- **Fix:** Skip `Null` placeholder groups as well:
  `if v.value is None or isinstance(v.value, Null): continue`.
  `_index_map` now maps logical element indices to the groups that actually hold
  values, so deletion (and index-based `__setitem__`/`insert`) removes the right
  entry while comments in the array are preserved.
