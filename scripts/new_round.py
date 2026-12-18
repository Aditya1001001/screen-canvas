#!/usr/bin/env python3
"""Start a design round: a folder with app.html (from the starter) and canvas.html (configured).

Usage:
  python3 new_round.py <round-dir> --screens home,settings --iterations 3
          [--title "Project · Round 2"] [--frame desktop|tablet|phone] [--theme dark] [--prefix r2]

Each screen becomes a row and each iteration a column. Every frame shows a loud MISSING card
until you write its V['<screen><N>'] function in app.html. Standard library only, Python 3.8+.
"""
import argparse
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
STARTER = SKILL / "assets" / "app-starter.html"
CANVAS = SKILL / "assets" / "canvas.html"


def default_prefix(name):
    m = re.search(r"(\d+)$", name)
    if m:
        return f"r{m.group(1)}"
    return (re.sub(r"[^a-z0-9]", "", name.lower()) or "r")[:6]


def screen_stubs(screens):
    out = []
    for s in screens:
        out.append(f"""/* {s}
   Intent: <one sentence on what the user came to do here>
   Answers: <the one question this screen answers>
   Primary action: <exactly one>
   Above the fold: <the 3–5 things that earn a place there>
   One click away: <everything else, and where it lives> */
// V.{s}1=()=>({{html:desk(`<h1 class="P-h1">…</h1>`)}});
""")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("round_dir")
    ap.add_argument("--screens", required=True, help="screen ids, comma-separated (lowercase, used in #hash)")
    ap.add_argument("--iterations", type=int, default=3)
    ap.add_argument("--title", help='canvas title, e.g. "Project · Round 2"')
    ap.add_argument("--note", default="", help="what this round explores, in one line")
    ap.add_argument("--frame", default="desktop", help="desktop, tablet, phone or WxH (default desktop)")
    ap.add_argument("--theme", default="dark", help="canvas colour: dark, light, black, paper or #hex")
    ap.add_argument("--prefix", help="CSS class prefix for this round (default from the folder name, e.g. r2)")
    ap.add_argument("--force", action="store_true", help="overwrite app.html and canvas.html if they exist")
    a = ap.parse_args()

    d = Path(a.round_dir)
    screens = [s.strip().lower() for s in a.screens.split(",") if s.strip()]
    bad = [s for s in screens if not re.fullmatch(r"[a-z][a-z0-9-]*", s)]
    if bad:
        sys.exit(f"screen ids must be lowercase letters, digits and dashes, starting with a letter: {', '.join(bad)}")
    if len(set(screens)) != len(screens):
        sys.exit("screen ids must be unique")
    if a.iterations < 1:
        sys.exit("--iterations must be at least 1")
    targets = [d / "app.html", d / "canvas.html"]
    if not a.force and any(t.exists() for t in targets):
        sys.exit(f"{d} already has app.html or canvas.html. Use a new folder per round, or --force.")
    m = re.fullmatch(r"(\d+)x(\d+)", a.frame)
    frame = {"w": int(m.group(1)), "h": int(m.group(2))} if m else a.frame
    if not m and frame not in ("desktop", "tablet", "phone"):
        sys.exit("--frame must be desktop, tablet, phone or WxH")

    d.mkdir(parents=True, exist_ok=True)
    name = d.resolve().name
    prefix = re.sub(r"[^a-z0-9]", "", (a.prefix or default_prefix(name)).lower()) or "r"
    title = a.title or name

    # app.html: the starter, with this round's prefix, title and one stub per screen
    app = STARTER.read_text(encoding="utf-8")
    start, end = app.index("/* @screens */"), app.index("/* @end-screens */")
    app = app[:start] + screen_stubs(screens) + app[end + len("/* @end-screens */"):]
    app = re.sub(r"(?<![\w-])s-(?=[a-z])", f"{prefix}-", app).replace("P-h1", f"{prefix}-h1")
    app = app.replace('Class names start with "s-".', f'Class names start with "{prefix}-".')
    app = app.replace("<title>Design round</title>", f"<title>{title}</title>")
    app = app.replace("const SCREENS=['home'], ITERATIONS=2;",
                      f"const SCREENS={json.dumps(screens)}, ITERATIONS={a.iterations};")
    (d / "app.html").write_text(app, encoding="utf-8")

    # canvas.html: the canvas, with one row per screen and one frame per iteration
    cfg = {"title": title, "note": a.note, "frame": frame, "theme": a.theme, "groups": [
        {"title": s.replace("-", " ").capitalize(), "sub": "", "frames": [
            {"name": str(n), "src": f"app.html?frame=1&v={n}#{s}", "note": ""}
            for n in range(1, a.iterations + 1)]} for s in screens]}
    canvas = CANVAS.read_text(encoding="utf-8")
    canvas = re.sub(r'(<script type="application/json" id="canvas-config">)(.*?)(</script>)',
                    lambda mm: mm.group(1) + "\n" + json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" + mm.group(3),
                    canvas, count=1, flags=re.S)
    (d / "canvas.html").write_text(canvas, encoding="utf-8")

    print(f"Made {d}/app.html and {d}/canvas.html: {len(screens)} screens × {a.iterations} iterations, "
          f"class prefix {prefix}-.")
    print("Next: fill in each screen's budget, write its V functions, and name the frames in canvas-config.")


if __name__ == "__main__":
    main()
