---
name: screen-canvas
description: Design app screens as HTML mockups and lay every iteration side by side on a pannable, Figma-like canvas (rows are screens, columns are iterations), where the user comments and sends feedback back to you. Use when the user wants to explore or redesign UI screens, see several variants of a screen at once, run design rounds, or compare layouts before building. Covers mapping the user journey, setting an information budget per screen, building the variants, checking them with screenshots, and presenting a round for feedback. Not for changing one component, writing production UI code, or editing files in Figma.
---

# Screen canvas

This skill runs design rounds. A round is a folder with two files:

- `app.html` renders any screen in any iteration, addressed by URL: `app.html?v=2#settings`. Adding `frame=1` shows only the product window.
- `canvas.html` shows every screen and iteration at once. Rows are screens, columns are iterations. The user pans, zooms, comments, marks keep / maybe / drop, and sends it all back to you.

Nothing toggles inside a screen. If two things should be compared, each gets its own frame.

The scripts below live in this skill's folder (`<skill-dir>`). They need Python 3.8 or later and nothing else; on Windows use `python` or `py` instead of `python3`.

## 0. Start from the last round

If there was an earlier round, read its `feedback.json` first. Tell the user, in a few lines, what they kept, what they dropped and which comments are still open, and propose what carries forward. Start each round in a new folder, so earlier rounds stay comparable.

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

## 3. Decide what varies

- **One main variable per row.** Iterations of a screen should differ along one axis, usually density: iteration 1 is the sparsest version that still meets the intent, and each next one adds one thing, so the user can point to where it starts to feel like too much.
- **A second variable gets its own row.** If you also want to compare, say, button styles or navigation, make a row for it instead of mixing it into the density columns. Mixed changes make feedback impossible to read.
- Three iterations per screen is a good default; more than five is hard to compare.

## 4. Gather references (optional)

If you have a source of real app screens (for example a Mobbin MCP server, or screenshots the user shares), find 2–4 shipped references per screen. Say what to borrow from each, and let the user pick before building. Save their picks wherever the project keeps notes for agents, so later rounds can reuse them.

## 5. Start the round

```sh
python3 <skill-dir>/scripts/new_round.py <round-dir> --screens inbox,settings --iterations 3 --title "Project · Round 2"
```

Put rounds wherever the project keeps design work, for example `docs/design/round2`. This writes:

- `app.html` from the starter, with a stub and an information-budget comment for each screen, and a CSS class prefix for this round (`r2-`), so styles copied from an earlier round can't collide.
- `canvas.html` with one row per screen and one frame per iteration, already wired to `app.html`.

Options: `--frame phone|tablet|desktop|WxH` (default desktop), `--theme`, `--note`, `--prefix`. It won't overwrite an existing round.

Until a screen is built, its frames show a loud MISSING card, so a gap can't pass for a finished screen.

## 6. Build the screens in `app.html`

- **Design tokens:** replace the tokens block at the top with the project's own: its CSS variables, Tailwind config, or Figma variables if you can read them. If there are none, ask the user. Write down where they came from in the comment above the block, and use tokens rather than raw values.
- **One function per screen and iteration:** `V.settings2 = () => ({html, draw})`. `draw()` is optional and runs after the HTML is on the page, for charts or measurements. Keep shared data, helpers and components above the screens. Fill in each screen's budget comment before its functions.
- **Data:** use one shared sample fixture for every screen, so iterations differ in design, not in data. Tag every made-up value in the UI itself with the `SAMPLE` tag (`${SAMPLE}`). If you use the project's real data instead, say so, and don't commit it unless the user asks.
- **Class names:** keep the round's prefix on every new class. Generic names like `.row` and `.big` collide and silently break layouts.
- Follow the project's design rules (AGENTS.md, CLAUDE.md, GEMINI.md, `.cursor/rules`, or whatever the project uses, plus any saved notes) and the user's stated dislikes. Don't add toggles or mockup controls to the screens.

Open `app.html?v=1#<screen>` on its own to step through screens and iterations with the header at the top.

## 7. Name the frames in `canvas.html`

Edit only the JSON block with `id="canvas-config"` at the top of `canvas.html`. `new_round.py` filled in the structure; give each frame a short name and note that say what it tries, and each row a one-line `sub` saying what varies:

```json
{
  "title": "Project · Round 2",
  "note": "What this round explores, in one line",
  "frame": "desktop",
  "theme": "dark",
  "groups": [
    {
      "title": "Settings",
      "sub": "Sparse to dense",
      "frames": [
        { "name": "1 · Essentials only", "src": "app.html?frame=1&v=1#settings", "note": "Three toggles" }
      ]
    }
  ]
}
```

- `frame` (on the canvas, a row or a single frame) is `"phone"` (390×844), `"tablet"` (834×1194), `"desktop"` (1440×900) or `{"w": 1320, "h": 900}`.
- `theme` sets the canvas colour: `"dark"` (default), `"light"` (Figma's default light grey), `"black"`, `"paper"`, or any hex colour such as `"#2d4a6b"`. Pick one the designs stand out against: light UIs on dark or black, dark UIs on light or paper. The user can change it from the canvas, and their choice wins.
- Keep `sub` to one line; longer text is cut off. The canvas keeps names, labels and frames from overlapping, and the user can still resize or duplicate frames at other sizes while reviewing.

If you didn't use `new_round.py`, copy `assets/canvas.html` and `assets/app-starter.html` into the round folder and edit them the same way.

## 8. Check before showing

```sh
python3 <skill-dir>/scripts/shoot.py <round-dir>
```

It reads the rows, iterations and sizes from `canvas.html`, screenshots every frame at its own size in a headless Chrome-family browser (Chrome, Chromium, Edge or Brave), and prints:

- one contact sheet per screen
- a screenshot of `canvas.html` itself
- every JavaScript error, `console.error`, MISSING screen and file that failed to load, per frame. It exits with 1 if there were any.

Look at every sheet and fix:

- broken layouts
- overlapping text
- empty charts
- anything it reported

Then run it again. Use `--rows 2,3` to re-check only the rows you changed. If no browser is found, set `CHROME=/path/to/browser`.

The screenshots go to `<round-dir>/.shots/`, where the canvas also uses them as thumbnails for screens far from view.

## 9. Present the round and listen for feedback

Start the server for the round folder. Run it in the background, or in a separate terminal, so it keeps running:

```sh
python3 <skill-dir>/scripts/serve.py <round-dir> --open
```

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

- **If you can run a command in the background and get woken up when it finishes**, run `wait` that way, so you can keep talking to the user while you wait. If background commands have a time limit, add `--timeout <seconds>` under that limit and start `wait` again when it times out.
- **Otherwise** run `wait` in the foreground. Or skip it: the user can press **Copy as prompt** on the canvas and paste the feedback into the chat.

The feedback lists each open comment with its screen, its position in screen pixels, and the element it points at when known (for example `button "Export CSV"`). It also lists the verdicts and any sizes the user tried. Comments marked `(new)` arrived since the last send. Act on the feedback in `app.html` (or start the next round if the user asks), check again with `shoot.py --rows`, then close the loop:

```sh
python3 <skill-dir>/scripts/serve.py reply <round-dir> "What changed, in a sentence or two" --resolve 3 4
```

The message shows as a reply on each listed comment, and those comments are marked resolved. List the comments you dealt with, so the user sees your reply where they left the feedback. Changed screens reload on the canvas by themselves while the server runs. Then run `wait` again for the next batch.

## Don't commit

Mockups, `feedback.json`, `.shots/` and the `.screen-canvas/` folder (where the server and `wait` pass messages) stay out of version control unless the user asks.
