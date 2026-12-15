"""Run with: python3 -m unittest discover -s tests   (no internet, invented data)"""
import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pingpong  # noqa: E402

SPEC = {"title": "Test", "cards": [{"title": "One", "options": ["Yes", "No"]}]}


def post(url, text="hi", origin=None):
    host, key = url.split("/")[2:4]
    c = http.client.HTTPConnection(host, timeout=5)
    try:
        c.request("POST", f"/{key}/send", json.dumps({"text": text}), {"Origin": origin or f"http://{host}"})
        return c.getresponse().status
    finally:
        c.close()


class Prepare(unittest.TestCase):
    def test_examples_are_valid(self):
        for f in ("questions.json", "preguntas.json"):
            pingpong.prepare(json.loads((ROOT / "examples" / f).read_text("utf-8")), ROOT)

    def test_rejects_bad_files(self):
        card = [{"title": "a"}]
        for bad in ([], {}, {"title": "x"}, {"title": "x", "cards": [{}]},
                    {"title": "x", "cards": card, "lang": "fr"},
                    {"title": "x", "cards": [{"title": "a", "options": "yes"}]},
                    {"title": "x", "cards": [{"title": "a", "links": [{"url": "javascript:1"}]}]},
                    {"title": "x", "tabs": [{"preview": "missing.html", "cards": card}]}):
            with self.subTest(bad), self.assertRaises(ValueError):
                pingpong.prepare(bad, ROOT)

    def test_text_cannot_break_out_of_the_data_block(self):
        data, _ = pingpong.prepare({"title": "</script><b>", "cards": [{"title": "a"}]}, ROOT)
        self.assertNotIn("</script><b>", pingpong.build_page(data))


class WithServer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        (base / "secret.txt").write_text("no")
        (base / "v").mkdir()
        (base / "v" / "m.html").write_text("<p>hi")
        (base / "v" / ".env").write_text("no")
        spec = {"title": "x", "tabs": [{"preview": "v/m.html", "cards": [{"title": "a"}]}]}
        self.s = pingpong.Server(*pingpong.prepare(spec, base))
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def get(self, path, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.s.server_port, timeout=5)
        self.addCleanup(c.close)
        c.request("GET", path, headers=headers)
        r = c.getresponse()
        return r.status, r.read()

    def test_takes_one_answer_only(self):
        self.assertEqual(post(self.s.url, "mine"), 200)
        self.assertEqual(pingpong.wait(self.s, lambda: True), "mine")
        self.assertEqual(post(self.s.url, "another"), 409)
        self.assertEqual(self.s.answer, "mine")

    def test_other_sites_cannot_talk_to_the_chat(self):
        self.assertEqual(post(self.s.url, origin="https://evil.example"), 403)
        self.assertEqual(post(self.s.url, origin="null"), 403)  # what a sandboxed preview sends
        self.assertEqual(post(self.s.url.replace(self.s.key, "guess")), 403)
        self.assertEqual(self.get(f"/{self.s.key}/", Host="evil.example")[0], 404)
        self.assertFalse(self.s.done.is_set())

    def test_empty_is_not_an_answer(self):
        self.assertEqual(post(self.s.url, "  "), 400)
        self.assertFalse(self.s.done.is_set())

    def test_previews_stay_in_their_folder(self):
        root = f"/{self.s.key}/preview/0/"
        self.assertEqual(self.get(root + "m.html"), (200, b"<p>hi"))
        for bad in ("../secret.txt", "%2e%2e/secret.txt", ".env", "/etc/hosts"):
            self.assertEqual(self.get(root + bad)[0], 404, bad)

    def test_stops_waiting_when_the_chat_closes(self):
        self.assertIsNone(pingpong.wait(self.s, lambda: False, every=0.01))


class EndToEnd(unittest.TestCase):
    def run_it(self, *args, env=None, stdin=None):
        p = subprocess.Popen([sys.executable, str(ROOT / "pingpong.py"), "--no-open", *args],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             env={**{k: v for k, v in os.environ.items() if k != "CLAUDE_PID"}, **(env or {})})
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.kill)
        if stdin:
            p.stdin.write(stdin.encode())
        p.stdin.close()
        p.stdin = None
        return p, p.stdout.readline().decode().split(" at ")[1].strip()

    def test_prints_the_answer_and_cleans_up(self):
        with tempfile.TemporaryDirectory() as tmp:
            f, out = Path(tmp) / "q.json", Path(tmp) / "a.md"
            f.write_text(json.dumps(SPEC))
            p, url = self.run_it(str(f), "--out", str(out))
            self.assertEqual(post(url, "1. One: Sí ✓"), 200)
            printed, _ = p.communicate(timeout=10)
            self.assertEqual(p.returncode, 0)
            self.assertIn("1. One: Sí ✓", printed.decode("utf-8"))
            self.assertEqual(out.read_text("utf-8"), "1. One: Sí ✓\n")
            self.assertFalse(f.exists())

    def test_reads_from_stdin(self):
        p, url = self.run_it("-", stdin=json.dumps(SPEC))
        self.assertEqual(post(url), 200)
        p.communicate(timeout=10)
        self.assertEqual(p.returncode, 0)

    @unittest.skipIf(os.name != "posix", "only macOS and Linux can check this")
    def test_closed_chat_keeps_the_questions(self):
        gone = subprocess.Popen([sys.executable, "-c", ""])
        gone.wait()
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "q.json"
            f.write_text(json.dumps(SPEC))
            p, _ = self.run_it(str(f), env={"CLAUDE_PID": str(gone.pid)})
            p.communicate(timeout=10)
            self.assertEqual(p.returncode, 2)
            self.assertTrue(f.exists())


if __name__ == "__main__":
    unittest.main()
