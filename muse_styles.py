"""Muse proposes style recipes; this machine checks, renders and shows them; only an approval puts one in rotation.

  muse_styles.py ask ["idea"]     queue a style job for Muse
  muse_styles.py ingest           validate and preview whatever Muse answered
  muse_styles.py list | approve NAME | reject NAME

Muse's answer is untrusted text: only JSON recipes that pass styles.validate are used.
"""
import fcntl
import json
import os
import re
import sys
from pathlib import Path

import styles
from config import OUTPUT_DIR
from telegram_notify import send_telegram_video

MUSE_DIR = Path.home() / "hermes-workspace/scripts/muse"
RESULTS = Path("/home/muse/inbox/results")
JOBS_FILE = OUTPUT_DIR / "muse_style_jobs.json"
MAX_PER_ANSWER = 3


def _jobs():
    try:
        return json.loads(JOBS_FILE.read_text())
    except (OSError, ValueError):
        return {}


def _save_jobs(jobs):
    OUTPUT_DIR.mkdir(exist_ok=True)
    JOBS_FILE.write_text(json.dumps(jobs, indent=2))


def ask(idea=""):
    sys.path.insert(0, str(MUSE_DIR))
    import muse

    existing = ", ".join(styles.load_all())
    task = ("Design 3 NEW video background styles for a daily hadith TikTok. Answer with a single ```json block "
            "holding a list of 3 recipes and nothing else. " + (f"Theme wanted: {idea}" if idea else ""))
    context = (
        f"Fields: name (new, lowercase-with-dashes; taken: {existing}), engine 'khaam', scene one of {list(styles.SCENES)}, "
        f"palette one of {list(styles.PALETTES)}, becomes (null or a palette the sky turns into), stars 0-200, "
        "clouds 0-4, seed 0-9999, moon/birds/rain true or false, colors: object of optional #rrggbb overrides for "
        f"{list(styles.COLOR_ROLES)}. Light text sits in the middle, so keep the sky dark enough to read. "
        "No people, no faces, no music. Brand look to lean on: deep violet night fading to warm pink."
    )
    reply = json.loads(muse.submit(task, context, priority=5, force=True))
    if reply.get("status") == "queued":
        jobs = _jobs()
        jobs[reply["job_id"]] = "waiting"
        _save_jobs(jobs)
    return reply


def recipes_in(text):
    """Every valid khaam recipe found in the ```json blocks of an answer."""
    found = []
    for block in re.findall(r"```(?:json)?\s*(.*?)```", text, re.S) or [text]:
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else [data]:
            try:
                recipe = styles.validate(item)
            except ValueError as exc:
                print(f"rejected a recipe: {exc}")
                continue
            if recipe["engine"] == "khaam":
                found.append(recipe)
    return found[:MAX_PER_ANSWER]


def preview(recipe):
    import khaam_render
    from hadith_picker import preview_next

    hadith = preview_next()
    image, video = styles.PENDING_DIR / f"{recipe['name']}.png", styles.PENDING_DIR / f"{recipe['name']}.mp4"
    khaam_render.render(hadith, recipe, image, video, quality="draft")
    send_telegram_video(video, f"New style from Muse: {recipe['name']}\nApprove or reject it on the dashboard, Styles page.")


def ingest():
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(OUTPUT_DIR / "muse_ingest.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return  # a render from the previous run is still going
        jobs = _jobs()
        for job_id, status in list(jobs.items()):
            answer = RESULTS / f"{job_id}.md"
            if status != "waiting" or not answer.is_file():
                continue
            found = recipes_in(answer.read_text(errors="replace")[:50_000])
            styles.PENDING_DIR.mkdir(parents=True, exist_ok=True)
            for recipe in found:
                if recipe["name"] in styles.load_all():
                    continue
                (styles.PENDING_DIR / f"{recipe['name']}.json").write_text(json.dumps(recipe, indent=2))
                try:
                    preview(recipe)
                except Exception as exc:
                    print(f"preview of {recipe['name']} failed: {exc}")
            jobs[job_id] = f"done: {len(found)} recipes"
            _save_jobs(jobs)


def _pending_file(name):
    if not styles.NAME.fullmatch(name):
        raise ValueError("bad style name")
    path = styles.PENDING_DIR / f"{name}.json"
    if not path.is_file():
        raise ValueError(f"no pending style named {name}")
    return path


def approve(name):
    path = _pending_file(name)
    styles.validate(json.loads(path.read_text()))
    os.replace(path, styles.STYLES_DIR / path.name)
    reject_files(name)


def reject(name):
    _pending_file(name).unlink()
    reject_files(name)


def reject_files(name):
    for suffix in (".png", ".mp4"):
        (styles.PENDING_DIR / f"{name}{suffix}").unlink(missing_ok=True)


if __name__ == "__main__":
    command, args = (sys.argv[1] if len(sys.argv) > 1 else "list"), sys.argv[2:]
    if command == "ask":
        print(ask(" ".join(args)))
    elif command == "ingest":
        ingest()
    elif command in ("approve", "reject") and args:
        (approve if command == "approve" else reject)(args[0])
        print(command, args[0], "done")
    else:
        print("approved:", ", ".join(styles.load_all()))
        print("pending:", ", ".join(styles.load_all(styles.PENDING_DIR)) or "none")
