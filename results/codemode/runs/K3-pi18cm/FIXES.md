# Fixes

## 1. `--name=value` breaks when the value contains `=`

- **File/function:** `src/click/parser.py`, `OptionParser._process_opts`
- **Cause:** The attached-value split used `arg.rsplit("=", 1)`, which splits at the *last* `=`. For `--define=key=value` this produced the option name `--define=key` (not found → "No such option") and the value `value`.
- **Fix:** Split at the *first* `=` instead: `arg.split("=", 1)`.

## 2. Case-insensitive choices return the typed value instead of the choice

- **File/function:** `src/click/types.py`, `Choice.convert`
- **Cause:** On a successful match it returned `normed_choices[normed_value] if self.case_sensitive else value`, i.e. for `case_sensitive=False` it returned the user's raw input (`"RED"`) instead of the canonical choice.
- **Fix:** Always return the mapped canonical value: `return normed_choices[normed_value]`.

## 3. Clamped integer range with an open bound returns an invalid value

- **File/function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** For open bounds it returned `bound - dir`. With `max_open=True` (dir = -1) this moved the clamp point *away* from the range (10 → 11); with `min_open=True` (dir = 1) it also moved outward (0 → -1).
- **Fix:** Move one step *toward* the range: `return bound + dir`. `IntRange(0, 10, max_open=True, clamp=True)` now clamps 15 → 9, and `min_open=True` clamps -5 → 1.

## 4. `\b` blocks in help text get squashed onto one line

- **File/function:** `src/click/formatting.py`, `wrap_text` (inner `_flush_par`)
- **Cause:** For a paragraph marked with a leading `\b` line (raw, no rewrapping), the lines were joined with a space (`" ".join(buf[1:])`), destroying the line breaks before `indent_only` rendered them.
- **Fix:** Join with newlines: `"\n".join(buf[1:])`, so each line of the block is preserved and indented.

## 5. Multiple values from an environment variable are not split

- **File/function:** `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** It always split on `self.envvar_list_splitter or ","`, so types with no explicit splitter (default: whitespace splitting) split on commas instead of whitespace. `MYAPP_TAG="alpha beta"` yielded `("alpha beta",)`.
- **Fix:** When `envvar_list_splitter` is `None`, split on whitespace (`tuple(rv.split())`); otherwise split on the configured separator as before.
