# screen-canvas

A free, local stand-in for a Figma canvas, packaged as an [Agent Skill](https://agentskills.io) for coding agents.

Your agent designs app screens as HTML mockups. Every iteration of every screen sits side by side on one pannable, zoomable canvas: rows are screens, columns are iterations. You look at them all at once and leave feedback right on the frames.

It works with any agent that supports skills, such as Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and OpenCode. The canvas itself is a single HTML file that opens in any browser.

> **Status: early, work in progress.** The canvas works. The helper scripts, the starter template and the rewritten instructions are still being built.

## What the canvas does

- Pan with the scroll wheel or by dragging. Zoom with ⌘/Ctrl + scroll.
- Frames are locked until you double-click one, like in Figma, so you never click into a screen by accident.
- Select a frame to change its size (phone, tablet, desktop or custom) or duplicate it at another size.
- Mark frames keep, maybe or drop (K / M / D).
- Press C to pin comments on a frame. Shift+C opens the list of comments.
- Press ? for every shortcut.

## Install

With the [skills CLI](https://github.com/vercel-labs/skills), which asks which of your agents to install it for:

```sh
npx skills add Aditya1001001/screen-canvas -g
```

Or clone it into your agent's skills folder yourself:

```sh
# Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode and others that read ~/.agents/skills
git clone https://github.com/Aditya1001001/screen-canvas ~/.agents/skills/screen-canvas

# Claude Code
git clone https://github.com/Aditya1001001/screen-canvas ~/.claude/skills/screen-canvas
```

If your agent reads skills from somewhere else, put the folder there. All it needs is `SKILL.md` and the files next to it.

Then ask your agent to explore or redesign some screens. The skill picks it up from there.

## License

MIT
