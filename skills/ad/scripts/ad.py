#!/usr/bin/env python3
"""Video ad tools for any coding agent. Needs Python 3.10+ and ffmpeg; the rest is optional.

  ad.py doctor                          what works on this computer, and how to fix the rest
  ad.py ask "PROMPT"                    ask a free AI service (add --codex to use the ChatGPT plan)
  ad.py update                          refresh the list of free AI models
  ad.py image PROJECT SCENE             make frames/SCENE.png through the Codex CLI
  ad.py motion PROJECT SCENE --new      start a motion graphics scene (--engine remotion for Remotion)
  ad.py motion PROJECT SCENE            render it to clips/SCENE.mp4, or overlays/SCENE.mov with --overlay
  ad.py study VIDEO OUT_DIR             list the cuts and shots of a reference video
  ad.py edit PROJECT                    join everything into out/final-vN.mp4
  ad.py install                         add the /ad commands to Claude Code, Antigravity, OpenCode and Codex
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

import edit

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
MODELS = HERE / "free-llm-apis.json"
MODELS_URL = "https://raw.githubusercontent.com/mnfst/awesome-free-llm-apis/main/data.json"
ENGINES = {"hyperframes": "index.html", "remotion": "package.json"}

# Free AI services in the order they are tried: name in the list -> (key variable, address).
# Addresses stay in the code: the downloaded list only supplies model names, so it can never redirect a key.
# Left out: Cohere (free tier bans commercial use), Aion Labs (role play), SiliconFlow (translation only).
SERVICES = {
    "Google Gemini": ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai"),
    "Groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1"),
    "OpenRouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1"),
    "NVIDIA NIM": ("NVIDIA_API_KEY", "https://integrate.api.nvidia.com/v1"),
    "Cloudflare Workers AI": ("CF_API_TOKEN", "https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/v1"),
    "Z AI (Zhipu AI)": ("ZAI_API_KEY", "https://open.bigmodel.cn/api/paas/v4"),
    "Runcrate": ("RUNCRATE_API_KEY", "https://api.runcrate.ai/v1"),
    "Vaaya": ("VAAYA_API_KEY", "https://vaaya.ai/api/llm/v1"),
    "Gonka Broker": ("GONKA_API_KEY", "https://proxy.gonkabroker.com/v1"),
    "CLōD": ("CLOD_API_KEY", "https://api.clod.io/v1"),
    "AxForge": ("AXFORGE_API_KEY", "https://api.axforge.ai/v1"),
    "ModelScope": ("MODELSCOPE_API_KEY", "https://api-inference.modelscope.cn/v1"),
    "Inpherio": ("INPHERIO_API_KEY", "https://inpherio.co.uk/v1"),
    "OVHcloud AI Endpoints": ("OVH_API_KEY", "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1"),
    "Kilo Code": ("KILO_API_KEY", "https://api.kilo.ai/api/gateway"),
    "LLM7.io": ("LLM7_API_KEY", "https://api.llm7.io/v1"),
}
NO_KEY_NEEDED = {"OVHcloud AI Endpoints": None, "Kilo Code": "anonymous", "LLM7.io": None}


class Problem(Exception):
    """Something the user or agent can fix; shown without a traceback."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # a redirect would carry the key to another host
        return None


def run(program, *args, **options):
    """Run a command-line tool. Free text goes through stdin: Windows .cmd launchers mangle it in arguments."""
    path = shutil.which(program)
    if not path:
        raise Problem(f"{program} is not installed")
    return subprocess.run([path, *args], encoding="utf-8", errors="replace", **options)


def load_scene(project, scene_id):
    try:
        plan = json.loads((project / "plan.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise Problem(f"Can't read {project / 'plan.json'}: {error}") from error
    scene = next((s for s in plan.get("scenes", []) if str(s.get("id")) == scene_id), None)
    if scene is None or not re.fullmatch(r"[\w-]+", scene_id):
        raise Problem(f"plan.json has no scene {scene_id!r}")
    size = edit.SIZES.get(plan.get("aspect", "9:16"))
    if size is None:
        raise Problem(f"aspect must be one of {', '.join(edit.SIZES)}")
    return scene, size


# Text --------------------------------------------------------------------------------------------

def services(env):
    """Usable services as (name, address, key): those with a key first, then those that need none."""
    keyed, free = [], []
    for name, (variable, url) in SERVICES.items():
        key = env.get(variable)
        if "{CF_ACCOUNT_ID}" in url:
            url, key = url.format(CF_ACCOUNT_ID=env.get("CF_ACCOUNT_ID", "")), key if env.get("CF_ACCOUNT_ID") else None
        if key:
            keyed.append((name, url, key))
        elif name in NO_KEY_NEEDED:
            free.append((name, url, NO_KEY_NEEDED[name]))
    return keyed + free


def text_models(name):
    for provider in json.loads(MODELS.read_text(encoding="utf-8"))["providers"]:
        if provider["name"] == name:
            return [m["id"] for m in provider["models"] if m.get("id") and m["modality"].startswith("Text")][:3]
    return []


def ask(prompt, env=os.environ):
    """(answer, "service, model") from the first free service that answers."""
    tried, opener = [], urllib.request.build_opener(NoRedirect)
    for name, url, key in services(env):
        for model in text_models(name):
            headers = {"Content-Type": "application/json", "User-Agent": "video-ad-maker"}
            if key:
                headers["Authorization"] = f"Bearer {key}"
            body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode()
            try:
                with opener.open(urllib.request.Request(f"{url}/chat/completions", body, headers), timeout=60) as reply:
                    text = json.load(reply)["choices"][0]["message"]["content"] or ""
            except urllib.error.HTTPError as error:
                tried.append(f"{name}: {model}: HTTP {error.code}")
                if error.code in (401, 403, 429):  # bad key or used-up allowance: the next model won't help
                    break
                continue
            except (OSError, ValueError, LookupError, TypeError) as error:
                tried.append(f"{name}: {model}: {type(error).__name__}")
                continue
            text = re.sub(r"(?s)<think>.*?</think>", "", text).strip()
            if text:
                return text, f"{name}, {model}"
            tried.append(f"{name}: {model}: empty answer")
    raise Problem("No free AI service answered:\n  " + "\n  ".join(tried)
                  + "\nAdd a free key (see README) or use --codex for your ChatGPT plan.")


def codex(prompt, sandbox, cwd=None):
    """One Codex CLI turn on the user's own ChatGPT sign-in; returns its last message."""
    done = run("codex", "exec", "-s", sandbox, "--skip-git-repo-check", "-", input=prompt, cwd=cwd,
               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=900)
    if done.returncode:
        errors = [line for line in done.stderr.splitlines() if line.startswith("ERROR")]
        raise Problem("Codex stopped: " + (errors[-1] if errors else done.stderr.strip()[-800:] or "run codex login"))
    return done.stdout.strip()


def update():
    with urllib.request.urlopen(MODELS_URL, timeout=60) as reply:
        data = reply.read()
    known = {p["name"] for p in json.loads(data)["providers"]}
    if not known & set(SERVICES):
        raise Problem("The downloaded list has an unknown format; keeping the current one")
    MODELS.write_bytes(data)
    print(f"Updated {MODELS}")


# Pictures ----------------------------------------------------------------------------------------

def image(project, scene_id):
    scene, (width, height) = load_scene(project, scene_id)
    if not scene.get("image_prompt"):
        raise Problem(f"Scene {scene_id} has no image_prompt in plan.json")
    references = scene.get("references", [])
    for name in references:
        if not (project / name).resolve().is_relative_to(project) or not (project / name).is_file():
            raise Problem(f"Reference {name} is not a file in the project")
    frames = project / "frames"
    frames.mkdir(exist_ok=True)
    raw, final = frames / f"{scene_id}.raw.png", frames / f"{scene_id}.png"
    raw.unlink(missing_ok=True)
    look = f"First look at these reference images and keep their subjects identical: {', '.join(references)}.\n" if references else ""
    stopped = None
    try:
        codex(f"{look}Use your built-in image generation tool to make exactly ONE image, then copy it to "
              f"frames/{raw.name} in the current folder. Do not make a second image and do not change any other file.\n"
              f"Shape: {width}x{height}.\n\nImage:\n{scene['image_prompt']}", "workspace-write", project)
    except Problem as error:  # an image saved before the plan's limit was reached is still good
        stopped = error
    if not raw.is_file():
        raise stopped or Problem("Codex finished without saving an image")
    if final.exists():
        final.rename(frames / f"{scene_id}.old-{time.strftime('%Y%m%d-%H%M%S')}.png")
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw), "-vf",
        f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}", str(final), check=True)
    raw.unlink()
    print(f"IMAGE {final}")
    if stopped:
        print(f"NOTE {stopped}")


# Motion graphics ---------------------------------------------------------------------------------

def motion_new(project, scene_id, engine):
    scene, (width, height) = load_scene(project, scene_id)
    folder = project / "motion" / scene_id
    if folder.exists():
        raise Problem(f"{folder} already exists; edit it, then run this again without --new")
    shutil.copytree(SKILL / "templates" / engine, folder)
    source = folder / ("index.html" if engine == "hyperframes" else "src/index.jsx")
    text = source.read_text(encoding="utf-8")
    for name, value in (("WIDTH", width), ("HEIGHT", height), ("SECONDS", scene.get("seconds", 4))):
        text = text.replace(f"__{name}__", str(value))
    source.write_text(text, encoding="utf-8")
    print(f"CREATED {source}\nEdit it, then render it with: ad.py motion {project.name} {scene_id}")


def motion_render(project, scene_id, overlay):
    load_scene(project, scene_id)
    folder = project / "motion" / scene_id
    engine = next((e for e, marker in ENGINES.items() if (folder / marker).is_file()), None)
    if engine is None:
        raise Problem(f"Nothing to render in {folder}; start with --new")
    target = Path("overlays" if overlay else "clips", f"{scene_id}.{'mov' if overlay else 'mp4'}")
    (project / target.parent).mkdir(exist_ok=True)
    output = project / target
    if output.exists() and not (folder / ".rendered").exists():
        raise Problem(f"{output} was not made from motion/{scene_id}; move it away first")
    new = output.with_name(f"{scene_id}.new{output.suffix}")  # a failed render leaves the previous one alone
    new.unlink(missing_ok=True)
    relative = f"../../{target.parent}/{new.name}"  # relative, so no user path goes through a .cmd launcher
    if engine == "hyperframes":
        steps = [["npx", "--yes", "hyperframes", "render", "--output", relative, *(["--format", "mov"] if overlay else [])]]
    else:
        alpha = ["--codec=prores", "--prores-profile=4444", "--image-format=png", "--pixel-format=yuva444p10le"]
        steps = [] if (folder / "node_modules").is_dir() else [["npm", "install", "--no-fund", "--no-audit"]]
        steps.append(["npx", "remotion", "render", "src/index.jsx", "Ad", relative, *(alpha if overlay else [])])
    for step in steps:
        if run(*step, cwd=folder, env={**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1"}, stdin=subprocess.DEVNULL).returncode:
            raise Problem(f"{' '.join(step)} failed (run ad.py doctor to check npm)")
    if not new.is_file():
        raise Problem(f"{engine} finished without writing a video")
    new.replace(output)
    (folder / ".rendered").touch()
    print(f"RENDERED {output}")


# Setup -------------------------------------------------------------------------------------------

def installed_in(home):
    return {"Codex ($ad), Antigravity and OpenCode (/ad)": home / ".agents" / "skills", "Claude Code (/ad)": home / ".claude" / "skills"}


def install(home):
    commands = sorted(p.parent for p in SKILL.parent.glob("ad*/SKILL.md"))
    for agents, folder in installed_in(home).items():
        for source in commands:
            if (folder / source.name).resolve() != source:
                shutil.copytree(source, folder / source.name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        print(f"INSTALLED for {agents}")
    opencode = home / ".config" / "opencode" / "commands"  # OpenCode has no slash command for skills
    opencode.mkdir(parents=True, exist_ok=True)
    for source in commands:
        description = re.search(r"(?m)^description: (.*)$", (source / "SKILL.md").read_text(encoding="utf-8"))[1]
        (opencode / f"{source.name}.md").write_text(
            f"---\ndescription: {description}\n---\n\nLoad the `{source.name}` skill and follow it.\n\n$ARGUMENTS\n", encoding="utf-8")
    print(f"Commands: {', '.join('/' + c.name for c in commands)} (in Codex, type $ instead of /). Restart your agent to see them.")


def doctor():
    def line(ok, name, detail):
        print(f"{'OK     ' if ok else 'MISSING'} {name}: {detail}")

    def output(*command):
        try:
            done = run(*command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=40)
            return done.returncode == 0, done.stdout.strip()
        except (Problem, subprocess.TimeoutExpired) as error:
            return False, str(error)

    ready = all(map(shutil.which, ("ffmpeg", "ffprobe")))
    line(ready, "Video editing", "ffmpeg found" if ready else "install ffmpeg (Windows: winget install Gyan.FFmpeg)")
    ok, text = output("codex", "login", "status")
    line(ok, "ChatGPT plan through Codex", text.splitlines()[-1] if ok and text else "install the Codex CLI, then run: codex login")
    ok = shutil.which("agy") is not None
    line(ok, "Gemini plan through Antigravity", "found; use it as your agent" if ok else "optional; Google Flow works in the browser without it")
    names = [f"{name} ({'your key' if os.environ.get(SERVICES[name][0]) else 'no key needed'})" for name, _, _ in services(os.environ)]
    line(True, "Free AI services", ", ".join(names))
    ok, text = output("npm", "view", "hyperframes", "version")
    line(ok, "Motion graphics (HyperFrames, Remotion, GSAP)", f"npm works, HyperFrames {text}" if ok else
         "npm refused the download: a firewall or company policy blocks it, ask your IT team" if "403" in text or "E403" in text else
         "install Node.js 22.19 or newer and check that npm can download packages")
    for agents, folder in installed_in(Path.home()).items():
        ok = (folder / "ad" / "SKILL.md").is_file()
        line(ok, f"Commands in {agents}", "installed" if ok else "run: ad.py install")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name in ("doctor", "update", "install"):
        commands.add_parser(name)
    command = commands.add_parser("ask")
    command.add_argument("prompt", help="the question, or - to read it from standard input")
    command.add_argument("--codex", action="store_true", help="use the ChatGPT plan through the Codex CLI")
    command = commands.add_parser("study")
    command.add_argument("video")
    command.add_argument("out_dir")
    commands.add_parser("edit").add_argument("project", type=Path)
    for name in ("image", "motion"):
        command = commands.add_parser(name)
        command.add_argument("project", type=Path)
        command.add_argument("scene")
    command.add_argument("--new", action="store_true")
    command.add_argument("--engine", choices=ENGINES, default="hyperframes", help="with --new")
    command.add_argument("--overlay", action="store_true", help="keep transparency, to lay it over the scene's clip")
    args = parser.parse_args()
    if hasattr(args, "project"):
        args.project = args.project.resolve()
    try:
        if args.command == "ask":
            prompt = sys.stdin.buffer.read().decode("utf-8") if args.prompt == "-" else args.prompt
            if args.codex:
                print(codex(prompt, "read-only"))
            else:
                text, source = ask(prompt)
                print(text)
                print(f"[{source}]", file=sys.stderr)
        elif args.command == "image":
            image(args.project, args.scene)
        elif args.command == "motion":
            if args.new:
                motion_new(args.project, args.scene, args.engine)
            else:
                motion_render(args.project, args.scene, args.overlay)
        elif args.command == "study":
            sys.exit(subprocess.call([sys.executable, "-X", "utf8", str(HERE / "reference_shots.py"), "study", args.video, args.out_dir]))
        elif args.command == "edit":
            edit.main(args.project)
        elif args.command == "install":
            install(Path.home())
        else:
            {"doctor": doctor, "update": update}[args.command]()
    except (Problem, OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"ERROR {error}")


if __name__ == "__main__":
    main()
