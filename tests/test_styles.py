import json
import unittest

import muse_styles
import styles

GOOD = {"name": "ok-one", "engine": "khaam", "scene": "sea", "palette": "night"}


class StyleTests(unittest.TestCase):
    def test_shipped_styles_are_valid(self):
        for path in styles.STYLES_DIR.glob("*.json"):
            styles.validate(json.loads(path.read_text()))

    def test_unknown_values_are_refused(self):
        for bad in ({"scene": "x"}, {"name": "../etc"}, {"colors": {"sky0": "red;}</script>"}}, {"stars": 10 ** 9}):
            with self.assertRaises(ValueError):
                styles.validate({**GOOD, **bad})

    def test_extra_fields_are_dropped(self):
        self.assertNotIn("script", styles.validate({**GOOD, "script": "alert(1)"}))

    def test_answer_parsing_keeps_only_valid_recipes(self):
        answer = "text\n```json\n" + json.dumps([GOOD, {**GOOD, "scene": "x"}]) + "\n```"
        self.assertEqual([r["name"] for r in muse_styles.recipes_in(answer)], ["ok-one"])

    def test_bag_uses_every_style_once(self):
        bag, seen = [], []
        for _ in styles.load_all():
            recipe, bag = styles.pick(bag)
            seen.append(recipe["name"])
        self.assertEqual(sorted(seen), sorted(styles.load_all()))


if __name__ == "__main__":
    unittest.main()
