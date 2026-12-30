# Video Ad Maker

Type `/ad` and describe your product. Your coding agent makes the video ad.

```text
/ad 15 seconds, French, green steel water bottle, 19 €, for students
```

It uses the ChatGPT and Gemini plans you already have, plus free AI services. No paid API keys.

Works in **Claude Code, Codex, OpenCode and Antigravity**.

## Commands

| Type this | To |
|---|---|
| `/ad` + a description | start a new ad |
| `/ad` | continue the ad in this folder |
| `/ad-ideas` + a product | get opening ideas from free AI services |
| `/ad-motion` + what you want | add animated text, prices or logos |
| `/ad-setup` | check your computer and connect your accounts |

In Codex, type `$` instead of `/`, for example `$ad`.

## How it works

| Step | What happens | What you do |
|---|---|---|
| 1. Script | The agent writes the scenes | Say ok, or what to change |
| 2. Pictures | It makes one picture per scene | Say ok, or what to change |
| 3. Clips | It writes the prompts in `flow.md` | Paste them into [Google Flow](https://flow.google.com) and save the clips in `clips/` |
| 4. Video | It adds captions, voice and music, and checks the result | Type `/ad`, then watch it once with sound |

You find the video in the ad's `out/` folder. Old versions are kept.

Tips: put your **product photos** in the folder first. To copy the style of an ad you like, add that video too and mention it.

## Install

**The easy way:** paste this into your agent.

```text
Install https://github.com/anasszaaraoui412/video-ad-maker for me: clone it, run "python skills/ad/scripts/ad.py install", then follow skills/ad-setup/SKILL.md.
```

**By hand:** you need [Python 3.10+](https://www.python.org/downloads/), [Git](https://git-scm.com/downloads) and ffmpeg (Windows: `winget install Gyan.FFmpeg`, Mac: `brew install ffmpeg`).

```bash
git clone https://github.com/anasszaaraoui412/video-ad-maker
cd video-ad-maker
python skills/ad/scripts/ad.py install
```

If your Mac or Linux computer doesn't know `python`, type `python3` instead.

Restart your agent and type `/ad-setup`. To update later, run `git pull` and the install command again.

## Connect your accounts

`/ad-setup` guides you through these. Only ffmpeg is required.

| Account | What it adds | How |
|---|---|---|
| ChatGPT (paid plan) | pictures | install the [Codex CLI](https://developers.openai.com/codex/cli), run `codex login` |
| Gemini | clips, music, voice | sign in at [flow.google.com](https://flow.google.com) and in the Gemini app |
| Free AI services | ideas | nothing to do; better with a [free Gemini key](https://aistudio.google.com/apikey) |
| Motion graphics | animated text and prices | install [Node.js 22.19+](https://nodejs.org) |

<details>
<summary>Use your own free AI keys</summary>

Save a key as an environment variable, then open a new terminal:

```powershell
setx GEMINI_API_KEY "your-key"
```

On Mac or Linux, add `export GEMINI_API_KEY="your-key"` to your shell profile.

`GROQ_API_KEY`, `OPENROUTER_API_KEY`, `NVIDIA_API_KEY` and [others](skills/ad/scripts/ad.py) work the same way. Your keys are tried first; when one runs out, the next service takes over. The services come from [awesome-free-llm-apis](https://github.com/mnfst/awesome-free-llm-apis), which links to every sign-up page. Cohere is left out because its free tier bans commercial use.

</details>

## Good to know

- **Clips are made by hand.** OpenAI no longer offers video generation, and this project never uses your Google login by itself, because that could get your account suspended.
- **Cost:** a 15-second ad takes about 45 Flow credits at 360p, with three tries per clip. Everyone gets 50 free credits a day. Each picture uses 3 to 5 times as much of your Codex allowance as a normal request.
- **Privacy:** free AI services may store what you send them. Don't send anything private.
- **Captions** follow the script, not the sound, so check them once.
- **Remotion** is optional and **free only for individuals and companies of up to 3 employees**. HyperFrames, the default, is free for everyone.

<details>
<summary>For developers</summary>

```text
skills/ad/            the main skill
  SKILL.md            what the agent follows
  scripts/ad.py       the command-line tool (python skills/ad/scripts/ad.py --help)
  scripts/edit.py     the video editor
  templates/          GSAP starters for HyperFrames and Remotion
skills/ad-*/          the smaller commands
tests/                run each file with python
```

GitHub runs every test on Windows and Linux after each push, renders both motion templates for real, and attaches the videos to the run.

An agent without skills or slash commands can use this too: tell it to read `skills/ad/SKILL.md`.

| Used here | License |
|---|---|
| `reference_shots.py`, from [goose-skills](https://github.com/gooseworks-ai/goose-skills) | MIT |
| `free-llm-apis.json`, from [awesome-free-llm-apis](https://github.com/mnfst/awesome-free-llm-apis) | CC0 |
| [HyperFrames](https://github.com/heygen-com/hyperframes), downloaded when used | Apache 2.0 |
| [GSAP](https://gsap.com/community/standard-license/), downloaded when used | free, also for commercial use, with some restrictions |
| [Remotion](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md), downloaded when used | see above |

</details>
