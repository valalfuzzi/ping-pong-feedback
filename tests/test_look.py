import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import look  # noqa: E402
import pingpong  # noqa: E402

OK = {"bg": "#fff", "text": "#111111", "accent": "#0055ff"}


class Look(unittest.TestCase):
    def test_three_colors_are_enough(self):
        css, files, own = look.build({"colors": OK}, ROOT)
        self.assertTrue(own)
        self.assertEqual(files, {})
        for name in ("surface", "border", "muted", "on-button", "ball"):
            self.assertIn(f"--{name}:#", css)
        self.assertNotIn("prefers-color-scheme", css)  # no dark colors given, so it stays as is

    def test_example_works_in_both_modes(self):
        css, _, _ = look.build(json.loads((ROOT / "examples" / "theme.json").read_text()), ROOT)
        self.assertIn("prefers-color-scheme:dark", css)

    def test_secondary_text_is_readable(self):
        for colors in (OK, {"bg": "#101418", "text": "#e6edf3", "accent": "#39d353"},
                       {"bg": "#ffffff", "text": "#767676", "accent": "#ffee00"}):
            css = look._colors(colors, "x")
            muted = css.split("--muted:")[1][:7]
            self.assertGreaterEqual(look.contrast(muted, colors["bg"]), 4.5)

    def test_rejects_what_would_break_the_page(self):
        for bad in ([], {"colors": {}}, {"colors": {**OK, "text": "red;}body{display:none"}},
                    {"colors": {**OK, "text": "#eeeeee"}}, {"colors": {**OK, "extra": "#fff"}},
                    {"colors": OK, "fonts": {"body": "x\";}</style>"}},
                    {"colors": OK, "fonts": {"bodyFile": "/etc/hosts"}},
                    {"colors": OK, "radius": "9px"}, {"colors": OK, "shadow": "big"}, {"other": 1}):
            if not bad:
                continue  # empty means "use the default look"
            with self.subTest(bad), self.assertRaises(ValueError):
                look.build(bad, ROOT)

    def test_order_questions_then_saved_then_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            saved = Path(tmp) / "theme.json"
            self.assertFalse(pingpong.find_theme({}, ROOT, saved)[2])
            saved.write_text(json.dumps({"colors": {**OK, "accent": "#aa0000"}}))
            self.assertIn("--accent:#aa0000", pingpong.find_theme({}, ROOT, saved)[0])
            self.assertIn("--accent:#0055ff", pingpong.find_theme({"theme": {"colors": OK}}, ROOT, saved)[0])
            self.assertFalse(pingpong.find_theme({"theme": False}, ROOT, saved)[2])

    def test_default_fonts_are_in_the_repo(self):
        for f in look.DEFAULT_FONTS.values():
            self.assertTrue(f.is_file(), f)


if __name__ == "__main__":
    unittest.main()
