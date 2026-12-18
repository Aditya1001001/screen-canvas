#!/usr/bin/env python3
"""Screenshot every frame of a design round and build one contact sheet per screen.

Usage:
  python3 shoot.py <round-dir> [--out DIR] [--rows 1,3] [--size WxH] [--no-canvas]
  python3 shoot.py <round-dir> --screens today,post --iterations 3   (no canvas.html)

With a canvas.html in the round, the screens, iterations and frame sizes come from its
canvas-config block. It also screenshots canvas.html itself, and reports JavaScript
errors, console errors and files that failed to load, per frame.

Needs Python 3.8+ (standard library only) and a Chrome-family browser: Chrome, Chromium,
Edge or Brave. Set CHROME=/path/to/browser or pass --browser if it isn't found.
It drives one headless browser over the DevTools protocol, the way Playwright does.
"""
import argparse
import base64
import html
import json
import os
import platform
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SIZES = {"phone": (390, 844), "tablet": (834, 1194), "desktop": (1440, 900)}
DEFAULT = SIZES["desktop"]


# ---------------------------------------------------------------- browser

def find_browser(explicit=None):
    if explicit:
        return explicit
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "chrome", "microsoft-edge", "microsoft-edge-stable", "msedge", "brave-browser"):
        p = shutil.which(name)
        if p:
            return p
    system = platform.system()
    cands = []
    if system == "Darwin":
        for app in ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser", "Google Chrome Canary"):
            for root in ("/Applications", str(Path.home() / "Applications")):
                cands.append(f"{root}/{app}.app/Contents/MacOS/{app}")
    elif system == "Windows":
        for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                cands += [rf"{base}\Google\Chrome\Application\chrome.exe",
                          rf"{base}\Microsoft\Edge\Application\msedge.exe",
                          rf"{base}\BraveSoftware\Brave-Browser\Application\brave.exe",
                          rf"{base}\Chromium\Application\chrome.exe"]
    for c in cands:
        if os.path.exists(c):
            return c
    return None


class WebSocket:
    """The little of RFC 6455 that the DevTools protocol needs."""

    def __init__(self, url):
        m = re.match(r"ws://([^:/]+):(\d+)(/.*)", url)
        host, port, path = m.group(1), int(m.group(2)), m.group(3)
        self.sock = socket.create_connection((host, port), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                           "Sec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("browser closed the connection")
            head += chunk
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError("websocket upgrade refused")
        self.buf = head.split(b"\r\n\r\n", 1)[1]

    def send(self, text):
        data = text.encode()
        n = len(data)
        hdr = bytes([0x81])
        if n < 126:
            hdr += bytes([0x80 | n])
        elif n < 65536:
            hdr += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            hdr += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        self.sock.sendall(hdr + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(max(65536, n - len(self.buf)))
            if not chunk:
                raise ConnectionError("browser closed the connection")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv(self):
        parts = []
        while True:
            b0, b1 = self._read(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            payload = self._read(n)
            op = b0 & 0x0F
            if op == 8:
                raise ConnectionError("browser closed the connection")
            if op in (0, 1, 2):
                parts.append(payload)
                if b0 & 0x80:
                    return b"".join(parts).decode()


class Browser:
    def __init__(self, path):
        self.profile = tempfile.mkdtemp(prefix="screen-canvas-shoot-")
        extra = []
        if platform.system() == "Linux" and hasattr(os, "geteuid") and os.geteuid() == 0:
            extra.append("--no-sandbox")  # Chrome refuses to run as root (containers) without it
        self.proc = subprocess.Popen(
            [path, *extra, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
             "--no-default-browser-check", "--mute-audio", "--allow-file-access-from-files",
             "--remote-debugging-port=0", f"--user-data-dir={self.profile}", "about:blank"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = Path(self.profile) / "DevToolsActivePort"
        deadline = time.time() + 30
        while not (port_file.exists() and len(port_file.read_text().split()) >= 2):
            if self.proc.poll() is not None or time.time() > deadline:
                self.close()
                raise RuntimeError(f"could not start {path}")
            time.sleep(0.05)
        port, ws_path = port_file.read_text().split()[:2]
        self.ws = WebSocket(f"ws://127.0.0.1:{port}{ws_path}")
        self.next_id = 0
        self.events = []

    def send(self, method, params=None, session=None, timeout=60):
        self.next_id += 1
        msg = {"id": self.next_id, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        deadline = time.time() + timeout
        while time.time() < deadline:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.next_id:
                if "error" in m:
                    raise RuntimeError(f"{method}: {m['error'].get('message')}")
                return m.get("result", {})
            self.events.append(m)
        raise TimeoutError(method)

    def wait_event(self, session, name, timeout):
        deadline = time.time() + timeout
        while True:
            for i, e in enumerate(self.events):
                if e.get("sessionId") == session and e.get("method") == name:
                    del self.events[i]
                    return e
            if time.time() > deadline:
                return None
            self.ws.sock.settimeout(max(0.05, deadline - time.time()))
            try:
                self.events.append(json.loads(self.ws.recv()))
            except socket.timeout:
                return None
            finally:
                self.ws.sock.settimeout(60)

    def shoot(self, url, out, size, wait_ms, full=False):
        """Open url at size, wait for it to settle, save a PNG, return a list of problems."""
        w, h = size
        target = self.send("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = self.send("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        problems = []
        try:
            for d in ("Page.enable", "Runtime.enable", "Log.enable"):
                self.send(d, session=session)
            self.send("Emulation.setDeviceMetricsOverride",
                      {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False}, session)
            # The canvas shows its shortcuts on a first visit; a screenshot doesn't want them.
            self.send("Page.addScriptToEvaluateOnNewDocument", {"source":
                      "try{localStorage.setItem('screen-canvas:seen-help','1')}catch(e){}"}, session)
            self.events = [e for e in self.events if e.get("sessionId") != session]
            self.send("Page.navigate", {"url": url}, session)
            if not self.wait_event(session, "Page.loadEventFired", 20):
                problems.append("page did not finish loading in 20 s")
            self.send("Runtime.evaluate", {"awaitPromise": True, "expression":
                      "Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,2000))])"
                      ".then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))"}, session)
            time.sleep(wait_ms / 1000)
            params = {"format": "png"}
            if full:
                params["captureBeyondViewport"] = True
            data = self.send("Page.captureScreenshot", params, session)["data"]
            Path(out).write_bytes(base64.b64decode(data))
            for e in self.events:
                if e.get("sessionId") != session:
                    continue
                p = e.get("params", {})
                if e["method"] == "Runtime.exceptionThrown":
                    d = p["exceptionDetails"]
                    text = (d.get("exception") or {}).get("description") or d.get("text", "")
                    problems.append(f"{text.splitlines()[0]} ({where(d.get('url'), d.get('lineNumber', 0) + 1)})")
                elif e["method"] == "Runtime.consoleAPICalled" and p.get("type") in ("error", "assert"):
                    args = " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", []))
                    problems.append(f"console.error: {args[:200]}")
                elif e["method"] == "Log.entryAdded" and p["entry"].get("level") == "error":
                    en = p["entry"]
                    if en.get("source") != "javascript":
                        problems.append(f"{en.get('text', '')[:200]} {where(en.get('url'), None)}".strip())
        finally:
            self.events = [e for e in self.events if e.get("sessionId") != session]
            try:
                self.send("Target.closeTarget", {"targetId": target})
            except Exception:
                pass
        return problems

    def close(self):
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()
        shutil.rmtree(self.profile, ignore_errors=True)


def where(url, line):
    name = Path((url or "").split("?")[0].split("#")[0]).name
    return f"{name}:{line}" if line else name


# ---------------------------------------------------------------- the round

def to_size(v, fallback):
    if isinstance(v, str) and v in SIZES:
        return SIZES[v]
    if isinstance(v, dict) and v.get("w") and v.get("h"):
        return int(v["w"]), int(v["h"])
    return fallback


def size_of(obj, fallback):
    return to_size(obj.get("size") or obj.get("frame"), fallback)


def read_config(round_dir):
    p = round_dir / "canvas.html"
    if not p.exists():
        return None
    m = re.search(r'<script[^>]*id="canvas-config"[^>]*>(.*?)</script>', p.read_text(encoding="utf-8"), re.S)
    if not m:
        sys.exit(f"{p}: no canvas-config block found")
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError as e:
        sys.exit(f"{p}: canvas-config is not valid JSON: {e}")


def resolve(round_dir, src):
    if re.match(r"^[a-z]+://", src):
        return src
    path, rest = re.match(r"([^?#]*)(.*)", src).groups()
    return (round_dir / path).resolve().as_uri() + rest


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def frame_id(src, used, given=None):
    """The id canvas.html gives a frame, so screenshots double as its thumbnails."""
    m = re.search(r"[?&]v=([^&#]+)[^#]*#([\w-]+)", src or "")
    base = given or (f"{m.group(2)}-v{m.group(1)}" if m else (slug(src or "") or "frame"))
    k, n = base, 2
    while k in used:
        k, n = f"{base}-{n}", n + 1
    used.add(k)
    return k


def plan(cfg, round_dir, override, screens, iterations):
    used = set()
    if screens:
        groups = [{"title": s, "frames": [{"name": str(v), "src": f"app.html?frame=1&v={v}#{s}"}
                                          for v in range(1, iterations + 1)]} for s in screens]
        cfg = {"groups": groups}
    base = size_of(cfg, DEFAULT)
    rows = []
    for gi, g in enumerate(cfg.get("groups", []), 1):
        gsize = size_of(g, base)
        rows.append({"title": g.get("title") or f"Row {gi}", "frames": [
            {"label": f.get("name") or f.get("src") or str(fi), "url": resolve(round_dir, f.get("src", "")),
             "id": frame_id(f.get("src", ""), used, f.get("id")),
             "size": override or size_of(f, gsize)} for fi, f in enumerate(g.get("frames", []), 1)]})
    return rows


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def contact_sheet(browser, title, shots, out_png):
    """Lay a row's screenshots out at half size on an HTML page, and screenshot that."""
    shots = [(label, png) for label, png in shots if Path(png).exists()]
    if not shots:
        return None
    cols = min(3, len(shots))
    dims = [tuple(v // 2 for v in png_size(png)) for _, png in shots]
    colw, rowh = max(w for w, _ in dims), max(h for _, h in dims)
    gap, cap, pad, head = 24, 28, 24, 34
    nrows = (len(shots) + cols - 1) // cols
    W = pad * 2 + cols * colw + (cols - 1) * gap
    H = pad * 2 + head + nrows * (rowh + cap) + (nrows - 1) * gap
    cells = "".join(f'<figure><figcaption>{html.escape(label)}</figcaption>'
                    f'<img src="{Path(png).resolve().as_uri()}" width="{w}" height="{h}"></figure>'
                    for (label, png), (w, h) in zip(shots, dims))
    page = f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;padding:{pad}px;background:#1e1f22;color:#e4e5e8;font:600 15px system-ui,sans-serif}}
h1{{margin:0;height:{head}px;font-size:17px}}
.g{{display:grid;grid-template-columns:repeat({cols},{colw}px);gap:{gap}px;align-items:start}}
figure{{margin:0}} figcaption{{height:{cap}px;color:#9aa0a8;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
img{{display:block;background:#fff;box-shadow:0 0 0 1px #2f3136}}</style>
<h1>{html.escape(title)}</h1><div class="g">{cells}</div>"""
    tmp = Path(out_png).with_suffix(".html")
    tmp.write_text(page, encoding="utf-8")
    try:
        browser.shoot(tmp.resolve().as_uri(), out_png, (W, H), 0)
    finally:
        tmp.unlink()
    return out_png


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("round_dir")
    ap.add_argument("--out", help="where to write screenshots (default: <round-dir>/.shots, "
                    "where the canvas also picks them up as thumbnails)")
    ap.add_argument("--rows", help="only these rows, 1-based, comma-separated")
    ap.add_argument("--size", help="shoot every frame at WxH instead of its own size")
    ap.add_argument("--screens", help="without canvas.html: screen ids (app.html#id), comma-separated")
    ap.add_argument("--iterations", type=int, default=1, help="without canvas.html: iterations per screen")
    ap.add_argument("--no-canvas", action="store_true", help="don't screenshot canvas.html itself")
    ap.add_argument("--browser", help="path to Chrome, Chromium, Edge or Brave")
    ap.add_argument("--wait", type=int, default=300, help="extra ms to wait after each page loads (default 300)")
    a = ap.parse_args()

    round_dir = Path(a.round_dir).resolve()
    if not round_dir.is_dir():
        sys.exit(f"not a folder: {round_dir}")
    override = None
    if a.size:
        m = re.fullmatch(r"(\d+)x(\d+)", a.size)
        if not m:
            sys.exit("--size must look like 1320x900")
        override = (int(m.group(1)), int(m.group(2)))
    cfg = read_config(round_dir)
    if not cfg and not a.screens:
        sys.exit("No canvas.html in the round. Pass --screens and --iterations.")
    rows = plan(cfg, round_dir, override, a.screens.split(",") if a.screens else None, a.iterations)
    wanted = {int(x) for x in a.rows.split(",")} if a.rows else None

    path = find_browser(a.browser)
    if not path:
        sys.exit("No Chrome-family browser found. Install Chrome, Chromium, Edge or Brave, "
                 "or set CHROME=/path/to/browser.")
    out = Path(a.out).resolve() if a.out else round_dir / ".shots"
    out.mkdir(parents=True, exist_ok=True)

    browser = Browser(path)
    problems, sheets = [], []
    started = time.time()
    try:
        for ri, r in enumerate(rows, 1):
            if wanted and ri not in wanted:
                continue
            shots = []
            for fi, f in enumerate(r["frames"], 1):
                png = out / f"{f['id']}.png"
                for p in browser.shoot(f["url"], str(png), f["size"], a.wait):
                    problems.append(f"{r['title']} · {f['label']}: {p}")
                shots.append((f["label"], png))
            sheet = contact_sheet(browser, r["title"], shots, str(out / f"_sheet-{ri}-{slug(r['title']) or 'row'}.png"))
            if sheet:
                sheets.append(sheet)
        canvas_png = None
        if cfg and not a.no_canvas:
            canvas_png = out / "_canvas.png"
            for p in browser.shoot((round_dir / "canvas.html").as_uri(), str(canvas_png), (1600, 1000), 1500):
                if p.startswith("Failed to load resource") and p.endswith(".png"):
                    continue  # thumbnails that don't exist yet are fine
                if any(x.endswith(": " + p) for x in problems):
                    continue  # already reported for the frame it came from
                problems.append(f"canvas.html: {p}")
    finally:
        browser.close()

    print(f"Shot {sum(len(r['frames']) for i, r in enumerate(rows, 1) if not wanted or i in wanted)} frames "
          f"with {Path(path).name} in {time.time() - started:.1f} s.\n")
    print("Contact sheets, one per screen. Look at every one:")
    for s in sheets:
        print(f"  {s}")
    if canvas_png:
        print(f"\nThe canvas itself:\n  {canvas_png}")
    if problems:
        print("\nProblems:")
        for p in problems:
            print(f"  {p}")
        return 1
    print("\nNo errors in the console.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
