"""One entry point for both engines, used by the daily run, the dashboard and style previews."""
import json
import os

import khaam_render
import styles
from config import OUTPUT_DIR, STATE_FILE
from hadith_picker import load_state
from image_gen import generate_image, generate_layers, pick_palette
from video_gen import generate_video


def next_style():
    """Choose the style and classic palette for a post and remember them, so the next one differs."""
    state = load_state()
    forced = styles.load_all().get(os.environ.get("STYLE", ""))
    if forced:
        recipe = forced
    else:
        recipe, state["style_bag"] = styles.pick(state.get("style_bag", []), avoid=state.get("last_style"))
    palette = pick_palette(avoid=state.get("last_palette"))
    state["last_style"], state["last_palette"] = recipe["name"], palette
    with open(STATE_FILE, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)
    return recipe, palette


def classic(hadith, stem, palette=None):
    palette = palette or pick_palette()
    image = generate_image(hadith, OUTPUT_DIR / f"{stem}.png", palette=palette)
    bg, text = generate_layers(hadith, OUTPUT_DIR / f"{stem}_bg.png", OUTPUT_DIR / f"{stem}_text.png", palette=palette)
    return image, generate_video(bg, text, OUTPUT_DIR / f"{stem}.mp4")


def render_post(hadith, recipe=None, palette=None, stem="hadith"):
    """Return (image_path, video_path). A failed khaam render falls back to classic so the day is not lost."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    if recipe is None:
        recipe, palette = next_style()
    if recipe["engine"] == "khaam" and khaam_render.available():
        image, video = OUTPUT_DIR / f"{stem}.png", OUTPUT_DIR / f"{stem}.mp4"
        try:
            khaam_render.render(hadith, recipe, image, video)
            print(f"Style: {recipe['name']}")
            return image, video
        except Exception as exc:
            print(f"Style {recipe['name']} failed, using classic: {exc}")
    return classic(hadith, stem, palette)
