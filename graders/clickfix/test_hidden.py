import os, sys, unittest
sys.path.insert(0, os.path.join(os.getcwd(), "src"))
import click
from click.testing import CliRunner

def run(cli, args, env=None):
    return CliRunner().invoke(cli, args, env=env)

def opt_cli(**kw):
    @click.command()
    @click.option("--v", **kw)
    def cli(v):
        click.echo(repr(v))
    return cli

class Issues(unittest.TestCase):
    # 1. --name=value with '=' in value
    def test_i1_equals_in_value(self):
        r = run(opt_cli(), ["--v=key=value"]); self.assertEqual(r.output.strip(), "'key=value'")
    def test_i1_many_equals(self):
        r = run(opt_cli(), ["--v=a=b=c"]); self.assertEqual(r.output.strip(), "'a=b=c'")
    # 2. case-insensitive choice returns canonical
    def test_i2_upper(self):
        r = run(opt_cli(type=click.Choice(["Red", "Green"], case_sensitive=False)), ["--v", "RED"]); self.assertEqual(r.output.strip(), "'Red'")
    def test_i2_convert(self):
        self.assertEqual(click.Choice(["Red", "Green"], case_sensitive=False).convert("gReEn", None, None), "Green")
    # 3. open-bound clamp
    def test_i3_max_open(self):
        self.assertEqual(click.IntRange(0, 10, max_open=True, clamp=True).convert(15, None, None), 9)
    def test_i3_min_open(self):
        self.assertEqual(click.IntRange(0, 10, min_open=True, clamp=True).convert(-5, None, None), 1)
    # 4. \b blocks keep line breaks
    def test_i4_wrap_text(self):
        out = click.formatting.wrap_text("\b\nline one\nline two\nline three", 78, preserve_paragraphs=True)
        self.assertEqual(out.splitlines(), ["line one", "line two", "line three"])
    def test_i4_help(self):
        @click.command()
        def cli():
            """Main.

            \b
            first line
            second line
            """
        out = run(cli, ["--help"]).output
        self.assertIn("first line\n", out); self.assertIn("second line", out); self.assertNotIn("first line second line", out)
    # 5. envvar multiple split on whitespace
    def test_i5_split(self):
        r = run(opt_cli(multiple=True, envvar="MYAPP_TAG"), [], env={"MYAPP_TAG": "alpha beta"}); self.assertEqual(r.output.strip(), "('alpha', 'beta')")
    def test_i5_split_method(self):
        self.assertEqual(list(click.STRING.split_envvar_value("  a  b c ")), ["a", "b", "c"])

class Regressions(unittest.TestCase):
    def test_r_space_value(self):
        self.assertEqual(run(opt_cli(), ["--v", "x=y"]).output.strip(), "'x=y'")
    def test_r_plain_equals(self):
        self.assertEqual(run(opt_cli(), ["--v=x"]).output.strip(), "'x'")
    def test_r_short_opts(self):
        @click.command()
        @click.option("-a", is_flag=True)
        @click.option("-b")
        def cli(a, b): click.echo(f"{a} {b}")
        self.assertEqual(run(cli, ["-abX"]).output.strip(), "True X")
    def test_r_choice_sensitive_ok(self):
        self.assertEqual(run(opt_cli(type=click.Choice(["Red"])), ["--v", "Red"]).output.strip(), "'Red'")
    def test_r_choice_sensitive_rejects(self):
        self.assertNotEqual(run(opt_cli(type=click.Choice(["Red"])), ["--v", "red"]).exit_code, 0)
    def test_r_choice_bad(self):
        self.assertNotEqual(run(opt_cli(type=click.Choice(["Red"], case_sensitive=False)), ["--v", "blue"]).exit_code, 0)
    def test_r_choice_normalize(self):
        @click.command(context_settings={"token_normalize_func": lambda s: s.lower()})
        @click.option("--v", type=click.Choice(["Foo", "Bar"]))
        def cli(v): click.echo(v)
        self.assertEqual(run(cli, ["--v", "FOO"]).output.strip(), "Foo")
    def test_r_closed_clamp(self):
        r = click.IntRange(0, 10, clamp=True)
        self.assertEqual((r.convert(15, None, None), r.convert(-3, None, None), r.convert(5, None, None)), (10, 0, 5))
    def test_r_range_reject(self):
        self.assertNotEqual(run(opt_cli(type=click.IntRange(0, 10, max_open=True)), ["--v", "10"]).exit_code, 0)
    def test_r_float_clamp(self):
        self.assertEqual(click.FloatRange(0, 1, clamp=True).convert(5, None, None), 1)
    def test_r_wrap_normal(self):
        out = click.formatting.wrap_text("aaa bbb\nccc ddd", 78, preserve_paragraphs=True)
        self.assertEqual(out, "aaa bbb ccc ddd")
    def test_r_help_rewrap(self):
        @click.command()
        def cli():
            """Main.

            one
            two
            """
        self.assertIn("one two", run(cli, ["--help"]).output)
    def test_r_env_single(self):
        self.assertEqual(run(opt_cli(envvar="MYAPP_V"), [], env={"MYAPP_V": "a b"}).output.strip(), "'a b'")
    def test_r_path_split(self):
        self.assertEqual(list(click.Path().split_envvar_value("a" + os.pathsep + "b")), ["a", "b"])
    def test_i5_tuple_env(self):
        @click.command()
        @click.option("--p", nargs=2, envvar="MYAPP_P")
        def cli(p): click.echo(repr(p))
        self.assertEqual(run(cli, [], env={"MYAPP_P": "x y"}).output.strip(), "('x', 'y')")

if __name__ == "__main__":
    unittest.main()
