# Fixes

## 1. `--name=value` breaks when the value contains `=`

- **File/function:** `src/click/parser.py`, `OptionParser._process_opts`
- **Cause:** The attached-value split used `arg.rsplit("=", 1)`, which splits at the *last* `=`. For `--define=key=value` this produced option name `--define=key` and value `value`, so the option lookup failed with "No such option".
- **Fix:** Split at the *first* `=` instead: `arg.split("=", 1)`, so the option name is everything before the first `=` and the value keeps any later `=` characters.

## 2. Case-insensitive choices return the typed value instead of the canonical choice

- **File/function:** `src/click/types.py`, `Choice.convert`
- **Cause:** On a successful match the code returned `normed_choices[normed_value] if self.case_sensitive else value`. The `else value` branch returned the user's raw input (e.g. `"RED"`) instead of the canonical choice from the list.
- **Fix:** Always return `normed_choices[normed_value]`, which maps the normalized input back to the original choice. This works for both case-sensitive and case-insensitive modes (and with `token_normalize_func`).

## 3. Clamped integer range with an open bound returns an invalid value

- **File/function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** For open bounds the clamp moved the boundary in the wrong direction: `return bound - dir`. With `max_open=True, clamp=True`, clamping `15` against `max=10` (dir `-1`) yielded `10 - (-1) = 11`, outside the range; `min_open=True` had the mirrored problem.
- **Fix:** Move the boundary *into* the valid range: `return bound + dir` (e.g. `10 + (-1) = 9`, `0 + 1 = 1`).

## 4. `\b` blocks in help text get squashed onto one line

- **File/function:** `src/click/formatting.py`, `wrap_text` (inner `_flush_par`)
- **Cause:** Lines of a no-rewrap (`\b`) paragraph were joined with spaces (`" ".join(buf[1:])`) before being passed to `TextWrapper.indent_only`. Since `indent_only` preserves existing line breaks rather than inserting them, the paragraph collapsed onto a single line.
- **Fix:** Join the preserved lines with newlines: `"\n".join(buf[1:])`, so `indent_only` keeps each line intact.

## 5. Multiple values from an environment variable are not split

- **Files/functions:** `src/click/core.py`, `Parameter.value_from_envvar`; `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** Two bugs combined:
  1. `value_from_envvar` only split the envvar value when `self.nargs != 1`. A `multiple=True` option has `nargs == 1`, so its envvar value was never passed through `split_envvar_value`, even though the docs state that `multiple` options split envvar values.
  2. `split_envvar_value` defaulted the splitter to `","` (`self.envvar_list_splitter or ","`) instead of `None`, contradicting its own docstring and the docs ("The default implementation for all types is to split on whitespace").
- **Fix:**
  1. Split when `self.nargs != 1 or self.multiple`.
  2. Default the splitter to `None` (`self.envvar_list_splitter or None`), so `str.split(None)` splits on whitespace. Types that set `envvar_list_splitter` (e.g. `Path` via `os.pathsep`) are unaffected.