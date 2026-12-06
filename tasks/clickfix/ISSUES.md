# Open issues

These were reported by users of this library. Each one is a real bug in the code under `src/click/`.

## 1. `--name=value` breaks when the value contains `=`

```python
@click.command()
@click.option("--define")
def cli(define):
    click.echo(define)
```
Running `cli --define=key=value` fails with "No such option" instead of printing `key=value`. `cli --define key=value` works.

## 2. Case-insensitive choices return my typing instead of the choice

With `type=click.Choice(["Red", "Green"], case_sensitive=False)`, passing `--color RED` gives my function `"RED"`. I expected the canonical value `"Red"` from the list, like older versions did.

## 3. Clamped integer range with an open bound returns an invalid value

`click.IntRange(0, 10, max_open=True, clamp=True)` turns `15` into `11`, which is outside the range. It should give `9`. The same happens at the low end with `min_open=True`.

## 4. `\b` blocks in help text get squashed onto one line

A docstring paragraph that starts with a `\b` line is supposed to keep its line breaks in `--help`. Now all the lines of that paragraph are printed on a single line.

## 5. Multiple values from an environment variable are not split

```python
@click.command()
@click.option("--tag", multiple=True, envvar="MYAPP_TAG")
def cli(tag):
    click.echo(repr(tag))
```
With `MYAPP_TAG="alpha beta"` I get `('alpha beta',)`. The docs say values are split on whitespace, so it should be `('alpha', 'beta')`.
