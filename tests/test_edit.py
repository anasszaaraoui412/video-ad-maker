#!/usr/bin/env python3
"""Self-test for the video editor on synthetic clips: python tests/test_edit.py [KEEP_DIR]"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

AD = Path(__file__).resolve().parents[1] / "skills" / "ad" / "scripts" / "ad.py"

sys.stdout.reconfigure(encoding="utf-8")  # Windows defaults to an encoding without most symbols


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)], check=True)


def edit(project):
    return subprocess.run([sys.executable, str(AD), "edit", str(project)], capture_output=True, text=True, encoding="utf-8")


def pixel(video, seconds, x, y):
    return tuple(subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(seconds), "-i", str(video), "-frames:v", "1", "-vf",
                                 f"crop=2:2:{x}:{y},scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout)


def run(root):
    project = root / "été d'essai"  # accents, a space and a quote: all legal in Windows folder names
    for name in ("clips", "voice", "overlays"):
        (project / name).mkdir(parents=True)
    plan = {"music": "music.mp3", "scenes": [
        {"id": "01", "seconds": 3, "line": "Voilà déjà l'été, {prêt} à partir ?"},
        {"id": "02", "seconds": 2.5, "start": 0.5, "line": "One two three four five six"},
        {"id": "03", "seconds": 3, "caption": "Commandez aujourd’hui", "title": "Goutte\n19 €"}]}
    (project / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")

    empty = edit(project)
    assert empty.returncode == 1 and all(f"clips/0{n}.mp4 is missing" in empty.stderr for n in (1, 2, 3)), empty.stderr
    assert "music.mp3 is missing" in empty.stderr

    # Mixed sizes and frame rates; clip 02 has no audio track, clip 03 gets a separate voice.
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=360x640:r=24:d=4", "-f", "lavfi", "-i", "anoisesrc=d=4:a=0.1", "-pix_fmt", "yuv420p", project / "clips/01.mp4")
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=640x360:r=60:d=2", "-pix_fmt", "yuv420p", project / "clips/02.mp4")
    ffmpeg("-f", "lavfi", "-i", "mandelbrot=s=360x640:r=30", "-t", "4", "-pix_fmt", "yuv420p", project / "clips/03.mp4")
    ffmpeg("-f", "lavfi", "-i", "anoisesrc=d=2:a=0.2", project / "voice/03.wav")
    ffmpeg("-f", "lavfi", "-i", "sine=330:d=2", project / "music.mp3")
    short = edit(project)
    assert short.returncode == 1 and "clips/02 lasts 2.0s but the plan needs 3.0s" in short.stderr, short.stderr

    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=640x360:r=60:d=4", "-pix_fmt", "yuv420p", project / "clips/02.mp4")
    # A transparent 1-second overlay on clip 03: a blue box at the top left, nothing elsewhere.
    ffmpeg("-f", "lavfi", "-i", "color=black@0:s=1080x1920:r=30:d=1,format=rgba,drawbox=w=200:h=200:color=blue:t=fill:replace=1",
           "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", project / "overlays/03.mov")
    (project / "out").mkdir()
    (project / "out/final-v1.mp4").write_bytes(b"earlier cut")  # must be kept
    done = edit(project)
    assert done.returncode == 0, done.stderr
    assert (project / "out/final-v1.mp4").read_bytes() == b"earlier cut" and (project / "out/final-v2.jpg").is_file()
    assert "CHECK" not in done.stdout, done.stdout
    final = project / "out/final-v2.mp4"
    box, beside, after = pixel(final, 6, 50, 50), pixel(final, 6, 600, 50), pixel(final, 7.5, 50, 50)
    assert box[2] > 200 and box[0] < 60, f"overlay is missing: {box}"
    assert max(beside) > 60 and beside[2] - beside[0] < 150, f"overlay hides the clip: {beside}"
    assert not (after[2] > 200 and after[0] < 60), f"overlay did not end: {after}"
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(project / "out/final-v2.mp4")],
                                     check=True, capture_output=True, text=True).stdout)["streams"]
    video, audio = (next(s for s in info if s["codec_type"] == kind) for kind in ("video", "audio"))
    assert (video["width"], video["height"], video["r_frame_rate"]) == (1080, 1920, "30/1"), video
    assert abs(float(video["duration"]) - 8.5) < 0.1 and abs(float(audio["duration"]) - 8.5) < 0.1, (video["duration"], audio["duration"])
    assert audio["sample_rate"] == "48000"
    titles = (project / "out/text.ass").read_text(encoding="utf-8")
    assert "Voilà déjà l'été, prêt" in titles and "Dialogue: 0,0:00:05.50,0:00:07.50,Ad,Commandez" in titles, titles
    assert r"Dialogue: 0,0:00:05.50,0:00:08.50,Title,Goutte\N19 €" in titles, titles
    print("OK", done.stdout)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        run(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as folder:
            run(Path(folder))
