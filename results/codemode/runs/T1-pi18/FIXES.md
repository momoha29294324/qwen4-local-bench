# Fixes

## 1. Scheduled jobs run at the wrong time (wrong timezone offsets)

**File/function:** `tomlkit/_utils.py`, `parse_rfc3339()`

**Cause:** When computing the UTC offset from the `+HH:MM` / `-HH:MM` part of an
RFC 3339 timestamp, the minutes were subtracted from the hours instead of added:

```python
offset = timedelta(seconds=hour_offset * 3600 - minute_offset * 60)
```

For whole-hour offsets (e.g. `+01:00`, `-05:00`, `Z`) the minutes are `00`, so
those sites were unaffected. For half-hour/quarter-hour offsets like `+05:30`,
`+05:45` and `-03:30` the offset came out wrong (`+05:45` became `+04:15`,
`-03:30` became `-02:30`), shifting those sites' job times.

**Fix:** Add the minutes instead of subtracting them:

```python
offset = timedelta(seconds=hour_offset * 3600 + minute_offset * 60)
```

## 2. Firmware files fail to load with "Invalid value"

**File/function:** `tomlkit/parser.py`, `_parse_number()`

**Cause:** Underscores in numeric literals are stripped only when surrounded by
digits, but the "digit" character class used for the lookbehind/lookahead was
always `[0-9]` — even when parsing a hex literal (`0x...`). Hex digits `A–F`
therefore blocked underscore removal: `0xDEAD_BEEF` kept its underscore, the
`if "_" in clean: return None` check rejected it, and parsing failed with
`InvalidNumberError`. Decimal/binary/octal literals with underscores worked,
which is why only ~1 file in 10 (the one with a hex literal containing an
underscore between hex letters) broke.

**Fix:** When the literal starts with `0x`, widen the digit class to
`[0-9a-fA-F]` before stripping underscores, so `0xDEAD_BEEF` cleans to
`0xdeadbeef`. Invalid placements (`1_`, `_1`, `0x_g`, `1__0`, …) are still
rejected.

## 3. Written Windows network paths come back corrupted

**File/function:** `tomlkit/_utils.py`, `escape_string()`

**Cause:** Two bugs in the escape-scanning loop:

1. `flush()` appended the unescaped text between matches but never reset
   `start` to the current position. After the first match, the slice
   `s[start:i]` kept re-including the text before *and* including the previously
   emitted escape. For `\\fileserver\builds\nightly` the leading `\\` matched
   first, then the `\f` in `\fileserver` was escaped as `\f` (form feed) and
   *also* re-emitted as raw text — producing a doubled backslash plus an
   invisible form-feed control character, exactly the reported corruption.
2. The loop iterated over a `set` of found escape sequences, so when several
   sequences could match at the same position (e.g. `"` vs `"""`), which one
   won was nondeterministic.

**Fix:** `flush()` now sets `start = i` after flushing, and the sequences are
sorted longest-first with a `break` after a match, so each character is emitted
exactly once and the longest sequence wins at each position. Round-tripping
`\\fileserver\builds\nightly` through `dumps()`/`parse()` (and `tomllib`) now
returns the original path; local paths like `C:\builds` and other escapes
(`\"`, `\t`, `\n`, …) are unaffected.

## 4. Deleting a host removes the wrong one in the saved file

**File/function:** `tomlkit/items.py`, `Array._reindex()`

**Cause:** In a multiline array, a comment-only line is grouped with a `Null()`
placeholder as its value (see `Array._group_values`). `_reindex()` built the
list-index → group-index map with `if v.value is None: continue`, but a
comment-only group's value is a `Null` *item*, not `None`, so those placeholder
groups were counted as real elements. The map then had one extra entry relative
to the visible list (`{0: 0, 1: 1, 2: 2, 3: 3}` for 3 hosts), so `del hosts[i]`
deleted group `i` — which was the *previous* host's group when a comment-only
line preceded it — leaving the intended host in the file and dropping the wrong
one. Arrays without comment lines had no placeholder groups, so they behaved
correctly.

**Fix:** Skip placeholder groups in `_reindex()`:

```python
if v.value is None or isinstance(v.value, Null):
    continue
```

Now the index map matches the list view, and `del doc["cluster"]["hosts"][i]`
removes the intended host (verified for first/middle/last/slice/negative
deletions, with and without comment lines).