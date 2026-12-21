"""Animated background from the Khaam Motion scene kit, with the still hadith card on top.

The card is the same PIL text layer the classic style uses, so the verified Arabic is never re-typeset.
The kit is read from the locally installed skill (git-ignored: its licence forbids republishing it).
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw

from config import BASE_DIR, IMAGE_HEIGHT, IMAGE_WIDTH, OUTPUT_DIR
from image_gen import SAFE_SIDE, draw_text_block

KIT = BASE_DIR / ".claude/skills/khaam-motion/templates/hyperframes"
HYPERFRAMES = "hyperframes@0.8.225"  # the version the skill pins
DURATION = 15

PAGE = """<!doctype html>
<html lang="ar" data-resolution="portrait">
<head>
<meta charset="UTF-8">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<script src="kit/kit.js"></script>
<script src="kit/scene.js"></script>
<style>
  * { margin: 0; padding: 0; }
  html, body, #root { width: 1080px; height: 1920px; overflow: hidden; background: #050915; }
  #root, #world, #card { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; }
  #shade { position: absolute; left: 0; top: 150px; width: 1080px; height: 1400px;
           background: radial-gradient(closest-side, rgba(5,7,20,.62), rgba(5,7,20,.45) 60%, rgba(5,7,20,0)); }
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="__DURATION__" data-fps="30" data-width="1080" data-height="1920">
  <svg id="world" xmlns="http://www.w3.org/2000/svg"></svg>
  <div id="shade"></div>
  <img id="card" src="assets/card.png" alt="">
</div>
<script>
  var R = __RECIPE__, D = __DURATION__;
  var tl = gsap.timeline({ paused: true });
  var S = Khaam.stage("#world", { palette: R.palette, colors: R.colors, duration: D, tl: tl, seed: R.seed,
                                  horizon: 1350, light: { x: 720, y: 1290 }, wind: 0.5 });
  S.sky({ glowW: 1100, glowH: 520 });
  if (R.stars) S.stars({ count: R.stars, bottom: 1150 });
  if (R.moon) S.moon({ x: 850, y: 215, r: 34, phase: "crescent" });
  if (R.becomes === "dawn") S.sun({ x: 720, y: 1290, r: 58, rise: { from: 150, at: 4, dur: 7 } });
  if (R.clouds) S.clouds({ y: 1050, count: R.clouds, spread: 180, minW: 520, maxW: 820, drift: -220 });
  if (R.scene === "sea") {
    S.sea({ y: 1350, lightX: 720 });
  } else if (R.scene === "hills") {
    S.hills({ layer: "far", y: 1350, height: 240, role: "far" });
    S.hills({ layer: "mid", y: 1470, height: 190, role: "mid" });
    S.ground({ layer: "ground", y: 1560, texture: "grass" });
  } else if (R.scene === "town") {
    S.town({ layer: "mid", y: 1560, from: -100, to: 1180, lit: 0.6 });
    S.ground({ layer: "ground", y: 1550, texture: "stone" });
  } else {
    S.dunes({ layer: "far", y: 1350, height: 120, count: 3, tone: 0.55, seed: 4 });
    S.dunes({ layer: "mid", y: 1450, height: 150, count: 2, tone: 0.25, seed: 8 });
    S.ground({ layer: "ground", y: 1500, texture: "sand", marks: 90 });
    if (R.scene === "oasis") {
      S.pool({ layer: "ground", x: 620, y: 1620, rx: 340, ry: 54 });
      S.palm({ layer: "near", x: 930, y: 1600, h: 420, lean: -7, fronds: 13, seed: 7 });
      S.palm({ layer: "near", x: 130, y: 1620, h: 300, lean: 8, fronds: 11, seed: 12 });
    }
  }
  if (R.rain) S.rain({ density: 0.8, angle: 9 });
  if (R.birds) S.birds({ count: 4, x: 900, y: 1150, dx: -700, dy: -90, at: 5, dur: 6, size: 1.1 });
  if (R.becomes) S.relight(R.becomes, { at: 4, dur: 8 });
  S.push({ from: 1, to: 1.09, at: 0, dur: D, origin: [540, 1500] });
  S.film({ grain: 0.06, vignette: 0.45 });
  window.__timelines = window.__timelines || {};
  window.__timelines["main"] = tl;
</script>
</body>
</html>
"""


def available():
    return (KIT / "kit" / "kit.js").is_file() and shutil.which("npx") is not None


def build_project(hadith, recipe, project):
    if project.exists():
        shutil.rmtree(project)
    (project / "assets").mkdir(parents=True)
    shutil.copytree(KIT / "kit", project / "kit", ignore=shutil.ignore_patterns("examples"))
    shutil.copy(KIT / "hyperframes.json", project / "hyperframes.json")
    card = Image.new("RGBA", (IMAGE_WIDTH, IMAGE_HEIGHT), (0, 0, 0, 0))
    draw_text_block(ImageDraw.Draw(card), hadith, SAFE_SIDE)
    card.save(project / "assets" / "card.png")
    page = PAGE.replace("__RECIPE__", json.dumps(recipe)).replace("__DURATION__", str(DURATION))
    (project / "index.html").write_text(page, encoding="utf-8")


def render(hadith, recipe, image_path, video_path, quality="standard"):
    """Render the video, then take its cover still. Raises if HyperFrames fails."""
    project = OUTPUT_DIR / "khaam_project"
    build_project(hadith, recipe, project)
    video_path.unlink(missing_ok=True)
    # HyperFrames needs ffmpeg and ffprobe on PATH; they live in ~/.local/bin, which the dashboard service's PATH lacks
    path = f"{os.environ.get('PATH', '/usr/bin:/bin')}:{Path.home() / '.local/bin'}"
    env = {**os.environ, "PATH": path, "HYPERFRAMES_NO_TELEMETRY": "1"}
    cmd = ["nice", "-n", "10", "npx", "--yes", HYPERFRAMES, "render",
           "--output", str(video_path), "--quality", quality, "--workers", "1"]
    result = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True, timeout=1800)
    if result.returncode or not video_path.exists():
        raise RuntimeError(f"khaam render failed: {(result.stderr or result.stdout)[-600:]}")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-ss", "1", "-i", str(video_path),
                    "-frames:v", "1", str(image_path)], check=True, capture_output=True)
