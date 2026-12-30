"""Join a project's clips into the final ad: overlays, sound, music, captions, then checks.

Run it with: ad.py edit PROJECT. Reads PROJECT/plan.json (format in SKILL.md) and writes out/final-vN.mp4 plus a
contact sheet. Earlier versions are never overwritten. Needs only ffmpeg and ffprobe.
"""
import json
import math
from pathlib import Path
import re
import subprocess

SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080)}
CLIP_TYPES = (".mp4", ".mov", ".webm")
SOUND_TYPES = (".wav", ".mp3", ".m4a")
FPS = 30
CAPTION_WORDS = 4


def probe(path):
    """(seconds, has_audio) of a media file."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                          "-of", "json", str(path)], check=True, capture_output=True, text=True, encoding="utf-8").stdout
    data = json.loads(out)
    return float(data["format"]["duration"]), any(s["codec_type"] == "audio" for s in data["streams"])


def find(folder, name, types):
    return next((folder / (name + t) for t in types if (folder / (name + t)).is_file()), None)


def load(project):
    """The plan with every scene's files resolved, or ValueError listing everything to fix."""
    plan = json.loads((project / "plan.json").read_text(encoding="utf-8-sig"))
    problems = []
    if plan.get("aspect", "9:16") not in SIZES:
        problems.append(f"aspect must be one of {', '.join(SIZES)}")
    if not plan.get("scenes"):
        problems.append("plan.json has no scenes")
    for scene in plan.get("scenes", []):
        name, seconds, start = str(scene.get("id", "")), scene.get("seconds"), scene.get("start", 0)
        if not re.fullmatch(r"[\w-]+", name):
            problems.append(f"scene id {name!r}: use letters, digits, - or _")
            continue
        if not isinstance(seconds, (int, float)) or seconds <= 0 or not isinstance(start, (int, float)) or start < 0:
            problems.append(f"scene {name}: seconds must be above 0 and start 0 or more")
            continue
        scene["clip"] = find(project / "clips", name, CLIP_TYPES)
        scene["voice"] = find(project / "voice", name, SOUND_TYPES)
        scene["overlay"] = find(project / "overlays", name, (".mov",))
        if scene["clip"] is None:
            problems.append(f"clips/{name}.mp4 is missing")
        else:
            length, scene["has_audio"] = probe(scene["clip"])
            if length + 0.1 < start + seconds:
                problems.append(f"clips/{name} lasts {length:.1f}s but the plan needs {start + seconds:.1f}s")
        if scene["voice"]:
            scene["voice_seconds"] = probe(scene["voice"])[0]
            if scene["voice_seconds"] > seconds + 0.1:
                problems.append(f"voice/{name} lasts {scene['voice_seconds']:.1f}s, longer than its {seconds}s scene")
    if plan.get("music") and not (project / plan["music"]).is_file():
        problems.append(f"music file {plan['music']} is missing")
    if problems:
        raise ValueError("\n".join(problems))
    return plan


def stamp(seconds):
    cs = round(seconds * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def on_screen_text(scenes, width, height, captioned):
    """ASS subtitles: each scene's title at the top, its caption a few words at a time below."""
    size = round(min(width, height) * 0.075)
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {width}", f"PlayResY: {height}", "WrapStyle: 0", "",
             "[V4+ Styles]",
             "Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,"
             "Alignment,MarginL,MarginR,MarginV",
             f"Style: Ad,Arial,{size},&H00FFFFFF,&H00000000,&H80000000,-1,1,{size // 14},{size // 28},2,"
             f"{width // 10},{width // 10},{round(height * 0.24)}",
             f"Style: Title,Arial,{round(size * 1.35)},&H00FFFFFF,&H00000000,&H80000000,-1,1,{size // 10},{size // 20},8,"
             f"{width // 12},{width // 12},{round(height * 0.12)}", "",
             "[Events]", "Format: Layer,Start,End,Style,Text"]
    offset = 0.0
    for scene in scenes:
        title = r"\N".join(re.sub(r"[{}\\]", "", str(scene.get("title", ""))).splitlines())
        if title:
            lines.append(f"Dialogue: 0,{stamp(offset)},{stamp(offset + scene['seconds'])},Title,{title}")
        words = re.sub(r"[{}\\]", "", str(scene.get("caption", scene.get("line", ""))) if captioned else "").split()
        chunks = [" ".join(words[i:i + CAPTION_WORDS]) for i in range(0, len(words), CAPTION_WORDS)]
        # shortcut: timing follows text length, not the audio; use ffmpeg's whisper filter if captions drift.
        span, total, at = min(scene.get("voice_seconds", math.inf), scene["seconds"]), sum(map(len, chunks)), offset
        for chunk in chunks:
            end = at + span * len(chunk) / total
            lines.append(f"Dialogue: 0,{stamp(at)},{stamp(end)},Ad,{chunk}")
            at = end
        offset += scene["seconds"]
    return "\n".join(lines) + "\n"


def render(project, plan, output):
    """One ffmpeg pass, run from the project folder so filter paths need no Windows escaping."""
    scenes, (width, height) = plan["scenes"], SIZES[plan.get("aspect", "9:16")]
    total = sum(s["seconds"] for s in scenes)
    inputs, graph, joined = [], [], ""

    def add(path, *options):
        inputs.append([*options, "-i", str(path.resolve())])
        return len(inputs) - 1

    for n, scene in enumerate(scenes):
        clip, length, start = add(scene["clip"]), scene["seconds"], scene.get("start", 0)
        graph.append(f"[{clip}:v]trim=start={start},setpts=PTS-STARTPTS,"
                     f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height},"
                     f"setsar=1,fps={FPS},tpad=stop=6:stop_mode=clone,trim=duration={length},format=yuv420p[{'under' if scene['overlay'] else 'v'}{n}]")
        if scene["overlay"]:  # transparent motion graphics; the clip shows again when they end
            graph += [f"[{add(scene['overlay'])}:v]setpts=PTS-STARTPTS,scale={width}:{height},fps={FPS}[over{n}]",
                      f"[under{n}][over{n}]overlay=eof_action=pass,trim=duration={length},format=yuv420p[v{n}]"]
        tail = (f"aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=duration={length},"
                f"afade=t=in:d=0.02,afade=t=out:st={max(0, length - 0.02)}:d=0.02[a{n}]")
        if scene["voice"]:  # a recorded voice replaces the clip's own sound
            graph.append(f"[{add(scene['voice'])}:a]asetpts=PTS-STARTPTS,{tail}")
        elif scene["has_audio"]:
            graph.append(f"[{clip}:a]atrim=start={start},asetpts=PTS-STARTPTS,{tail}")
        else:
            graph.append(f"anullsrc=r=48000:cl=stereo,{tail}")
        joined += f"[v{n}][a{n}]"
    graph.append(f"{joined}concat=n={len(scenes)}:v=1:a=1[picture][sound]")

    sound = "[sound]"
    (project / "out" / "text.ass").write_text(on_screen_text(scenes, width, height, plan.get("captions", True)), encoding="utf-8")
    graph.append("[picture]ass=out/text.ass[titled]")
    if plan.get("music"):
        music = add(project / plan["music"], "-stream_loop", "-1")
        graph += ["[sound]asplit[main][key]",
                  f"[{music}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=duration={total},volume=0.4,"
                  f"afade=t=in:d=0.3,afade=t=out:st={max(0, total - 1.5)}:d=1.5[bed]",
                  "[bed][key]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[ducked]",
                  "[main][ducked]amix=inputs=2:duration=first:normalize=0[mixed]"]
        sound = "[mixed]"
    graph.append(f"{sound}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[final]")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", *[a for group in inputs for a in group],
                    "-filter_complex", ";".join(graph), "-map", "[titled]", "-map", "[final]", "-t", str(total),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(output.resolve())], check=True, cwd=project)
    return total


def review(video, sheet, seconds):
    """Write a one-frame-per-second contact sheet and list black, frozen and silent stretches."""
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"fps=1,scale=270:-2,tile=6x{math.ceil(seconds / 6)}", "-frames:v", "1", "-q:v", "3", str(sheet)], check=True)
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(video),
                          "-vf", "scale=270:-2,blackdetect=d=0.3,freezedetect=n=0.003:d=1.5", "-af", "silencedetect=noise=-45dB:d=1",
                          "-f", "null", "-"], check=True, capture_output=True, text=True, encoding="utf-8").stderr
    return [f"{label} from {float(at):.1f}s" for label, key in
            (("black picture", "black_start"), ("frozen picture", "freeze_start"), ("silence", "silence_start"))
            for at in re.findall(rf"{key}:\s*(-?[\d.]+)", log)]


def main(project):
    try:
        plan = load(project)
    except (OSError, ValueError) as error:
        raise SystemExit(f"NOT READY\n{error}") from error
    out = project / "out"
    out.mkdir(exist_ok=True)
    version = next(n for n in range(1, 10000) if not (out / f"final-v{n}.mp4").exists())
    video, sheet = out / f"final-v{version}.mp4", out / f"final-v{version}.jpg"
    render(project, plan, video)
    seconds = probe(video)[0]
    print(f"VIDEO {video}\nCONTACT SHEET {sheet}\nLENGTH {seconds:.1f}s")
    for finding in review(video, sheet, seconds):
        print(f"CHECK {finding}")
