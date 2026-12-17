import unittest
import json
from tools.check import ROOT, check, validate


class Profiles(unittest.TestCase):
    def test_builtins(self):
        for name in ("decolibre", "kanji", "tv"):
            check(ROOT / "profiles" / (name + ".json"))

    def test_invalid(self):
        for change in ({"columns": 5}, {"accent": "red"}, {"version": True},
                       {"title": " "}, {"tiles": []}, {"shell": "anything"},
                       {"tiles": [{"label": "X", "package": "https://example.org"}]},
                       {"tiles": [{"label": "X", "package": "org.decolibre.home"}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(dict(json.loads((ROOT / "profiles/kanji.json").read_text()), **change))
