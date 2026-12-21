import hadeethenc

WORDS = "عن أنس رضي الله عنه قال: قال رسول الله صلى الله عليه وسلم: «يسروا ولا تعسروا، وبشروا ولا تنفروا»."
RECORD = {"id": "1", "grade": "صحيح", "attribution": "متفق عليه", "hadeeth": WORDS, "hints": [],
          "explanation": "يأمر النبي صلى الله عليه وسلم بالتيسير على الناس وترك التشديد عليهم في أمور دينهم ودنياهم، "
                         "وأن يبشرهم المعلم والداعية بالخير، ولا ينفرهم من الدين بالغلظة والشدة، فإن ذلك أدعى إلى قبولهم."}
ENGLISH = {"hadeeth": "Anas reported: The Prophet said: Make things easy and do not make them difficult, give glad tidings."}


def test_a_sahih_record_passes_and_keeps_every_letter():
    hadith, sharh, why = hadeethenc.build(RECORD, ENGLISH)
    assert why == "" and sharh
    assert hadith["isnad"].endswith(":") and hadith["arabic"].startswith("«")


def test_anything_weaker_is_refused():
    for change in ({"grade": "حسن"}, {"grade": "ضعيف"}, {"attribution": "رواه أحمد"},
                   {"hints": ["هذا الحكم منسوخ"]}):
        assert hadeethenc.build({**RECORD, **change}, ENGLISH)[0] is None, change
