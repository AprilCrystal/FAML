import random
import string
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from faml import decode, encode

ROOT = Path(__file__).resolve().parent


class FamlTests(unittest.TestCase):
    def test_literals(self):
        self.assertEqual(encode("azAZ09 \t雨"), "1 26 27 52 53 62 63 0:9 0:96E8")
        self.assertEqual(decode(encode(string.printable)), string.printable)

    def test_line_endings(self):
        for text in ("", "\n", "a\r\nb\r\nc", "\ufeff雨\r\n\r\n雪\r雪", "🎧\u2028\t"):
            self.assertEqual(decode(encode(text)), text)

    def test_threshold_and_same_line(self):
        self.assertEqual(encode("abcdabcd"), "1 2 3 4 1 2 3 4")
        self.assertEqual(encode("abcdeabcde"), "1 2 3 4 5 1:L1S1E5")
        self.assertEqual(decode(encode("a" * 1234)), "a" * 1234)

    def test_nearest_beats_longest(self):
        lines = encode("abcdefg\nxabcde\nabcdefg").splitlines()
        self.assertEqual(lines[2], "1:L2S2E6 6 7")

    def test_decoded_coordinates(self):
        self.assertEqual(encode("🎧abcde\n🎧abcde\nabcde").splitlines()[-1], "1:L2S2E6")

    def test_reject_bad_input(self):
        for token in ("-1", "96", "0", "0:D800", "0:110000", "0:A", "1  2",
                      "1:L2S1E5", "1:L1S1E5", "1 2 3 4 5 1:L1S1E4"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                decode(token)
        with self.assertRaises(ValueError):
            decode("1 2 3 4 5 1:L1S1E5", limit=9)

    def test_examples(self):
        for name in ("pyproject.toml", "examples/cluster.toml"):
            raw = (ROOT / name).read_bytes()
            packed = (ROOT / "examples" / Path(name).with_suffix(".faml").name).read_bytes()
            self.assertEqual(encode(raw.decode()).encode(), packed)
            self.assertEqual(decode(packed.decode()).encode(), raw)

    def test_avalanche(self):
        packed = (ROOT / "examples/cluster.faml").read_bytes().decode()
        changed = tomllib.loads(decode(packed.replace(" 54 ", " 55 ", 1)))
        self.assertEqual(len(changed["services"]), 7)
        self.assertTrue(all(s["host"] == "cache02.example.org" for s in changed["services"].values()))

    def test_random_roundtrips(self):
        rng = random.Random(42)
        for _ in range(250):
            text = "".join(rng.choices(["abcde", "🎧", "雨", "abc", "\r", "\n", " ", "1:L"], k=60))
            self.assertEqual(decode(encode(text)), text)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            original, packed, restored = [Path(folder) / name for name in ("a.toml", "b.faml", "c.toml")]
            original.write_bytes(b'# hello\r\nname = "hello"\r\n')

            def call(*args):
                return subprocess.run([sys.executable, "-B", ROOT / "faml.py", *args], capture_output=True)

            self.assertEqual(call("encode", original, packed).returncode, 0)
            self.assertEqual(call("decode", packed, restored).returncode, 0)
            self.assertEqual(restored.read_bytes(), original.read_bytes())
            self.assertNotEqual(call("encode", original, restored).returncode, 0)
            self.assertNotEqual(call("encode", original, original, "--force").returncode, 0)
            self.assertEqual(restored.read_bytes(), original.read_bytes())


if __name__ == "__main__":
    unittest.main()
