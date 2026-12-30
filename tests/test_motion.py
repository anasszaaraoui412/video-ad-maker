#!/usr/bin/env python3
"""Render both motion templates for real and edit them together: python tests/test_motion.py [KEEP_DIR]

Needs Node.js 22.19+ and access to npm; the first run downloads several hundred MB.
"""
import json
from pathlib import Path
import subprocess
import sys

AD = Path(__file__).resolve().parents[1] / "skills" / "ad" / "scripts" / "ad.py"

sys.stdout.reconfigure(encoding="utf-8")  # Windows defaults to an encoding without most symbols


def ad(*args):
    done = subprocess.run([sys.executable, str(AD), *map(str, args)], stdout=subprocess.PIPE, text=True, encoding="utf-8")
    print(done.stdout, flush=True)
    assert done.returncode == 0, f"ad.py {args} failed"
    return done.stdout


def replace(path, *pairs):
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        assert old in text, old
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


project = Path(sys.argv[1] if len(sys.argv) == 2 else "test-output").resolve() / "motion ad"
project.mkdir(parents=True)
scene = {"seconds": 3, "caption": ""}
(project / "plan.json").write_text(json.dumps({"scenes": [
    {"id": "01", **scene}, {"id": "02", **scene}, {"id": "03", **scene}, {"id": "04", **scene}]}), encoding="utf-8")
(project / "clips").mkdir()
for name in ("03", "04"):  # moving footage under the two overlays
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=540x960:r=30:d=3", "-pix_fmt", "yuv420p",
                    str(project / f"clips/{name}.mp4")], check=True)
for name, engine in (("01", "hyperframes"), ("02", "remotion"), ("03", "hyperframes"), ("04", "remotion")):
    ad("motion", project, name, "--new", "--engine", engine)
replace(project / "motion/03/index.html", ("background: #10231b;\n", "background: transparent;\n"),
        ('<div id="disc" class="clip" data-start="0" data-duration="3" data-track-index="0"></div>', ""),
        ('      timeline.fromTo("#disc", { scale: 0.7 }, { scale: 1.25, duration: seconds, ease: "none" }, 0);\n', ""))
replace(project / "motion/04/src/index.jsx", ('backgroundColor: "#10231b", ', ""),
        ('      <div className="disc" style={{ position: "absolute", width: 900, height: 900, left: "50%", top: "50%", margin: -450, borderRadius: "50%", background: "#1b3d2f" }} />\n', ""),
        ('        .fromTo(".disc", { scale: 0.7 }, { scale: 1.25, duration: SECONDS, ease: "none" }, 0)\n', ""))
for name, *overlay in (("01",), ("02",), ("03", "--overlay"), ("04", "--overlay")):
    ad("motion", project, name, *overlay)
for name in ("03", "04"):
    pixels = subprocess.run(["ffmpeg", "-v", "error", "-ss", "2.5", "-i", str(project / f"overlays/{name}.mov"), "-frames:v", "1",
                             "-vf", "alphaextract,scale=108:192", "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
    assert min(pixels) < 10 and max(pixels) > 240, f"overlay {name} is not transparent around solid text"
report = ad("edit", project)
assert "black picture" not in report and "frozen picture" not in report, report
print("OK")
