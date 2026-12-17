# screen-canvas

A free, local stand-in for a Figma canvas, built as a Claude Code skill.

Claude designs app screens as HTML mockups. Every iteration of every screen sits side by side on one pannable, zoomable canvas: rows are screens, columns are iterations. You look at them all at once and leave feedback right on the frames.

> **Status: early, work in progress.** The canvas works. The helper scripts, the starter template and the rewritten instructions are still being built.

## What the canvas does

- Pan with the scroll wheel or by dragging. Zoom with ⌘/Ctrl + scroll.
- Frames are locked until you double-click one, like in Figma, so you never click into a screen by accident.
- Select a frame to change its size (phone, tablet, desktop or custom) or duplicate it at another size.
- Mark frames keep, maybe or drop (K / M / D).
- Press C to pin comments on a frame. Shift+C opens the list of comments.
- Press ? for every shortcut.

## Install

Clone this repo straight into your skills folder:

```sh
git clone https://github.com/Aditya1001001/screen-canvas ~/.claude/skills/screen-canvas
```

Then ask Claude Code to explore or redesign some screens. The skill picks it up from there.

## License

MIT
