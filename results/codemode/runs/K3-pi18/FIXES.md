# Fixes

## 1. `--name=value` breaks when the value contains `=`

- **File / function:** `src/click/parser.py`, `OptionParser._process_opts`
- **Cause:** The attached-value split used `arg.rsplit("=", 1)`, which split at the *last* `=`. For `--define=key=value` this produced option name `--define=key` and value `value`, so the option lookup failed with "No such option".
- **Fix:** Split at the *first* `=` instead: `long_opt, explicit_value = arg.split("=", 1)`.

## 2. Case-insensitive choices return the typed value instead of the canonical choice

- **File / function:** `src/click/types.py`, `Choice.convert`
- **Cause:** On a successful match the code returned `normed_choices[normed_value] if self.case_sensitive else value`, so with `case_sensitive=False` it returned the user's raw input (`"RED"`) instead of the canonical choice from the list (`"Red"`).
- **Fix:** Always return the canonical choice: `return normed_choices[normed_value]`.

## 3. Clamped integer range with an open bound returns an invalid value

- **File / function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** For open bounds the clamped value was computed as `bound - dir`. With `max_open=True` and `dir=-1` this returned `max + 1` (e.g. `11` for range `0..10`), which is outside the range; likewise `min - 1` at the low end.
- **Fix:** Move one step *into* the range: `return bound + dir` (so `max_open` clamps to `max - 1` and `min_open` clamps to `min + 1`).

## 4. `\b` blocks in help text get squashed onto one line

- **File / function:** `src/click/formatting.py`, `wrap_text` (inner `_flush_par`)
- **Cause:** When a paragraph starts with a `\b` line (the "raw, preserve line breaks" marker), the remaining lines were joined with spaces (`" ".join(buf[1:])`), collapsing the block onto one line.
- **Fix:** Join with newlines to preserve the block's line breaks: `"\n".join(buf[1:])`.

## 5. Multiple values from an environment variable are not split

- **File / function:** `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** The splitter defaulted to a comma: `(rv or "").split(self.envvar_list_splitter or ",")`. When no splitter is configured (the default, which per the docs means split on whitespace), the value was split on `,` instead, so `"alpha beta"` became the single item `('alpha beta',)`.
- **Fix:** Pass the splitter through unchanged: `(rv or "").split(self.envvar_list_splitter)`. `str.split(None)` (the default when `envvar_list_splitter` is `None`) splits on whitespace, as documented.