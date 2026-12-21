import hadith_verify as hv

# The post that was reviewed: Muslim 1550 (Ibn Abbas), whose Dorar sharh is attached to Jabir's different wording.
HADITH = {"collection": "muslim", "arabic": "من كانت له أرض فإنه أن يمنحها أخاه خير"}
CARD = hv.parse_card("4937", "1 - مَن كانَت له أرضٌ فإنَّه أن يَمنَحَها أخاه خَيرٌ.\nخلاصة حكم المحدث : [صحيح]\n"
                     "الراوي : عبدالله بن عباس | المحدث : مسلم | المصدر : صحيح مسلم\nالصفحة أو الرقم : 1550 التخريج : أخرجه البخاري")
JABIR = ("جاء الإسلام لينظم العلاقات والمعاملات بين الناس، وجعل هذه العلاقات قائمة على مبدأ التعاون والألفة. وفي هذا الحديث يحكي جابر "
         "أن الصحابة كانوا يزرعون الأرض، فقال لهم صلى الله عليه وسلم: «من كانت له أرض فليزرعها» بنفسه، «أو ليمنحها» يجعلها منيحة لغيره، "
         "«فإن لم يفعل فليمسك أرضه»، فلا يمنحها، ولا يكريها. وقد استشكل هذا بأن في إمساكها بغير زراعة تضييعا لمنفعتها.")
RIGHT = ("في هذا الحديث يبين النبي صلى الله عليه وسلم فضل الإحسان إلى الإخوان، فيقول: «من كانت له أرض فإنه أن يمنحها أخاه خير» أي أن يعطيها "
         "لأخيه ليزرعها بلا مقابل أفضل من أن يأخذ عليها أجرا. وفي الحديث الحث على التعاون والمواساة بين المسلمين، وبيان سماحة الشريعة.")


def test_card_is_parsed_and_proves_authenticity():
    assert (CARD.grade, CARD.source) == ("صحيح", "صحيح مسلم")
    assert hv.card_problems(HADITH, CARD) == []


def test_a_weak_or_foreign_card_does_not_prove_it():
    weak = hv.parse_card("1", "1 - مَن كانَت له أرضٌ فإنَّه أن يَمنَحَها أخاه خَيرٌ. خلاصة حكم المحدث : ضعيف الراوي : x | المحدث : الألباني | المصدر : السلسلة الضعيفة الصفحة أو الرقم : 1")
    assert len(hv.card_problems(HADITH, weak)) == 2
    other = hv.parse_card("2", "1 - إنما الأعمال بالنيات خلاصة حكم المحدث : [صحيح] الراوي : x | المحدث : مسلم | المصدر : صحيح مسلم الصفحة")
    assert any("differs" in p for p in hv.card_problems(HADITH, other))


def test_a_sharh_of_a_different_wording_is_refused():
    assert hv.sharh_explains(HADITH, JABIR)  # quotes Jabir's «فليزرعها أو ليمنحها», not this wording
    assert hv.sharh_explains(HADITH, RIGHT) == []
    assert hv.sharh_explains(HADITH, "شرح بلا اقتباس من الحديث أبدا " * 8)  # no quote at all: cannot prove it


def test_judge_rejects_the_wrong_sharh_and_accepts_the_right_one():
    bad = hv.judge(HADITH, [CARD], lambda c: JABIR)
    assert not bad.ok and any("another narration" in r for r in bad.reasons)
    good = hv.judge(HADITH, [CARD], lambda c: "شرح الحديث : " + RIGHT)
    assert good.ok and good.sharh.startswith("في هذا الحديث") and good.sharh.endswith(".")


def test_judge_without_a_proving_card_rejects_and_a_failed_fetch_is_transient():
    assert not hv.judge(HADITH, [], lambda c: RIGHT).ok
    down = hv.judge(HADITH, [CARD], lambda c: None)
    assert not down.ok and down.transient


def test_sharh_hygiene():
    assert hv.sharh_problems(RIGHT) == []
    assert any("leaked" in p for p in hv.sharh_problems(RIGHT + " شرح حديث مشابه"))
    assert any("repeated" in p for p in hv.sharh_problems(RIGHT.replace("الإحسان", "الإحسان الإحسان")))
    assert any("unexpected" in p for p in hv.sharh_problems(RIGHT + " abc"))
    assert any("..." in p for p in hv.sharh_problems(RIGHT + "..."))
    assert any("short" in p for p in hv.sharh_problems("قصير."))


def test_fit_sharh_cuts_on_a_sentence_never_mid_sentence_or_with_dots():
    long = " ".join(["هذه جملة كاملة من الشرح تتكرر هنا للاختبار."] * 60)
    out = hv.fit_sharh(long, 400)
    assert out.endswith(".") and len(out) <= 400 and "..." not in out
    assert hv.fit_sharh("نص طويل بلا نهاية جملة " * 80, 400) == ""
    assert hv.fit_sharh("جملة قصيرة تنتهي هنا بشكل كامل وواضح.", 400).endswith(".")
    assert hv.fit_sharh("نص قصير بلا نقطة في النهاية", 400) == ""
