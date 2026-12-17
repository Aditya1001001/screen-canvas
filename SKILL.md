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

Copy `assets/canvas.html` into the round folder and **edit only the `CANVAS` config block**:

```js
const CANVAS={
  title:'Project · Round 5',
  note:'What this round explores, in one line',
  frame:{w:1320,h:900},            // use {w:390,h:844} for phone screens
  groups:[
    {title:'Brief',sub:'What varies across this row',frames:[
      {name:'1 · Sparsest',src:'app.html?frame=1&v=1#brief',note:'Flat buttons'},
      // one entry per iteration
    ]},
  ],
};
```

The template keeps row headings, frame labels and frames from overlapping. Keep `sub` to one line; anything longer is cut off with an ellipsis. Press F to fit the view.

## 6. Check before showing

Run `scripts/shoot.sh <round-dir> <out-dir> <screens> <iterations>`. It screenshots every frame in headless Chrome and writes one contact sheet per screen. Look at every sheet and fix:

- broken layouts
- overlapping text
- empty charts
- console errors

Also screenshot `canvas.html` itself. Run `node --check` on the extracted script after large edits.

## 7. Present the round

- Link `canvas.html` by absolute path.
- Give a table of what each iteration tries.
- List anything marked sample or illustrative.
- Ask which iterations, or which parts of them, carry forward.

Don't commit mockups unless the user asks. Start each new round in a new folder, so earlier rounds stay comparable.
