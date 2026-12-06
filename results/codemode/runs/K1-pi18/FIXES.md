# Fixes

## 1. `--name=value` breaks when the value contains `=`

- **File/function:** `src/click/parser.py`, `OptionParser._process_opts`
- **Cause:** When an argument contained `=`, the option name and its explicit value were separated with `arg.rsplit("=", 1)`, which splits at the *last* `=`. For `--define=key=value` this produced option name `--define=key` and value `value`, so the lookup failed with "No such option".
- **Fix:** Split at the *first* `=` instead: `arg.split("=", 1)`, so the option name is `--define` and the value is `key=value`.

## 2. Case-insensitive choices return the typed value instead of the canonical choice

- **File/function:** `src/click/types.py`, `Choice.convert`
- **Cause:** After matching the normalized (casefolded) input against the normalized choices, the code returned `normed_choices[normed_value] if self.case_sensitive else value` — i.e. for case-insensitive matching it returned the user's raw input (`"RED"`) instead of the canonical choice from the list.
- **Fix:** Always return the canonical choice: `return normed_choices[normed_value]`.

## 3. Clamped integer range with an open bound returns an invalid value

- **File/function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** For open bounds the clamped value was computed as `bound - dir`. With `max_open=True` and an out-of-range-high value, `dir` is `-1`, so `10 - (-1) = 11` — outside the range. Same issue mirrored at the low end.
- **Fix:** Move one step *toward* the range instead of away from it: `return bound + dir` (e.g. `10 + (-1) = 9`, and `0 + 1 = 1` for `min_open=True`).

## 4. `\b` blocks in help text get squashed onto one line

- **File/function:** `src/click/formatting.py`, `wrap_text`
- **Cause:** Lines of a raw (`\b`-prefixed) paragraph were joined with spaces (`" ".join(buf[1:])`) before being passed to `wrapper.indent_only`, destroying the line breaks that raw blocks are supposed to preserve.
- **Fix:** Keep the paragraph lines as a list and join raw blocks with newlines: `wrapper.indent_only("\n".join(text))`. Non-raw paragraphs are still joined with spaces and wrapped as before.

## 5. Multiple values from an environment variable are not split

- **File/function:** `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** The method split with `(rv or "").split(self.envvar_list_splitter or ",")`. When no splitter is configured (`envvar_list_splitter` is `None`), the value was split on `","` instead of on whitespace, so `"alpha beta"` stayed as a single item.
- **Fix:** Pass the splitter through directly: `(rv or "").split(self.envvar_list_splitter)`. `str.split(None)` splits on whitespace, while types that override `envvar_list_splitter` (e.g. `Path` with `os.path.pathsep`) keep their custom splitting.