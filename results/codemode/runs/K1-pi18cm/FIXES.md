# Fixes

## 1. `--name=value` breaks when the value contains `=`

- **File/function:** `src/click/parser.py`, `Parser._process_opts`
- **Cause:** The explicitly attached value was extracted with
  `arg.rsplit("=", 1)`, which splits at the *last* `=`. For
  `--define=key=value` this produced the option name `--define=key`
  (not found) and the value `value`, so parsing failed with "No such
  option".
- **Fix:** Split at the *first* `=` instead:
  `arg.split("=", 1)`, so `--define=key=value` yields option
  `--define` and value `key=value`.

## 2. Case-insensitive choices return the user's typing instead of the choice

- **File/function:** `src/click/types.py`, `Choice.convert`
- **Cause:** On a match the code returned
  `normed_choices[normed_value] if self.case_sensitive else value`.
  With `case_sensitive=False` it returned the raw input (e.g. `"RED"`)
  instead of the canonical choice. The `normed_choices` mapping already
  maps normalized forms back to the original choices, so the
  case-sensitivity branch was unnecessary.
- **Fix:** Always return the mapped canonical value:
  `return normed_choices[normed_value]`.

## 3. Clamped integer range with an open bound returns an invalid value

- **File/function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** For an open bound the code returned `bound - dir`. With
  `max_open=True`, clamping `15` to bound `10` (direction `-1`)
  computed `10 - (-1) = 11`, which is outside the range.
- **Fix:** Move one step *into* the range instead: `bound + dir`. Now
  `IntRange(0, 10, max_open=True, clamp=True)` turns `15` into `9`,
  and the low end with `min_open=True` turns values below `min` into
  `min + 1`.

## 4. `\b` blocks in help text get squashed onto one line

- **File/function:** `src/click/formatting.py`, `wrap_text`
- **Cause:** Lines of a `\b` (no-rewrap) paragraph were joined with
  spaces (`" ".join(buf[1:])`) before being passed to
  `TextWrapper.indent_only`, which indents line-by-line. Since all
  lines had been collapsed into a single line, the block was printed on
  one line.
- **Fix:** Join the `\b` block's lines with newlines
  (`"\n".join(buf[1:])`) so `indent_only` preserves each line's
  break.

## 5. Multiple values from an environment variable are not split

- **File/function:** `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** The default splitter was implemented as
  `(rv or "").split(self.envvar_list_splitter or ",")`, so when no
  splitter was configured it split on commas instead of whitespace.
  `MYAPP_TAG="alpha beta"` therefore stayed one item.
- **Fix:** When `envvar_list_splitter` is `None`, split on whitespace
  (`(rv or "").split()`); otherwise split on the configured splitter.
