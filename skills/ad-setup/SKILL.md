---
name: ad-setup
description: Check what the ad maker can use on this computer (ffmpeg, ChatGPT plan, Gemini, free AI services, motion graphics) and help the user connect what is missing.
---

# Set up the ad maker

Run `python <skill>/../ad/scripts/ad.py doctor`, where `<skill>` is this file's folder. If `python` is not found, use `python3`.

Tell the user in plain words what works and what each missing part would add. Then fix one thing at a time, most useful first, and only what they want:

1. **ffmpeg:** required. Give the install command for their system.
2. **ChatGPT plan** (makes the pictures): install the Codex CLI. The user runs `codex login` and signs in themselves.
3. **Free AI services** (extra ideas): work without a key. For better models, the user gets a free key, starting with Google Gemini at aistudio.google.com/apikey, and saves it themselves as the `GEMINI_API_KEY` environment variable. Never ask them to paste a key into the chat.
4. **Motion graphics:** need Node.js 22.19 or newer and npm. If a company firewall refuses npm, say so and suggest asking IT. Do not look for a way around it.
5. **Gemini plan** (makes the clips): nothing to install; it works in the browser at flow.google.com.

End with what they can do now, usually: type `/ad` and describe the product (`$ad` in Codex).
