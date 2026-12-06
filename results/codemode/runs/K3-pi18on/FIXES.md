# Fixes

## 1. `--name=value` breaks when the value contains `=`

- **File/function:** `src/click/parser.py`, `Parser._process_opts`
- **Cause:** When splitting an argument like `--define=key=value` into the
  option name and its explicit value, the code used `arg.rsplit("=", 1)`,
  which splits at the *last* `=`. This produced option name `--define=key`
  (which doesn't exist) and value `value`, so the parser raised
  "No such option".
- **Fix:** Split at the *first* `=` instead: `arg.split("=", 1)`, so the
  option name is `--define` and the whole remainder `key=value` is the value.

## 2. Case-insensitive choices return the typed value instead of the canonical choice

- **File/function:** `src/click/types.py`, `Choice.convert`
- **Cause:** On a successful case-insensitive match the code returned the
  original input `value` (e.g. `"RED"`) instead of the canonical choice
  from the list: `return normed_choices[normed_value] if self.case_sensitive else value`.
- **Fix:** Always return the canonical choice:
  `return normed_choices[normed_value]`. The case-insensitive path still
  matches via the casefolded lookup; only the returned value changes to the
  canonical one (e.g. `"Red"`).

## 3. Clamped integer range with an open bound returns an invalid value

- **File/function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** For an open bound the clamped value was computed as
  `bound - dir`. With `max_open=True` (dir `-1`, bound `10`) this returned
  `11`, and with `min_open=True` (dir `1`, bound `0`) it returned `-1` —
  both outside the range.
- **Fix:** Move one step *toward* the range instead of away from it:
  `return bound + dir`. Now `IntRange(0, 10, max_open=True, clamp=True)`
  clamps `15` to `9`, and `min_open=True` clamps `-5` to `1`.

## 4. `\b` blocks in help text get squashed onto one line

- **File/function:** `src/click/formatting.py`, `wrap_text` (inner `_flush_par`)
- **Cause:** Lines of a paragraph prefixed with `\b` (which must not be
  rewrapped) were joined with spaces: `" ".join(buf[1:])`, collapsing all
  lines onto a single line.
- **Fix:** Join with newlines: `"\n".join(buf[1:])`, so the raw block keeps
  its original line breaks when rendered by `wrapper.indent_only`.

## 5. Multiple values from an environment variable are not split

- **File/function:** `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** The split used `(rv or "").split(self.envvar_list_splitter or ",")`.
  For the default types `envvar_list_splitter` is `None`, so the value was
  split on `","` instead of on whitespace — `"alpha beta"` stayed one item.
- **Fix:** Pass the splitter through directly:
  `(rv or "").split(self.envvar_list_splitter)`. With the default `None`
  splitter, `str.split(None)` splits on whitespace (matching the documented
  behavior), while `File`/`Path` types still split on `os.path.pathsep`.
