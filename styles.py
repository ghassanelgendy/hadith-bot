"""Style recipes. A recipe is data only: every field is checked against this list, nothing in it is executed."""
import json
import random
import re

from config import BASE_DIR

STYLES_DIR = BASE_DIR / "styles"
PENDING_DIR = STYLES_DIR / "pending"

SCENES = ("dunes", "sea", "hills", "oasis", "town")
PALETTES = ("night", "dusk", "dawn")
COLOR_ROLES = ("sky0", "sky1", "sky2", "sky3", "glow", "rim", "far", "mid", "near", "ground", "water", "cloud")
NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,39}")
HEX = re.compile(r"#[0-9a-fA-F]{6}")


def validate(recipe):
    """Return a clean copy of a khaam recipe, or raise ValueError saying which field is wrong."""
    def need(ok, field):
        if not ok:
            raise ValueError(f"bad style field: {field}")

    need(isinstance(recipe, dict), "recipe is not an object")
    need(isinstance(recipe.get("name"), str) and NAME.fullmatch(recipe["name"]), "name")
    if recipe.get("engine") == "classic":
        return {"name": recipe["name"], "engine": "classic"}
    need(recipe.get("engine") == "khaam", "engine")
    need(recipe.get("scene") in SCENES, "scene")
    need(recipe.get("palette") in PALETTES, "palette")
    clean = {k: recipe[k] for k in ("name", "engine", "scene", "palette")}
    becomes = recipe.get("becomes")
    need(becomes is None or becomes in PALETTES, "becomes")
    clean["becomes"] = becomes
    for key, top in (("stars", 200), ("clouds", 4), ("seed", 9999)):
        value = recipe.get(key, 0)
        need(type(value) is int and 0 <= value <= top, key)
        clean[key] = value
    for key in ("moon", "birds", "rain"):
        value = recipe.get(key, False)
        need(type(value) is bool, key)
        clean[key] = value
    colors = recipe.get("colors", {})
    need(isinstance(colors, dict), "colors")
    for role, value in colors.items():
        need(role in COLOR_ROLES and isinstance(value, str) and HEX.fullmatch(value), f"colors.{role}")
    clean["colors"] = colors
    return clean


def load_all(folder=STYLES_DIR):
    found = {}
    for path in sorted(folder.glob("*.json")):
        try:
            recipe = validate(json.loads(path.read_text(encoding="utf-8")))
        except ValueError as exc:  # includes bad JSON
            print(f"style {path.name} skipped: {exc}")
            continue
        found[recipe["name"]] = recipe
    return found


def pick(bag, avoid=None):
    """Draw from a shuffled bag, so every approved style runs once before any repeats. -> (recipe, names left)."""
    approved = load_all()
    if not approved:
        return {"name": "classic", "engine": "classic"}, []
    bag = [n for n in bag if n in approved]
    if not bag:
        bag = random.sample(list(approved), len(approved))
        if len(bag) > 1 and bag[0] == avoid:
            bag.append(bag.pop(0))
    return approved[bag[0]], bag[1:]
