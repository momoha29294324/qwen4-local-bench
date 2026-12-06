# Fixes

## 1. `--name=value` breaks when the value contains `=`

- **File / function:** `src/click/parser.py`, `OptionParser._process_opts`
- **Cause:** When splitting a long option like `--define=key=value` into the option name and its attached value, the code used `arg.rsplit("=", 1)`, which splits at the *last* `=`. That produced option name `--define=key` and value `value`, so the lookup failed with "No such option".
- **Fix:** Split at the *first* `=` instead: `arg.split("=", 1)`, so `--define=key=value` yields option `--define` and value `key=value`.

## 2. Case-insensitive choices return the typed value instead of the canonical choice

- **File / function:** `src/click/types.py`, `Choice.convert`
- **Cause:** On a match the code returned `normed_choices[normed_value] if self.case_sensitive else value`. For case-insensitive choices it returned the raw user input (`"RED"`) instead of the canonical entry from the choices list.
- **Fix:** Always return `normed_choices[normed_value]`, i.e. the original choice from the list, regardless of `case_sensitive`.

## 3. Clamped integer range with an open bound returns an invalid value

- **File / function:** `src/click/types.py`, `IntRange._clamp`
- **Cause:** For open bounds the clamp moved one step in the wrong direction: `bound - dir`. With `max_open=True, clamp=True`, clamping `15` against bound `10` (dir `-1`) returned `10 - (-1) = 11`, outside the range.
- **Fix:** Move one step in the direction of clamping: `bound + dir`. Now `15 -> 9` at the max end and `-5 -> 1` at the min end (`min_open=True`).

## 4. `\b` blocks in help text get squashed onto one line

- **File / function:** `src/click/formatting.py`, `wrap_text` (inner `_flush_par`)
- **Cause:** Paragraphs prefixed with `\b` (which must keep their line breaks) were joined with `" "` instead of `"\n"`, so all their lines were merged into a single line before being emitted verbatim.
- **Fix:** Join `\b` paragraph lines with `"\n"` (`"\n".join(buf[1:])`) so the block's line breaks are preserved.

## 5. Multiple values from an environment variable are not split

- **File / function:** `src/click/types.py`, `ParamType.split_envvar_value`
- **Cause:** When no `envvar_list_splitter` was configured, the method split on `","` (`rv.split(self.envvar_list_splitter or ",")`) instead of on whitespace, so `"alpha beta"` became a single item.
- **Fix:** When the splitter is `None`, split on whitespace (`(rv or "").split()`); otherwise split on the configured splitter, as before.
