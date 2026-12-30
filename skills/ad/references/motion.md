# Motion graphics

For scenes that are text, shapes, prices, charts or logos rather than filmed footage. They cost no Flow credits and render on this computer. They need Node.js 22.19 or newer and access to npm; `ad.py doctor` says whether that works.

| | HyperFrames (default) | Remotion |
|---|---|---|
| You write | one HTML page | React |
| License | free, Apache 2.0 | free for individuals and companies of up to 3 employees; larger companies must buy a license |
| Use it when | always, unless there is a reason not to | the user asks for it or already has Remotion scenes |

Tell the user about the Remotion license before the first Remotion scene.

## Steps

1. `ad.py motion <ad-name> 03 --new` copies a working GSAP scene to `motion/03/`, sized and timed from `plan.json`. Add `--engine remotion` for Remotion.
2. Edit `motion/03/index.html` (HyperFrames) or `motion/03/src/index.jsx` (Remotion): the words, colours, fonts and movement. The starting look is a placeholder: use the brand's own colours and font so that no two ads look the same. Put images and logos in that folder.
3. `ad.py motion <ad-name> 03` renders `clips/03.mp4`, which the editor uses like any other clip. Run it again after each change.

Set `"caption": ""` for a scene whose own graphics already show the words.

## Graphics over footage

To animate a price or logo on top of a filmed clip, make the background transparent (the template says where) and render with `--overlay`. The result is `overlays/03.mov`; the editor lays it over `clips/03.mp4`.

## Rules for GSAP here

- The renderer owns the clock. Create the timeline with `paused: true`; never call `play()`, and never use timers, `requestAnimationFrame` or `Math.random()`.
- Give every tween an explicit start time, and prefer `fromTo()`: frames are rendered out of order.
- Animate `x`, `y`, `scale`, `rotation` and `opacity`, not `top`, `left`, `width` or `height`.
- HyperFrames only: register the timeline as `window.__timelines.<id>`, with the same id as `data-composition-id`. Every timed element needs `class="clip"`, `data-start`, `data-duration` and `data-track-index`.
- If the scene's `seconds` changes in `plan.json`, change the duration in the scene too.
- Keep text away from the top 10% and the bottom 20%, where social apps draw their own buttons.

## Checks and extras

Run these inside `motion/03/` (HyperFrames only):

```bash
npx hyperframes check       # errors, overflowing text, poor contrast
npx hyperframes preview     # live preview in the browser
```

HyperFrames also speaks text on this computer, free, for narration files: `npx hyperframes tts "Bonjour" --voice <id> --output ../../voice/01.wav`. `--list` shows the voices; French ones start with `f`.
