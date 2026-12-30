---
name: ad-motion
description: Add animated text, prices, logos or a call-to-action card to a video ad with GSAP, rendered by HyperFrames or Remotion.
---

# Motion graphics for an ad

First run `python <skill>/../ad/scripts/ad.py doctor`, where `<skill>` is this file's folder. If `python` is not found, use `python3`. If it says motion graphics don't work here, stop: say why in one sentence, don't look for a way around it, and offer the simple version the editor can do without them, a `title` on the scene. On a yes, add the `title` to `plan.json` and run `ad.py edit`.

The user says what should appear, such as "the price popping in at the end". Work in the ad folder here; if there is none, make one with a one-scene `plan.json` as the `ad` skill describes.

Read `<skill>/../ad/references/motion.md` and follow it. Keep temporary files in the ad folder. Decide yourself whether this is a full scene or graphics over a filmed clip, and use HyperFrames unless the user asks for Remotion.

Show the user a frame of the result, then ask: "Keep it, or what should I change?"
