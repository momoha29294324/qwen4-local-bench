import os, sys, unittest, tomllib
from datetime import timedelta
sys.path.insert(0, os.getcwd())
import tomlkit

ARR = """[cluster]
hosts = [
    "alpha",
    # rack 2
    "bravo",
    "charlie",
    # spare
    "delta",
]
"""

class Issues(unittest.TestCase):
    def off(self, s):
        return tomlkit.parse("t = " + s)["t"].utcoffset()
    def test_i1_plus_half(self):
        self.assertEqual(self.off("2026-03-02T06:00:00+05:30"), timedelta(hours=5, minutes=30))
    def test_i1_plus_quarter(self):
        self.assertEqual(self.off("2026-03-02T06:00:00+05:45"), timedelta(hours=5, minutes=45))
    def test_i1_minus_half(self):
        self.assertEqual(self.off("2026-03-02T06:00:00-03:30"), -timedelta(hours=3, minutes=30))
    def test_i2_hex_letters(self):
        self.assertEqual(tomlkit.parse("m = 0xDEAD_BEEF")["m"], 0xDEADBEEF)
    def test_i2_firmware(self):
        d = tomlkit.parse('[board]\nflash_base = 0x0800_0000\nram_size = 0x2_0000\ndebug_mask = 0xDEAD_BEEF\npins = [0b1010_1010, 0o755, 1_024]\n')
        self.assertEqual((d["board"]["flash_base"], d["board"]["ram_size"], d["board"]["debug_mask"], list(d["board"]["pins"])), (0x08000000, 0x20000, 0xDEADBEEF, [0b10101010, 0o755, 1024]))
    def test_i2_hex_lower(self):
        self.assertEqual(tomlkit.parse("m = 0xab_cd")["m"], 0xabcd)
    def roundtrip(self, value):
        d = tomlkit.document(); d["p"] = value
        s = tomlkit.dumps(d)
        return tomllib.loads(s)["p"], tomlkit.parse(s)["p"]
    def test_i3_unc(self):
        v = r"\\fileserver\builds\nightly"
        self.assertEqual(self.roundtrip(v), (v, v))
    def test_i3_double_quote(self):
        v = 'say ""hi""'
        self.assertEqual(self.roundtrip(v), (v, v))
    def test_i3_newlines(self):
        v = "a\n\nb\t\tc"
        self.assertEqual(self.roundtrip(v), (v, v))
    def test_i4_del(self):
        d = tomlkit.parse(ARR); del d["cluster"]["hosts"][1]
        self.assertEqual(tomllib.loads(tomlkit.dumps(d))["cluster"]["hosts"], ["alpha", "charlie", "delta"])
    def test_i4_del_last(self):
        d = tomlkit.parse(ARR); del d["cluster"]["hosts"][3]
        self.assertEqual(tomllib.loads(tomlkit.dumps(d))["cluster"]["hosts"], ["alpha", "bravo", "charlie"])
    def test_i4_setitem(self):
        d = tomlkit.parse(ARR); d["cluster"]["hosts"][2] = "zulu"
        self.assertEqual(tomllib.loads(tomlkit.dumps(d))["cluster"]["hosts"], ["alpha", "bravo", "zulu", "delta"])
    def test_i4_insert(self):
        d = tomlkit.parse(ARR); d["cluster"]["hosts"].insert(2, "new")
        self.assertEqual(tomllib.loads(tomlkit.dumps(d))["cluster"]["hosts"], ["alpha", "bravo", "new", "charlie", "delta"])

class Regressions(unittest.TestCase):
    def test_r_tz_whole(self):
        self.assertEqual(tomlkit.parse("t = 2026-03-02T06:00:00-05:00")["t"].utcoffset(), -timedelta(hours=5))
    def test_r_tz_z(self):
        self.assertEqual(tomlkit.parse("t = 2026-03-02T06:00:00Z")["t"].utcoffset(), timedelta(0))
    def test_r_local_dt(self):
        self.assertIsNone(tomlkit.parse("t = 2026-03-02T06:00:00")["t"].tzinfo)
    def test_r_dec_underscore(self):
        self.assertEqual(tomlkit.parse("n = 48_000_000")["n"], 48000000)
    def test_r_bad_underscore(self):
        with self.assertRaises(Exception): tomlkit.parse("n = 1__0")
    def test_r_bad_hex_digit(self):
        with self.assertRaises(Exception): tomlkit.parse("n = 0xG1")
    def test_r_float(self):
        self.assertEqual(tomlkit.parse("f = 6.626e-34")["f"], 6.626e-34)
    def test_r_escape_simple(self):
        d = tomlkit.document(); d["p"] = 'C:\\builds "x"'
        self.assertEqual(tomllib.loads(tomlkit.dumps(d))["p"], 'C:\\builds "x"')
    def test_r_plain_string(self):
        d = tomlkit.document(); d["p"] = "hello world"
        self.assertEqual(tomlkit.dumps(d), 'p = "hello world"\n')
    def test_r_keep_comments(self):
        d = tomlkit.parse(ARR); del d["cluster"]["hosts"][0]
        self.assertIn("# rack 2", tomlkit.dumps(d))
    def test_r_array_no_comments(self):
        d = tomlkit.parse("a = [1, 2, 3, 4]"); del d["a"][1]; d["a"].append(9)
        self.assertEqual(tomlkit.dumps(d).strip(), "a = [1, 3, 4, 9]")
    def test_r_roundtrip_unchanged(self):
        self.assertEqual(tomlkit.dumps(tomlkit.parse(ARR)), ARR)
    def test_r_list_view(self):
        d = tomlkit.parse(ARR); del d["cluster"]["hosts"][1]
        self.assertEqual(list(d["cluster"]["hosts"]), ["alpha", "charlie", "delta"])

if __name__ == "__main__":
    unittest.main()
