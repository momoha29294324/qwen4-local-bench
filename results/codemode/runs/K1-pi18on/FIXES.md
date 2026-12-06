# Fixes

## 1. `--name=value` breaks when the value contains `=`

- **File/function:** `src/click/parser.py`, `OptionParser._process_opts`
- **Cause:** The attached-value split used `arg.rsplit("=", 1)`, which splits at the *last* `=`. For `--define=key=value` this split into option `--define=key` and value `value`, so `--define=key` was not a known option and a "No such option" error was raised.
- **Fix:** Changed `arg.rsplit("=", 1)` to `arg.split("=", 1)` so the option name is everything before the *first* `=` and the value is everything after it.

## 2. Case-insensitive choices return the typed value instead of the canonical choice

- **File/function:** `src/click/types.py`, `Choice.convert`
- **Cause:** On a successful match the code returned `normed_choices[normed_value] if self.case_sensitive else value`. When `case_sensitive=False` it returned the raw user input (`"RED"`) instead of the canonical choice from the list.
- **Fix:** Always return `normed_choices[normed_value]`, which maps the normalized input back to the original choice string (e.g. `"Red"`), for both case-sensitive and case-insensitive modes.

## 3. Clamped integer range with an open bound returns an invalid value

- **File/function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** For open bounds the method returned `bound - dir`. With `dir=-1` (clamping down to an open `max`), this moved *outward* (`10 - (-1) = 11`), producing a value outside the range.
- **Fix:** Return `bound + dir` instead, moving one step *inward* in the direction of the range: `max_open` clamp of `15` gives `10 + (-1) = 9`, and `min_open` clamp gives `0 + 1 = 1`.

## 4. `\b` blocks in help text get squashed onto one line

- **File/function:** `src/click/formatting.py`, `wrap_text` (the `_flush_par` helper)
- **Cause:** Paragraphs prefixed with `\b` are meant to be emitted verbatim (one line per input line, via `wrapper.indent_only`), but `_flush_par` joined their lines with `" "` instead of `"\n"`, collapsing the paragraph onto a single line before it was written.
- **Fix:** Join `\b` paragraph lines with `"\n"` (`"\n".join(buf[1:])`) so the original line breaks are preserved.

## 5. Multiple values from an environment variable are not split

- **File/function:** `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** The method split on `self.envvar_list_splitter or ","`, so with no explicit splitter it split on commas instead of whitespace, leaving `"alpha beta"` as a single item.
- **Fix:** When `envvar_list_splitter` is `None`, split on whitespace (`(rv or "").split()`), which also ignores leading/trailing whitespace; otherwise split on the configured splitter as before.
