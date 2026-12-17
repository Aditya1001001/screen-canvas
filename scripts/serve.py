#!/usr/bin/env python3
"""Serve a design round, save feedback next to it, and hand feedback to a coding agent.

Standard library only. Python 3.8+. Listens on 127.0.0.1 only.

  python3 serve.py [DIR] [--port 8765] [--open]
      Serve DIR (default: the current folder). Comments and verdicts made on the
      canvas are saved to feedback.json next to each canvas.html. If a server for
      the same folder is already running, print its address and exit.

  python3 serve.py wait [ROUND_DIR] [--timeout SECONDS]
      For the agent. Block until the user presses "Send to agent" on the canvas,
      then print the feedback and exit. Feedback sent while nobody was waiting is
      queued and printed straight away. Run it in the background if your agent can
      be woken by a finished background command; otherwise run it and wait.

  python3 serve.py reply [ROUND_DIR] "What changed" [--resolve 3 4]
      For the agent, after acting on feedback. Shows the message on the canvas and
      marks the listed comment numbers resolved.

Everything the canvas and agent exchange lives in ROUND_DIR/.screen-canvas/.
"""

import argparse
import json
import os
import signal
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STATE = ".screen-canvas"
LISTEN_FRESH = 5.0          # seconds a "listening" heartbeat stays valid
MAX_BODY = 5 * 1024 * 1024
SCAN_LIMIT = 4000           # files looked at when checking a round for changes


# ---------------------------------------------------------------- files

def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="." + path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, str(path))
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def inbox_numbers(round_dir: Path):
    d = round_dir / STATE / "inbox"
    out = []
    if d.is_dir():
        for p in d.glob("*.md"):
            if p.stem.isdigit():
                out.append(int(p.stem))
    return sorted(out)


def delivered(round_dir: Path) -> int:
    return int(read_json(round_dir / STATE / "delivered.json", {}).get("n", 0))


def listening(round_dir: Path) -> bool:
    p = round_dir / STATE / "listening"
    try:
        return time.time() - p.stat().st_mtime < LISTEN_FRESH
    except OSError:
        return False


def latest_change(round_dir: Path, thumbs: str):
    """Newest modification time of the round's own files, and of its thumbnails."""
    newest = 0.0
    seen = 0
    for root, dirs, files in os.walk(str(round_dir)):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__")]
        for name in files:
            if name.startswith(".") or name == "feedback.json":
                continue
            seen += 1
            if seen > SCAN_LIMIT:
                return newest, thumbs_time(round_dir, thumbs)
            try:
                newest = max(newest, os.stat(os.path.join(root, name)).st_mtime)
            except OSError:
                pass
    return newest, thumbs_time(round_dir, thumbs)


def thumbs_time(round_dir: Path, thumbs: str) -> float:
    d = (round_dir / thumbs).resolve()
    if not str(d).startswith(str(round_dir.resolve())) or not d.is_dir():
        return 0.0
    t = 0.0
    for p in d.glob("*.png"):
        try:
            t = max(t, p.stat().st_mtime)
        except OSError:
            pass
    return t


# ---------------------------------------------------------------- server

class Handler(SimpleHTTPRequestHandler):
    server_version = "screen-canvas"
    root = Path(".")
    verbose = False

    def end_headers(self):
        # Always serve fresh files, so the canvas shows the agent's latest changes.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        if self.verbose:
            super().log_message(fmt, *args)

    # -- helpers
    def special(self):
        """Return (endpoint, round_dir) for /any/dir/__endpoint, else (None, None)."""
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        head, _, name = path.rpartition("/")
        if not name.startswith("__"):
            return None, None
        target = Path(self.translate_path(head + "/")).resolve()
        root = self.root.resolve()
        if target != root and root not in target.parents:
            return name, None
        return name, target

    def reply_json(self, obj, code=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def same_origin(self) -> bool:
        # Refuse writes from other sites (and DNS rebinding): only this server's own pages may write.
        port = self.server.server_address[1]
        ok_hosts = {"127.0.0.1:%d" % port, "localhost:%d" % port}
        if self.headers.get("Host", "") not in ok_hosts:
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin in {"http://" + h for h in ok_hosts}

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("too large")
        return self.rfile.read(n).decode("utf-8") if n else ""

    # -- verbs
    def do_GET(self):
        name, rd = self.special()
        if name is None:
            return super().do_GET()
        if rd is None or not rd.is_dir():
            return self.reply_json({"error": "not found"}, 404)
        if name == "__feedback":
            p = rd / "feedback.json"
            return self.reply_json(read_json(p, {}))
        if name == "__status":
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            changed, shots = latest_change(rd, (q.get("thumbs") or [".shots"])[0])
            nums = inbox_numbers(rd)
            page = rd / Path((q.get("page") or ["canvas.html"])[0]).name
            dl = read_json(rd / STATE / "delivered.json", {})
            return self.reply_json({
                "listening": listening(rd),
                "sent": nums[-1] if nums else 0,
                "delivered": int(dl.get("n", 0)),
                "deliveredAt": dl.get("at", 0),
                "page": page.stat().st_mtime if page.is_file() else 0,
                "reply": read_json(rd / STATE / "reply.json", None),
                "changed": changed,
                "shots": shots,
            })
        if name == "__screen-canvas":
            return self.reply_json({"root": str(self.root.resolve())})
        return self.reply_json({"error": "unknown endpoint"}, 404)

    def do_HEAD(self):
        name, _ = self.special()
        if name is None:
            return super().do_HEAD()
        self.send_response(200)
        self.end_headers()

    def do_PUT(self):
        name, rd = self.special()
        if name != "__feedback":
            return self.reply_json({"error": "not allowed"}, 405)
        if not self.same_origin():
            return self.reply_json({"error": "forbidden"}, 403)
        if rd is None or not rd.is_dir():
            return self.reply_json({"error": "not found"}, 404)
        try:
            data = json.loads(self.body() or "{}")
        except ValueError:
            return self.reply_json({"error": "not valid JSON"}, 400)
        write_atomic(rd / "feedback.json", json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        return self.reply_json({"ok": True})

    def do_POST(self):
        name, rd = self.special()
        if name == "__feedback":
            return self.do_PUT()
        if name != "__send":
            return self.reply_json({"error": "not allowed"}, 405)
        if not self.same_origin():
            return self.reply_json({"error": "forbidden"}, 403)
        if rd is None or not rd.is_dir():
            return self.reply_json({"error": "not found"}, 404)
        try:
            data = json.loads(self.body() or "{}")
        except ValueError:
            return self.reply_json({"error": "not valid JSON"}, 400)
        text = str(data.get("text") or "").strip()
        if not text:
            return self.reply_json({"error": "nothing to send"}, 400)
        with SEND_LOCK:
            nums = inbox_numbers(rd)
            n = (nums[-1] if nums else 0) + 1
            write_atomic(rd / STATE / "inbox" / ("%04d.md" % n), text + "\n")
        return self.reply_json({"ok": True, "n": n, "listening": listening(rd)})


SEND_LOCK = threading.Lock()


def running_server(port: int):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/__screen-canvas" % port, timeout=0.6) as r:
            return json.loads(r.read().decode("utf-8")).get("root")
    except Exception:
        return None


def serve(args) -> int:
    root = Path(args.dir).resolve()
    if not root.is_dir():
        print("Not a folder: %s" % root, file=sys.stderr)
        return 1
    Handler.root = root
    Handler.verbose = args.verbose
    handler = lambda *a, **k: Handler(*a, directory=str(root), **k)  # noqa: E731

    httpd = None
    for port in range(args.port, args.port + 20):
        other = running_server(port)
        if other == str(root):
            print_urls(root, port, already=True)
            if args.open:
                webbrowser.open(first_url(root, port))
            return 0
        if other:
            continue
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
            break
        except OSError:
            continue
    if httpd is None:
        print("No free port between %d and %d." % (args.port, args.port + 19), file=sys.stderr)
        return 1
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    print_urls(root, port)
    sys.stdout.flush()
    if args.open:
        webbrowser.open(first_url(root, port))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


def canvases(root: Path):
    out = []
    for p in sorted(root.rglob("canvas.html")):
        if not any(part.startswith(".") or part == "node_modules" for part in p.relative_to(root).parts):
            out.append(p)
        if len(out) >= 20:
            break
    return out


def first_url(root: Path, port: int) -> str:
    c = canvases(root)
    rel = c[0].relative_to(root).as_posix() if c else ""
    return "http://127.0.0.1:%d/%s" % (port, urllib.parse.quote(rel))


def print_urls(root: Path, port: int, already=False):
    print(("Already serving %s" if already else "Serving %s") % root)
    c = canvases(root)
    if not c:
        print("  http://127.0.0.1:%d/" % port)
    for p in c:
        print("  http://127.0.0.1:%d/%s" % (port, urllib.parse.quote(p.relative_to(root).as_posix())))
    if not already:
        print("Feedback is saved to feedback.json next to each canvas. Ctrl+C stops the server.")


# ---------------------------------------------------------------- agent side

def wait(args) -> int:
    rd = Path(args.dir).resolve()
    if not rd.is_dir():
        print("Not a folder: %s" % rd, file=sys.stderr)
        return 1
    state = rd / STATE
    state.mkdir(parents=True, exist_ok=True)
    beat = state / "listening"

    def stop(*_):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, stop)
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, stop)

    deadline = time.time() + args.timeout if args.timeout else None
    last_beat = 0.0
    try:
        while True:
            now = time.time()
            if now - last_beat >= 1.5:
                beat.write_text(str(os.getpid()), encoding="utf-8")
                last_beat = now
            done = delivered(rd)
            todo = [n for n in inbox_numbers(rd) if n > done]
            if todo:
                parts = []
                for n in todo:
                    try:
                        parts.append((state / "inbox" / ("%04d.md" % n)).read_text(encoding="utf-8").strip())
                    except OSError:
                        pass
                write_atomic(state / "delivered.json", json.dumps({"n": todo[-1], "at": now}) + "\n")
                print("\n\n---\n\n".join(parts))
                print(after_text(rd))
                return 0
            if deadline and now >= deadline:
                print("No feedback yet (waited %d seconds). Run the same command again to keep waiting." % args.timeout)
                return 0
            time.sleep(0.4)
    finally:
        try:
            beat.unlink()
        except OSError:
            pass


def after_text(rd: Path) -> str:
    me = Path(__file__).resolve()
    q = lambda s: '"%s"' % s if " " in s else s  # noqa: E731
    return (
        "\n---\n"
        "When you have made these changes:\n"
        "1. Tell the user on the canvas what changed (comment numbers you dealt with get resolved):\n"
        "   python3 %s reply %s \"<one or two sentences>\" --resolve <comment numbers>\n"
        "2. Start waiting for the next round of feedback again:\n"
        "   python3 %s wait %s\n"
        "The canvas reloads changed screens by itself while serve.py is running.\n"
        "Full feedback, including resolved comments, is in %s"
    ) % (q(str(me)), q(str(rd)), q(str(me)), q(str(rd)), rd / "feedback.json")


def reply(args) -> int:
    rd = Path(args.dir).resolve()
    if not rd.is_dir():
        print("Not a folder: %s" % rd, file=sys.stderr)
        return 1
    msg = " ".join(args.message).strip()
    data = {"n": delivered(rd), "at": time.time(), "text": msg, "resolve": sorted(set(args.resolve or []))}
    write_atomic(rd / STATE / "reply.json", json.dumps(data) + "\n")
    print("Shown on the canvas." if msg else "Done.")
    return 0


# ---------------------------------------------------------------- cli

def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv and argv[0] in ("wait", "reply") else "serve"
    if cmd != "serve":
        argv = argv[1:]

    if cmd == "wait":
        p = argparse.ArgumentParser(prog="serve.py wait", description="Wait for feedback sent from the canvas, print it, exit.")
        p.add_argument("dir", nargs="?", default=".", help="the round folder (holds canvas.html)")
        p.add_argument("--timeout", type=int, default=0, help="give up after this many seconds (default: wait forever)")
        return wait(p.parse_args(argv))
    if cmd == "reply":
        p = argparse.ArgumentParser(prog="serve.py reply", description="Show a message on the canvas after acting on feedback.")
        p.add_argument("dir", help="the round folder (holds canvas.html)")
        p.add_argument("message", nargs="*", help="what changed, in a sentence or two")
        p.add_argument("--resolve", type=int, nargs="*", metavar="N", help="comment numbers to mark resolved")
        return reply(p.parse_args(argv))

    p = argparse.ArgumentParser(prog="serve.py", description="Serve design rounds and save canvas feedback to feedback.json.",
                                epilog="Other commands: 'serve.py wait --help', 'serve.py reply --help'.")
    p.add_argument("dir", nargs="?", default=".", help="folder to serve (default: current folder)")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--open", action="store_true", help="open the canvas in the browser")
    p.add_argument("--verbose", action="store_true", help="log every request")
    return serve(p.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
