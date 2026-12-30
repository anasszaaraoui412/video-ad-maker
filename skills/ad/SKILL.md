---
name: ad
description: Make a short video ad from a one-line description, or continue the one in progress. Handles the script, pictures, Google Flow clips, GSAP motion graphics and the final edit on the user's own ChatGPT and Gemini plans. Use for video ads, UGC ads, product videos and promo reels.
---

# Video ad maker

Four steps: **1 Script, 2 Pictures, 3 Clips, 4 Video.** You do all the work except the filmed clips, which the user makes in Google Flow because no agent can do that for them.

## Keep it simple for the user

- **With a description** (`/ad 15 seconds, French, green steel bottle, 19 €, for students`): start a new ad. Choose sensible defaults for what is missing (9:16, 15 seconds, the user's language) and say what you chose. Ask one short question only when you don't know what the product is or does.
- **With nothing** (`/ad`): find the folder here that contains a `plan.json` and carry on, without asking, at the first step that isn't finished:
  - a filmed scene has no picture in `frames/`: step 2
  - a scene has no video in `clips/`: step 3
  - every scene has its clip: step 4, run `ad.py edit` now

  With several ads, ask which. With none, ask what they want to advertise.
- Start every reply with where the ad stands, such as `Step 2 of 4: Pictures`, and end it with the one thing the user should do now, such as "Reply **ok**, or tell me what to change."
- Plain words, no file formats, commands or jargon unless they ask.

## Tools

All commands are `python <skill>/scripts/ad.py COMMAND`, where `<skill>` is this file's folder. If `python` is not found, use `python3`. Before the first ad, run `ad.py doctor` yourself: it lists what works on this computer. Only mention what this ad needs. Only ffmpeg is required.

Never drive Gemini, Flow or Antigravity for the user through a browser, script or saved login. Antigravity's terms forbid using its login elsewhere, and a flagged Google account would cost the user far more than the time saved.

## Project folder

Create one folder per ad in the current workspace. Keep temporary files in it too: agents need extra permission for other places.

```text
<ad-name>/
  plan.json          the scenes (format below)
  flow.md            what the user does in Flow and Gemini
  assets/            the user's product photos and logo
  frames/01.png      first image of each filmed scene
  clips/01.mp4       made by the user in Flow, or rendered from motion/01/
  motion/02/         source of a motion graphics scene
  overlays/01.mov    optional transparent graphics over a clip
  voice/01.wav       optional narration per scene
  music.mp3          optional
  out/               final-v1.mp4, final-v2.mp4 ...
```

```json
{
  "aspect": "9:16",
  "captions": true,
  "music": "music.mp3",
  "scenes": [
    {"id": "01", "seconds": 4, "line": "Spoken words.", "image_prompt": "...", "references": ["assets/product.png"], "video_prompt": "..."},
    {"id": "02", "seconds": 3, "line": "Order yours.", "caption": ""}
  ]
}
```

- `aspect` is `9:16` or `16:9`. Leave out `music` when there is none.
- `line` is spoken and also becomes the caption. Add `caption` to show different words, or `"caption": ""` for none.
- `title` is larger text at the top for the whole scene, such as the product name and price. At most two lines of about 15 characters; `\n` starts the second. Anything more than captions and titles is a motion graphics scene or overlay.
- `start` (seconds) skips the beginning of a clip.
- Keep each filmed scene between 3 and 10 seconds: Flow makes clips of that length, and longer ones cost more.

## Step 1: Script, then stop

The ad needs a product, an audience, a call to action and a language. If the product appears on screen and there are no photos of it here, say once that the generated product will not match the real one, and that they can add photos.

With a reference video, run `ad.py study REFERENCE.mp4 <ad-name>/reference`, then look at the keyframes and at enough frames to understand the action. Copy its structure, pacing and type of hook. Do not copy its brand, its people or its exact words. You cannot hear it, so ask the user what is said and what the sound is like if that matters.

Write the ad in the brief's language:

- The first 2 seconds show and say the hook. One idea for the whole ad. The last scene has the call to action.
- At most 2.5 spoken words per second of scene. Count them.
- Claims come only from the brief or the user's material. Never invent results, prices, reviews or testimonials, and never present a generated person as a real customer.
- Choose for each scene: filmed (people, products, places) or motion graphics (words, prices, charts, logos). Use motion graphics only if `doctor` says they work.
- Say for each scene who speaks: a person on camera, a narrator, or nobody. Decide the sound too: speech, the clip's own sound or music. No scene is silent unless the user wants it.

For extra hook ideas or a second opinion without using up the user's plan, `ad.py ask "..."` asks a free AI service. Those services may store what they receive, so never send them personal data or unreleased product details. `ad.py ask --codex "..."` uses the ChatGPT plan instead.

Show a short table (scene, seconds, what we see, what we hear), the total length and the Flow credits it will take. **Stop and wait for the user's approval.** Then write `plan.json`.

## Step 2: Pictures, then stop

Make one image per filmed scene, and redo only what is wrong. Each uses 3 to 5 times as much of the user's Codex allowance as a normal turn.

- **If you have your own image tool** (Codex, Antigravity), use it. Load the product photo and the first approved image of a recurring person as references. Crop the result to the exact shape (1920:1080 for 16:9):
  `ffmpeg -y -i GENERATED.png -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" <ad-name>/frames/01.png`
- **Otherwise** run `ad.py image <ad-name> 01`. It uses the user's signed-in Codex CLI, reads `image_prompt` and `references` from `plan.json`, and takes a few minutes. Never run it from inside Codex.

Ask for a vertical 9:16 composition with the subject centred, the lower third free for captions, and the top quarter free too when the scene has a title. No text in the image.

Look at every image: product shape and label, hands, faces, stray text. Show them all. **Stop and wait for the user's approval.** The user may replace any `frames/NN.png` with one made with Nano Banana in Gemini; give them the `image_prompt` if they want to.

## Step 3: Clips

**Motion graphics scenes:** read [references/motion.md](references/motion.md), then make and render them yourself.

**Filmed scenes:** write `flow.md` in the language the user writes to you, short, so it can be followed without this conversation: only what the user has to do. Start with the setup, once:

1. Open Google Flow on the web (flow.google.com) and create a project.
2. Choose Frames to Video, the ad's aspect ratio, and Omni Flash at 360p for a first try.
3. For each scene: upload the image as the first frame, paste the prompt, generate, pick the best try.
4. Upscale the chosen clip to 1080p, download it and save it under the exact name given.

Then for each scene: the image to upload, the length, the prompt in a code block, and the file name (`clips/01.mp4`).

A video prompt describes one continuous shot: what moves, the camera, the light, the sound. For a person speaking on camera, put the line in quotes and name the language. End every prompt with: `No music, no captions, no on-screen text.`

Then, only when the ad needs them:

- **Narration:** one file per scene from Google AI Studio's text-to-speech, the same voice for all, saved as `voice/01.wav`. Give each line and the delivery. It replaces that clip's own sound. If motion graphics work here, you can make it yourself instead (end of `references/motion.md`).
- **Music:** a prompt for the Gemini app, instrumental, saved as `music.mp3`.

Credits, checked in December 2026 (Flow shows the current cost before generating): Omni Flash costs 1 credit per second at 360p and 3 at 720p. Upscaling to 1080p is free for clips up to 10 seconds on paid Google AI plans. Everyone gets 50 credits a day, and Google AI Pro adds 1,000 a month. Estimate three tries per filmed scene.

On a first ad, tell the user to make scene 01 only, to confirm Flow works on their account before spending more. Then wait for the clips.

## Step 4: Video

Run `ad.py edit <ad-name>`. `NOT READY` lists the missing or too-short files; pass it on in plain words. Otherwise it writes the next `out/final-vN.mp4` with a contact sheet.

Open the contact sheet and compare each scene with its approved image: product, hands, faces, wrong or stray text, a title or caption covering the product or a face (shorten or drop it). Look into every `CHECK` line. Fix what you can in `plan.json` (`seconds`, `start`, `caption`) and run it again. When a clip itself is wrong, give the user a corrected prompt for that scene only.

Then give the user the video and say plainly that you saw frames but could not hear it. Ask them to watch it once with sound, checking that captions match the speech: captions are timed from the script, not from the audio.
