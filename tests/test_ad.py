#!/usr/bin/env python3
"""Self-test for ad.py, no network or accounts needed: python tests/test_ad.py"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "ad" / "scripts"))
import ad  # noqa: E402


def raises(message, call, *args):
    try:
        call(*args)
    except ad.Problem as error:
        assert message in str(error), error
        return
    raise AssertionError(f"expected a Problem about {message!r}")


def test_ask():
    seen = []

    class Fake(BaseHTTPRequestHandler):
        def do_POST(self):
            model = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["model"]
            seen.append((self.path.split("/")[1], model, self.headers.get("Authorization")))
            status, text = {"busy-1": (429, ""), "moved-1": (302, ""), "moved-2": (200, "<think>only thoughts</think>"),
                            "good-1": (404, ""), "good-2": (200, "<think>hm</think> Été !")}[model]
            body = json.dumps({"choices": [{"message": {"content": text}}]}).encode()
            self.send_response(status)
            if status == 302:
                self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/stolen")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            raise AssertionError("a redirect was followed")

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base, original = f"http://127.0.0.1:{server.server_port}", (ad.SERVICES, ad.NO_KEY_NEEDED, ad.text_models)
    ad.SERVICES = {"good": ("GOOD", f"{base}/good"), "busy": ("BUSY", f"{base}/busy"),
                   "moved": ("MOVED", f"{base}/moved"), "unused": ("UNUSED", f"{base}/unused")}
    ad.NO_KEY_NEEDED = {"good": None}
    ad.text_models = lambda name: [f"{name}-1", f"{name}-2"]
    try:
        assert ad.ask("Salut", {"BUSY": "k1", "MOVED": "k2"}) == ("Été !", "good, good-2")
        # Own keys first, each sent only to its own service; a used-up one is left after one try; no key, no header.
        assert seen == [("busy", "busy-1", "Bearer k1"), ("moved", "moved-1", "Bearer k2"), ("moved", "moved-2", "Bearer k2"),
                        ("good", "good-1", None), ("good", "good-2", None)], seen
        ad.NO_KEY_NEEDED = {}
        raises("busy: busy-1: HTTP 429", ad.ask, "Salut", {"BUSY": "k1"})
    finally:
        ad.SERVICES, ad.NO_KEY_NEEDED, ad.text_models = original
        server.shutdown()


def test_model_list():
    for name in ad.SERVICES:
        assert ad.text_models(name) and all(isinstance(m, str) for m in ad.text_models(name)), f"no text model for {name}"
    assert "Cohere" not in ad.SERVICES
    cloudflare = {"CF_API_TOKEN": "t"}
    assert "Cloudflare Workers AI" not in [s[0] for s in ad.services(cloudflare)]
    assert any("/accounts/abc/" in s[1] for s in ad.services({**cloudflare, "CF_ACCOUNT_ID": "abc"}))


def test_scenes(root):
    project = root / "my ad & co"
    project.mkdir()
    (project / "plan.json").write_text(json.dumps({"scenes": [
        {"id": "01", "seconds": 5, "image_prompt": "A \"green\" bottle & café"}, {"id": "02", "seconds": 3},
        {"id": "03", "image_prompt": "x", "references": ["../secret.png"]}]}), encoding="utf-8")
    raises("no scene '09'", ad.motion_new, project, "09", "hyperframes")
    raises("no image_prompt", ad.image, project, "02")
    raises("not a file in the project", ad.image, project, "03")

    for scene, engine, source in (("01", "hyperframes", "index.html"), ("02", "remotion", "src/index.jsx")):
        ad.motion_new(project, scene, engine)
        text = (project / "motion" / scene / source).read_text(encoding="utf-8")
        assert "__" not in text.replace("window.__timelines", "") and "1080" in text and "1920" in text
    raises("already exists", ad.motion_new, project, "01", "hyperframes")

    calls, real, limit, broken = [], ad.run, False, False

    def fake(program, *args, **options):  # stands in for codex, npm and npx
        calls.append((program, *args))
        if program == "codex":
            assert "café" in options["input"] and not any("café" in a for a in args), "free text must go through stdin"
            real("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=green:s=64x64", "-frames:v", "1", str(project / "frames/01.raw.png"))
        elif program == "ffmpeg":
            return real(program, *args, **options)
        elif "render" in args and broken:
            return SimpleNamespace(returncode=1)
        elif "render" in args:
            (options["cwd"] / next(a for a in args if a.startswith("../../"))).write_bytes(b"video")
        return SimpleNamespace(returncode=int(program == "codex" and limit), stdout="", stderr="log\nERROR: usage limit, try at 4:56 PM\nmore")

    ad.run = fake
    try:
        ad.motion_render(project, "01", False)
        ad.motion_render(project, "01", False)  # rendering again after an edit is fine
        broken = True
        raises("failed", ad.motion_render, project, "01", False)
        broken = False
        assert [p.name for p in (project / "clips").iterdir()] == ["01.mp4"], "a failed render must keep the previous clip"
        ad.motion_render(project, "02", True)
        assert calls[-1][-5:] == ("../../overlays/02.new.mov", "--codec=prores", "--prores-profile=4444", "--image-format=png", "--pixel-format=yuva444p10le")
        assert (project / "clips/01.mp4").is_file() and (project / "overlays/02.mov").is_file()
        (project / "motion/02/.rendered").unlink()
        (project / "clips/02.mp4").write_bytes(b"made in Flow")
        raises("was not made from", ad.motion_render, project, "02", False)
        assert (project / "clips/02.mp4").read_bytes() == b"made in Flow"
        ad.image(project, "01")
        limit = True  # Codex saves the image, then stops at the plan's limit: keep the image
        ad.image(project, "01")
        raises("ERROR: usage limit, try at 4:56 PM", ad.codex, "café", "read-only")
        assert len(list((project / "frames").glob("01.old-*.png"))) == 1 and (project / "frames/01.png").is_file()
    finally:
        ad.run = real


def test_install(root):
    for _ in range(2):  # installing again updates it
        ad.install(root)
    for folder in (".agents", ".claude"):
        skills = root / folder / "skills"
        assert {p.name for p in skills.iterdir()} == {"ad", "ad-ideas", "ad-motion", "ad-setup"}
        assert (skills / "ad/scripts/ad.py").is_file() and (skills / "ad/templates/remotion/src/index.jsx").is_file()
    for name in ("ad", "ad-ideas", "ad-motion", "ad-setup"):
        command = (root / f".config/opencode/commands/{name}.md").read_text(encoding="utf-8")
        assert f"`{name}` skill" in command and command.endswith("$ARGUMENTS\n") and command.count("---\n") == 2


if __name__ == "__main__":
    test_ask()
    test_model_list()
    for test in (test_scenes, test_install):
        with tempfile.TemporaryDirectory() as folder:
            test(Path(folder).resolve())
    print("OK")
