import unittest

from hadith_verify import mentions_abrogation


class AbrogationTests(unittest.TestCase):
    def test_flags_abrogation(self):
        for text in ("وهذا الحكم منسوخ بقوله", "ثم نُسِخَ ذلك", "وفي الحديث: النَّسْخُ في السنة"):
            self.assertTrue(mentions_abrogation(text), text)

    def test_leaves_ordinary_text(self):
        self.assertFalse(mentions_abrogation("يحث النبي على الصدق ونصح المسلمين وينسب إليه"))


if __name__ == "__main__":
    unittest.main()
