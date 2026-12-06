# Fixes

All fixes were verified by reproducing each reported bug before and after the
change (e.g. `--define=key=value`, `--color RED`, `IntRange(0, 10, max_open=True, clamp=True)`
with `15`, a `\b` help paragraph, and `MYAPP_TAG="alpha beta"` with `multiple=True`).

## 1. `--name=value` breaks when the value contains `=`

- **File/function:** `src/click/parser.py`, `OptionParser._process_opts`
- **Cause:** The attached-value split used `arg.rsplit("=", 1)`, which splits at the
  *last* `=`. For `--define=key=value` this produced the option name
  `--define=key` (unknown) and the value `value`, so the parser raised
  "No such option: --define=key".
- **Fix:** Split at the *first* `=` instead: `arg.split("=", 1)`, so the option name
  is `--define` and the explicit value is the whole `key=value`.

## 2. Case-insensitive choices return the user's typing instead of the choice

- **File/function:** `src/click/types.py`, `Choice.convert`
- **Cause:** On a successful match the code returned
  `normed_choices[normed_value] if self.case_sensitive else value`. With
  `case_sensitive=False` it returned the raw input (`"RED"`) instead of the
  canonical choice from the list (`"Red"`).
- **Fix:** Always return the mapped canonical value:
  `return normed_choices[normed_value]`.

## 3. Clamped integer range with an open bound returns an invalid value

- **File/function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** With an open bound the clamp moved *away* from the range instead of
  toward it: `return bound - dir`. With `max_open=True` and `max=10`, clamping
  `15` gave `10 - (-1) = 11`, which is outside the range.
- **Fix:** Move one step toward the range: `return bound + dir`
  (`15 -> 9` at the open max, `-5 -> 1` at the open min).

## 4. `\b` blocks in help text get squashed onto one line

- **File/function:** `src/click/formatting.py`, `wrap_text` (inner `_flush_par`)
- **Cause:** Lines of a paragraph marked raw with a leading `\b` were joined with
  spaces (`" ".join(buf[1:])`) before being passed to `indent_only`, so the
  line breaks were lost and the whole paragraph was emitted as a single line.
- **Fix:** Join raw paragraphs with newlines instead:
  `"\n".join(buf[1:])`, preserving the original line breaks.

## 5. Multiple values from an environment variable are not split

- **File/function:** `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** When no `envvar_list_splitter` was configured (the default `None`,
  which per the docstring means split on whitespace), the code fell back to
  splitting on a comma: `(rv or "").split(self.envvar_list_splitter or ",")`.
  Since `"alpha beta"` contains no comma, it stayed one item.
- **Fix:** Pass the splitter through unchanged:
  `(rv or "").split(self.envvar_list_splitter)`. `str.split(None)` splits on
  whitespace, so `MYAPP_TAG="alpha beta"` now yields `('alpha', 'beta')`, while
  a configured splitter (e.g. a custom comma splitter) still works as before.
