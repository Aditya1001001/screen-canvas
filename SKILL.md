---
name: screen-canvas
description: Design app screens as HTML mockups and lay every iteration side by side on a pannable, Figma-like canvas (rows are screens, columns are iterations). Use when the user wants to explore or redesign UI screens, see several variants of a screen at once, run design rounds, or compare layouts before building. Covers mapping the user journey, setting an information budget per screen, building the variants, checking them with screenshots, and presenting a round for feedback.
---

# Screen canvas

This skill runs design rounds. Each round is a folder holding two files:

- `app.html` renders any screen in any iteration, addressed by URL (`?frame=1&v=N#screen`).
- `canvas.html` shows every screen and iteration at once. Rows are screens, columns are iterations. The user can pan and zoom.

Nothing toggles. If two things should be compared, each gets its own frame.

## 1. Map the journey before drawing anything

List every screen a user passes through, not just the obvious core screens. Check each of these and say which apply:

- **Entry and first run:** sign-up, describing the product, setup choices.
- **Waiting states:** first data loading, a backfill in progress.
- **First useful result:** the first time the core screen has content.
- **Core loop:** the screens people return to every visit.
- **Detail and drill-down:** what one click from the core loop opens.
- **Edge states:** empty, quiet period, error, too much data.
- **Settings and account:** data sources, billing, integrations.

Show the user the list and ask which screens this round covers. A round that only polishes the core screens leaves the journey unknown.

## 2. Set an information budget for each screen

Most mockups fail by showing too much. Before building, write down for each screen:

- **Intent:** one sentence on what the user came to do here.
- **The one question it answers:** for example, "what should I do this week?"
- **Primary action:** exactly one.
- **Above the fold:** the 3–5 things that earn a place there, and nothing else.
- **One click away:** everything else, behind hover, a rail, a drawer or a detail page.

Spread the iterations along density. Make **iteration 1 the sparsest** version that still meets the intent. Then add one thing at a time, so the user can point to where it starts to feel like too much. Record the budget as a comment at the top of each screen's render function.

## 3. Gather references (optional)

If you have a source of real app screens (for example a Mobbin MCP server, or screenshots the user shares), find 2–4 shipped references per screen. Say what to borrow from each, and let the user pick before building. Save their picks wherever the project keeps notes for agents, so later rounds can reuse them.

## 4. Build `app.html`

- Use one file per round: `docs/design/roundN/app.html`, or wherever the project keeps design work.
- Route with `?v=N` (iteration) and `#screen`. Make `?frame=1` hide anything outside the product window.
- Render only the requested screen: one function per screen and iteration (`V[screen+N]`) returns `{html, draw}`. Keep shared data, chart helpers and components above those functions.
- Use real data where the project has it. Mark every sample or illustrative number in the UI itself, with a small "SAMPLE" or "ILLUSTRATIVE" tag.
- **Reuse with care.** When reusing CSS from an earlier round, check new class names against the old ones. Generic names like `.row` and `.big` collide and silently break layouts. Prefix new ones.
- Follow the project's design rules (AGENTS.md, CLAUDE.md, GEMINI.md, .cursor/rules or whatever the project uses, plus any saved notes) and the user's stated dislikes. Don't add toggles or mockup controls to the screens.

## 5. Build `canvas.html`

Copy `assets/canvas.html` into the round folder and **edit only the JSON block with `id="canvas-config"`** at the top:

```json
{
  "title": "Project · Round 5",
  "note": "What this round explores, in one line",
  "frame": "desktop",
  "theme": "dark",
  "groups": [
    {
      "title": "Brief",
      "sub": "What varies across this row",
      "frames": [
        { "name": "1 · Sparsest", "src": "app.html?frame=1&v=1#brief", "note": "Flat buttons" }
      ]
    }
  ]
}
```

- `frame` (on the canvas, a group or a single frame) is `"phone"` (390×844), `"tablet"` (834×1194), `"desktop"` (1440×900) or `{"w": 1320, "h": 900}`.
- `theme` sets the canvas colour: `"dark"` (default), `"light"` (Figma's default light grey), `"black"`, `"paper"`, or any hex colour such as `"#2d4a6b"`. Pick one the designs stand out against: light UIs on dark or black, dark UIs on light or paper. The user can change it from the canvas, and their choice wins.
- One row per screen, one frame per iteration. Keep `sub` to one line; longer text is cut off.
- The canvas keeps row names, labels and frames from overlapping. The user can still resize or duplicate frames at other sizes while reviewing.

## 6. Check before showing

```sh
python3 <skill-dir>/scripts/shoot.py <round-dir>
```

It reads the rows, iterations and sizes from `canvas.html`, screenshots every frame at its own size in a headless Chrome-family browser (Chrome, Chromium, Edge or Brave), and prints:

- one contact sheet per screen
- a screenshot of `canvas.html` itself
- every JavaScript error, `console.error` and file that failed to load, per frame. It exits with 1 if there were any.

Look at every sheet and fix:

- broken layouts
- overlapping text
- empty charts
- anything it reported

Then run it again. Use `--rows 2,3` to re-check only the rows you changed. If no browser is found, set `CHROME=/path/to/browser`.

The screenshots go to `<round-dir>/.shots/`, where the canvas also uses them as thumbnails for screens far from view. Don't commit `.shots/`.

## 7. Present the round and listen for feedback

Start the server for the round folder. Run it in the background, or in a separate terminal, so it keeps running:

```sh
python3 <skill-dir>/scripts/serve.py <round-dir> --open
```

On Windows use `python` or `py` instead of `python3`. It needs Python 3.8 or later and nothing else.

It prints the canvas address (`http://127.0.0.1:8765/...`), and saves the user's comments and keep / maybe / drop marks to `feedback.json` in the round folder. If it is already running for that folder, it prints the address and exits. Opening `canvas.html` as a file also works, but then feedback stays in the browser and can't be sent to you.

Then tell the user:

- the canvas address
- a short table of what each iteration tries
- anything marked sample or illustrative
- that they can leave comments, mark frames keep / maybe / drop, and press **Send to agent** when ready

Then wait for their feedback:

```sh
python3 <skill-dir>/scripts/serve.py wait <round-dir>
```

It blocks until the user presses Send to agent, prints the feedback as Markdown and exits. Feedback sent while nobody was waiting is queued and printed at once.

- **If your agent can run a command in the background and gets woken up when it finishes**, run `wait` that way, so you can keep talking to the user while you wait. If background commands have a time limit, add `--timeout <seconds>` under that limit and start `wait` again when it times out.
- **Otherwise** run `wait` in the foreground. Or skip it: the user can press **Copy as prompt** on the canvas and paste the feedback into the chat.

The feedback lists each open comment with its screen, its position in screen pixels, and the element it points at when known (for example `button "Export CSV"`). It also lists the verdicts and any sizes the user tried. Comments marked `(new)` arrived since the last send. Act on the feedback in `app.html` (or start the next round if the user asks). Then close the loop:

```sh
python3 <skill-dir>/scripts/serve.py reply <round-dir> "What changed, in a sentence or two" --resolve 3 4
```

The message shows as a reply on each listed comment, and those comments are marked resolved. List the comments you dealt with so the user sees your reply where they left the feedback. Changed screens reload on the canvas by themselves while the server runs. Then run `wait` again for the next batch.

Don't commit mockups, `feedback.json` or the `.screen-canvas/` folder (where the server and `wait` pass messages) unless the user asks. Start each new round in a new folder, so earlier rounds stay comparable. At the start of a new round, read the previous round's `feedback.json` and say what carries forward.
