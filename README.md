# screen-canvas

**A free, local, Figma-style canvas for reviewing UI designs your coding agent makes.**

Your agent designs app screens as HTML. Every iteration of every screen sits side by side on one canvas you can pan and zoom: rows are screens, columns are iterations. You comment right on the designs, mark what to keep, and send it all back to your agent in one click.

It's an [Agent Skill](https://agentskills.io), so it works with any coding agent that supports skills: Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode and others. No account, no subscription, nothing leaves your machine.



https://github.com/user-attachments/assets/d0e25733-696f-45fd-bfa8-62f91441b4fb



▶ **[Watch the launch video](https://github.com/Aditya1001001/screen-canvas/blob/media/launch.mp4)** (60 seconds) · or the [plain walkthrough](https://github.com/Aditya1001001/screen-canvas/blob/media/demo.mp4) (72 seconds)

## Why

Design tools charge per seat and per file. If all you do is look at what your agent made, compare versions and say what to change, you don't need one. You need a big canvas, a way to leave notes, and a way to get those notes to the agent. That's this.

## What it does

### See every iteration at once

Each row is a screen and each column is an iteration, so you compare versions side by side instead of flipping between tabs. Scroll to pan, ⌘/Ctrl + scroll to zoom. It stays smooth with dozens of screens: ones far off screen are unloaded until you come back to them.

![Every screen and every iteration on one canvas](https://raw.githubusercontent.com/Aditya1001001/screen-canvas/media/overview.gif)

### Screens stay still until you double-click

Scrolling and dragging over a screen moves the canvas, not the screen, so you never get stuck inside one. Click to select a screen. Double-click to use it like the real thing. Esc takes you back.

![Double-click a screen to use it](https://raw.githubusercontent.com/Aditya1001001/screen-canvas/media/use-a-screen.gif)

### Try any size

Select a screen to see it at phone, tablet or desktop size, or any custom size. Or duplicate it at another size to compare both.

![Phone, tablet and desktop sizes](https://raw.githubusercontent.com/Aditya1001001/screen-canvas/media/sizes.gif)

### Pick a canvas colour

Light designs stand out on a dark canvas, and dark designs on a light one. Switch between Dark, Light (Figma's default), Black and Paper, or pick any colour. Your choice is remembered for each canvas, and an agent can set one for a round.

![Canvas colour presets](https://raw.githubusercontent.com/Aditya1001001/screen-canvas/media/themes.gif)

### Feedback goes straight to your agent

Press C and click anywhere on a screen to leave a comment. Mark screens keep, maybe or drop. Then press **Send to agent**:

- Your agent gets every open comment, with the screen, the spot, and the element you pointed at (like `button "Export CSV"`), plus your verdicts.
- It makes the changes, and the screens on the canvas reload by themselves.
- It replies right on the comments it dealt with, and marks them resolved.

If your agent isn't listening at that moment, the feedback waits for it. Or press **Copy as prompt** and paste it into any chat.

![Comment, send, and watch the agent make the change](https://raw.githubusercontent.com/Aditya1001001/screen-canvas/media/feedback.gif)

Everything is also saved to `feedback.json` in the round's folder, so the next round can start from it.

## Install

**Any agent.** One command with the [skills CLI](https://github.com/vercel-labs/skills). It asks which of your agents to install it for:

```sh
npx skills add Aditya1001001/screen-canvas -g
```

**Claude Code.** Install it as a plugin, from inside Claude Code:

```
/plugin install screen-canvas --marketplace Aditya1001001/screen-canvas
```

On older versions, run `/plugin marketplace add Aditya1001001/screen-canvas` and then `/plugin install screen-canvas@screen-canvas`.

**Gemini CLI.**

```sh
gemini skills install https://github.com/Aditya1001001/screen-canvas.git
```

**GitHub Copilot**, with GitHub CLI 2.90 or later:

```sh
gh skill install Aditya1001001/screen-canvas
```

**Or by hand.** Clone it into your agent's skills folder:

```sh
# Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode and others that read ~/.agents/skills
git clone --depth 1 https://github.com/Aditya1001001/screen-canvas ~/.agents/skills/screen-canvas

# Claude Code
git clone --depth 1 https://github.com/Aditya1001001/screen-canvas ~/.claude/skills/screen-canvas
```

If your agent reads skills from somewhere else, put the folder there. All it needs is `SKILL.md` and the files next to it.

**Needs:** Python 3.8 or later (standard library only) and a modern browser. Nothing else to install.

## Use it

Ask your agent for design work, for example:

> Design three versions of our settings page, from sparse to dense, and put them on a screen canvas.

The skill takes it from there. It maps the screens, builds the iterations as HTML, lays them out on a canvas, starts a small local server, and waits for your feedback.

### Try the demo without an agent

```sh
python3 scripts/serve.py examples/demo --open
```

This opens the made-up "Orbitly" round from the video. Leave a few comments and press **Send to agent**. Then play the agent in another terminal:

```sh
python3 scripts/serve.py wait examples/demo
```

## Shortcuts

| Key | Does |
|---|---|
| Scroll · drag | Pan, even over a screen |
| ⌘/Ctrl + scroll · pinch | Zoom |
| Click | Select a screen: size, duplicate, keep / maybe / drop |
| Double-click · ↵ | Use the screen. Esc to stop |
| C | Comment mode |
| Shift + C | All comments and verdicts |
| K · M · D | Keep, maybe, drop |
| ← → ↑ ↓ | Move between screens |
| 1–9 | Fit a row |
| F · Shift + 1 | Fit everything |
| Shift + 2 | Zoom to the selected screen |
| ? | All shortcuts |

## Privacy

Everything runs on your machine. The server only listens on `127.0.0.1` and refuses writes from other websites. Comments and verdicts are saved in a file next to your designs. Nothing is uploaded anywhere.

## Status and roadmap

This is early. The canvas and the feedback loop work. Next up:

- A cross-platform screenshot script for the agent's self-check (today's `shoot.sh` is macOS-first)
- A starter template for new rounds

Feedback and ideas are welcome: [open an issue](https://github.com/Aditya1001001/screen-canvas/issues).

## License

[MIT](LICENSE)

Music in the launch video: "Inspired" by Kevin MacLeod ([incompetech.com](https://incompetech.com)), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
