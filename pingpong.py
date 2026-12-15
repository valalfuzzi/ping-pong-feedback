#!/usr/bin/env python3
"""Ping Pong: your AI asks on a page, your answers go back to the chat that asked.

    python3 pingpong.py questions.json

Serves one page on this computer, opens it in the browser and waits. When the person
presses Send, it prints the answers and exits, so the program that ran the command (the
AI chat) gets them. Then the page is gone and the questions file is deleted.

Standard library only. The questions format and how to change the look are in SKILL.md.
https://github.com/valalfuzzi/ping-pong-feedback - MIT
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

import look

HERE = Path(__file__).resolve().parent
PAGE = HERE / "page.html"
MY_THEME = HERE / "theme.json"  # the person's saved look, never part of the repo
MAX_BYTES = 1_000_000
LANGS = ("en", "es")
# The page cannot load anything from, or send anything to, the internet.
CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
       "img-src data:; font-src 'self'; connect-src 'self'; frame-src 'self'; base-uri 'none'; form-action 'none'")


def _card(card, where: str) -> dict:
    if not isinstance(card, dict) or not str(card.get("title") or "").strip():
        raise ValueError(f"{where}: missing \"title\"")
    links = []
    for link in card.get("links") or []:
        url = str(link.get("url", "")) if isinstance(link, dict) else ""
        if not url.startswith(("https://", "http://")):
            raise ValueError(f"{where}: links need a \"url\" that starts with http:// or https://")
        links.append({"url": url, "label": str(link.get("label") or url)})
    options = card.get("options") or []
    if not isinstance(options, list):
        raise ValueError(f"{where}: \"options\" must be a list")
    return {
        "title": str(card["title"]),
        "status": str(card.get("status") or ""),
        "text": str(card.get("text") or ""),
        "question": str(card.get("question") or ""),
        "options": [str(o) for o in options],
        "multi": bool(card.get("multi")),
        "links": links,
    }


def prepare(spec, base: Path):
    """Check the questions. Returns the page data and each tab's preview file (or None)."""
    if not isinstance(spec, dict) or not str(spec.get("title") or "").strip():
        raise ValueError("missing \"title\"")
    lang = spec.get("lang") or "en"
    if lang not in LANGS:
        raise ValueError(f"\"lang\" must be one of: {', '.join(LANGS)}")
    raw = spec.get("tabs") or [{"cards": spec.get("cards")}]
    tabs, previews = [], []
    for i, tab in enumerate(raw):
        where = f"tab {i + 1}"
        cards = [_card(c, f"{where}, card {j + 1}") for j, c in enumerate(tab.get("cards") or [])]
        if not cards:
            raise ValueError(f"{where}: needs at least one card")
        preview = None
        if tab.get("preview"):
            preview = (base / tab["preview"]).resolve()
            if not preview.is_file():
                raise ValueError(f"{where}: preview not found: {preview}")
        previews.append(preview)
        tabs.append({"name": str(tab.get("name") or i + 1), "cards": cards,
                     "preview": f"preview/{i}/{preview.name}" if preview else None})
    return {"title": str(spec["title"]), "intro": str(spec.get("intro") or ""),
            "chat": str(spec.get("chat") or ""), "lang": lang, "tabs": tabs}, previews


def find_theme(spec: dict, base: Path, saved: Path = None):
    """The theme in the questions, else the saved one, else the default. "theme": false = default."""
    saved = saved or MY_THEME
    if "theme" in spec:
        return look.build(spec["theme"], base)
    if saved.is_file():
        try:
            return look.build(json.loads(saved.read_text("utf-8-sig")), saved.parent)
        except ValueError as e:
            raise ValueError(f"{saved}: {e}")
    return look.build(None, base)


def build_page(data: dict, css: str = look.DEFAULT_CSS, own: bool = False) -> str:
    # "<" is escaped so no text can close the data block and run as code.
    return (PAGE.read_text("utf-8")
            .replace("__LANG__", data["lang"])
            .replace("__LOOK__", "own" if own else "default")
            .replace("/*__THEME__*/", css)
            .replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")))


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, data: dict, previews: list, theme=None):
        super().__init__(("127.0.0.1", 0), Handler)
        css, self.fonts, own = theme or look.build(None, HERE)
        self.page = build_page(data, css, own).encode("utf-8")
        self.previews = previews
        self.key = secrets.token_urlsafe(16)
        self.address = f"127.0.0.1:{self.server_port}"
        self.url = f"http://{self.address}/{self.key}/"
        self.answer = None
        self.done = threading.Event()
        self.lock = threading.Lock()

    def preview_file(self, rest: str):
        """A file of a preview. Never outside that preview's folder, never a hidden file."""
        n, _, name = rest.partition("/")
        if not n.isdigit() or int(n) >= len(self.previews) or not self.previews[int(n)]:
            return None
        folder = self.previews[int(n)].parent
        target = (folder / unquote(name)).resolve()
        try:
            parts = target.relative_to(folder).parts
        except ValueError:
            return None
        if any(p.startswith(".") for p in parts) or not target.is_file():
            return None
        return target


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):  # stdout is only for the answers
        pass

    def _reply(self, code: int, body: bytes = b"", kind: str = "text/plain; charset=utf-8", csp=None):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        if csp:
            self.send_header("Content-Security-Policy", csp)
        self.end_headers()
        self.wfile.write(body)

    def _route(self):
        """What follows the secret key, or None if the request is not from our page."""
        prefix = f"/{self.server.key}/"
        path = urlsplit(self.path).path
        if self.headers.get("Host") != self.server.address or not path.startswith(prefix):
            return None
        return path[len(prefix):]

    def do_GET(self):
        route = self._route()
        if route == "":
            return self._reply(200, self.server.page, "text/html; charset=utf-8", CSP)
        if route == "ping":
            return self._reply(200, b"pong")
        if route and route.startswith("font/") and route[5:] in self.server.fonts:
            f = self.server.fonts[route[5:]]
            return self._reply(200, f.read_bytes(), f"font/{f.suffix.lower()[1:]}")
        if route and route.startswith("preview/"):
            f = self.server.preview_file(route[len("preview/"):])
            if f:
                kind = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                if kind.startswith("text/"):
                    kind += "; charset=utf-8"
                # Sandboxed even if someone opens the preview on its own.
                return self._reply(200, f.read_bytes(), kind, "sandbox allow-scripts")
        self._reply(404)

    def do_POST(self):
        # This text reaches the AI as the person's own words, so only our page may send it.
        if self._route() != "send" or self.headers.get("Origin") != f"http://{self.server.address}":
            return self._reply(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BYTES:
                return self._reply(413)
            text = json.loads(self.rfile.read(size))["text"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self._reply(400)
        with self.server.lock:
            if self.server.answer is not None:
                return self._reply(409)
            self.server.answer = text
        self._reply(200, b"ok")
        self.server.done.set()


def chat_watcher():
    """Returns a function that says whether the chat that ran this is still open."""
    if os.name != "posix":
        return lambda: True
    parent = os.getppid()
    claude = os.environ.get("CLAUDE_PID", "")  # set by Claude Code

    def alive() -> bool:
        if os.getppid() != parent:
            return False
        if claude.isdigit():
            try:
                os.kill(int(claude), 0)  # signal 0 only asks; it does not stop anything
            except ProcessLookupError:
                return False
            except PermissionError:
                pass
        return True
    return alive


def wait(server: Server, alive, every: float = 2.0):
    """The answers, or None if the chat was closed first."""
    while not server.done.wait(every):
        if not alive():
            return None
    return server.answer


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Ask on a page; the answers come back to this chat.")
    ap.add_argument("questions", help="JSON file with the questions, or - to read them from stdin")
    ap.add_argument("--out", type=Path, help="also save the answers here (for AIs that can't wait)")
    ap.add_argument("--keep", action="store_true", help="don't delete the questions file after sending")
    ap.add_argument("--no-open", action="store_true", help="print the address, don't open the browser")
    args = ap.parse_args(argv)
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    source = None if args.questions == "-" else Path(args.questions).resolve()
    try:
        raw = sys.stdin.read() if source is None else source.read_text("utf-8-sig")
        spec, base = json.loads(raw), source.parent if source else Path.cwd()
        data, previews = prepare(spec, base)
        theme = find_theme(spec, base)
    except (OSError, ValueError) as e:
        print(f"Can't open the page: {e}", file=sys.stderr)
        return 1

    # With --out it may be running on its own on purpose, so there is no chat to watch.
    alive = (lambda: True) if args.out else chat_watcher()
    server = Server(data, previews, theme)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Waiting for answers at {server.url}", flush=True)
    if not args.no_open:
        webbrowser.open(server.url)

    try:
        text = wait(server, alive)
    except KeyboardInterrupt:
        text = None
    if text is None:
        return 2
    print(f"\nAnswers to \"{data['title']}\":\n\n{text}", flush=True)
    if args.out:
        args.out.write_text(text + "\n", "utf-8")
    if source and not args.keep:
        source.unlink()
    time.sleep(0.5)  # let the page receive its "ok"
    server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
