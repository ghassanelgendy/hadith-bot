"""Verification passes for the daily hadith post. Pure text logic, no browser, so every rule is unit-tested.

A post is allowed only when ALL of these hold:
  1. authenticity: Dorar lists the hadith with the exact wording of the image, graded صحيح, in the collection we took
     it from (صحيح البخاري / صحيح مسلم). The grade and the source come from the Dorar card, not from our own dataset.
  2. the sharh explains THIS wording: Dorar attaches one sharh to a whole family of narrations, so the sharh must
     quote the image's wording (inside « »). A sharh that quotes a different wording is not used.
  3. the sharh text is clean: Arabic only, no page furniture, no stutters, and it ends on a full sentence
     (never cut mid-sentence and never closed with "...").
  4. no sharh of this wording mentions abrogation (نسخ): an authentic hadith whose ruling was lifted is not posted.
Anything that fails is rejected with a reason; nothing is posted "best effort".
"""
import difflib
import re
from dataclasses import dataclass, field

TASHKEEL = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
LETTERS = re.compile(r"[^ء-ي\s]")
SOURCES = {"bukhari": "صحيح البخاري", "muslim": "صحيح مسلم"}
MIN_MATN_SIMILARITY = 0.9      # card text vs the matn in the image
MIN_QUOTE_COVERAGE = 0.85      # share of the image's words the sharh quotes, in order
MIN_SHARH_CHARS = 120
SHARH_LIMIT = 1300             # TikTok description room left after the translation, reference and hashtags
JUNK = ("https://", "http://", "dorar.net", "شرح حديث مشابه", "أحاديث مشابهة", "أصول الحديث", "أسباب ورود", "التصنيف الموضوعي",
        "خلاصة حكم", "اضغط", "تحميل", "انسخ", "Sorry, you have been blocked")
ALLOWED_PUNCT = set("،؛؟.!:()«»\"'-–—,;?/ ")


def norm(text: str) -> str:
    """Arabic letters only, no diacritics, one spelling of alef / yaa / taa marbuta, single spaces."""
    t = TASHKEEL.sub("", text or "")
    t = t.replace("ـ", "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ٱ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")):
        t = t.replace(a, b)
    t = t.replace("صلى الله عليه وسلم", " ")
    return " ".join(LETTERS.sub(" ", t).split())


def similarity(a: str, b: str) -> float:
    a, b = norm(a), norm(b)
    return difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0.0


@dataclass
class Card:
    xplain: str
    text: str            # the whole search-result card as plain text
    matn: str = ""       # the hadith wording on the card
    grade: str = ""
    source: str = ""


def parse_card(xplain: str, text: str) -> Card:
    flat = " ".join((text or "").split())
    matn = re.sub(r"^\d+\s*-\s*", "", flat.split("خلاصة حكم المحدث")[0]).strip()
    grade = re.search(r"خلاصة حكم المحدث\s*:\s*\[?([^\]\n|]*?)\]?\s*(?:الراوي|$)", flat)
    source = re.search(r"المصدر\s*:\s*(.+?)\s*(?:الصفحة|التخريج|$)", flat)
    return Card(str(xplain), flat, matn, grade.group(1).strip() if grade else "", source.group(1).strip() if source else "")


def card_problems(hadith: dict, card: Card) -> list:
    """Why this card does NOT prove `hadith` authentic; an empty list means it does."""
    out = []
    want = SOURCES.get(hadith.get("collection"), "")
    if not want or norm(want) not in norm(card.source):
        out.append(f"source is '{card.source or 'missing'}', not {want}")
    if "صحيح" not in card.grade or "ضعيف" in card.grade or "موضوع" in card.grade:
        out.append(f"grade is '{card.grade or 'missing'}', not صحيح")
    sim = similarity(card.matn, hadith.get("arabic", ""))
    if sim < MIN_MATN_SIMILARITY:
        out.append(f"card wording differs from the image ({sim:.2f} < {MIN_MATN_SIMILARITY})")
    return out


def quotes_of(sharh: str) -> str:
    return " ".join(re.findall(r"«([^»]+)»", sharh or ""))


def quote_coverage(matn: str, sharh: str) -> float:
    """Share of the matn's words that the sharh quotes (inside « ») in the same order; 0 when it quotes nothing."""
    want, got = norm(matn).split(), norm(quotes_of(sharh)).split()
    if not want or not got:
        return 0.0
    blocks = difflib.SequenceMatcher(None, want, got, autojunk=False).get_matching_blocks()
    return sum(b.size for b in blocks) / len(want)


def sharh_explains(hadith: dict, sharh: str) -> list:
    cov = quote_coverage(hadith.get("arabic", ""), sharh)
    return [] if cov >= MIN_QUOTE_COVERAGE else [f"the sharh quotes {cov:.0%} of this wording (needs {MIN_QUOTE_COVERAGE:.0%}): it explains another narration"]


def clean_sharh(raw: str) -> str:
    """The sharh body from an explain page, without page furniture, diacritics or line breaks."""
    t = raw or ""
    if "شرح الحديث" in t:
        t = t.split("شرح الحديث", 1)[-1].lstrip(" :：")
    t = t.split("https://dorar.net")[0]
    t = TASHKEEL.sub("", t)
    return " ".join(t.split())


def sharh_problems(sharh: str) -> list:
    out = []
    t = sharh or ""
    if len(t) < MIN_SHARH_CHARS:
        out.append(f"sharh is too short ({len(t)} chars)")
    for j in JUNK:
        if j in t:
            out.append(f"page text leaked into the sharh ({j!r})")
    odd = sorted({c for c in t if not ("ء" <= c <= "ي" or c.isdigit() or c in ALLOWED_PUNCT)})
    if odd:
        out.append("unexpected characters: " + " ".join(repr(c) for c in odd[:8]))
    words = t.split()
    for i in range(len(words) - 1):
        if words[i] == words[i + 1] and len(words[i]) > 1 and words[i] not in ("لا", "ما", "قد"):
            out.append(f"repeated word {words[i]!r}")
            break
    if "..." in t or "…" in t:
        out.append("contains '...' (a cut-off text)")
    if re.search(r"(.)\1{3,}", t):
        out.append("a letter repeats four times in a row")
    if t.count("«") != t.count("»") or t.count("(") != t.count(")"):
        out.append("unbalanced quotes or brackets")
    return out


# errs on the side of skipping: any form of the word, even in passing, refuses the hadith
ABROGATION = re.compile(r"(?<![ء-ي])[وفبل]{0,2}(?:ال)?(?:منسوخ|ناسخ|نسخ|ينسخ|تنسخ|انتسخ)[ء-ي]{0,3}(?![ء-ي])")


def mentions_abrogation(sharh: str) -> bool:
    return bool(ABROGATION.search(norm(sharh)))


def fit_sharh(sharh: str, limit: int = SHARH_LIMIT) -> str:
    """Cut at the last full sentence that fits; '' when no sentence end exists after 300 chars (never cut mid-sentence, never '...')."""
    t = " ".join((sharh or "").split())
    if len(t) <= limit:
        return t if re.search(r"[.!؟?]\s*[»)\"]?$", t) else ""
    window = t[:limit]
    cut = max(window.rfind(m) for m in (". ", "؟ ", "! ", ".»", ".)"))
    return window[: cut + 1].strip() if cut >= 300 else ""


@dataclass
class Verdict:
    ok: bool = False
    sharh: str = ""
    reasons: list = field(default_factory=list)
    transient: bool = False   # the lookup itself failed (blocked, offline): retry later instead of rejecting the hadith
    card: Card = None


def judge(hadith: dict, cards: list, sharh_for) -> Verdict:
    """cards: [Card]; sharh_for(card) -> raw explain-page text. Tries every card that proves authenticity, best match first."""
    verdict = Verdict()
    good = []
    for c in cards:
        problems = card_problems(hadith, c)
        if problems:
            verdict.reasons.append(f"card {c.xplain}: " + "; ".join(problems))
        else:
            good.append(c)
    if not good:
        verdict.reasons.insert(0, "no Dorar card proves this wording is a صحيح narration in " + SOURCES.get(hadith.get("collection"), "?"))
        return verdict
    seen = set()
    for c in sorted(good, key=lambda c: -similarity(c.matn, hadith.get("arabic", ""))):
        if c.xplain in seen or len(seen) >= 3:
            continue
        seen.add(c.xplain)
        raw = sharh_for(c)
        if raw is None:
            verdict.transient = True
            verdict.reasons.append(f"sharh {c.xplain}: could not be fetched")
            continue
        if mentions_abrogation(clean_sharh(raw)):   # the whole sharh, not the cut one; one mention refuses the hadith
            return Verdict(False, "", [f"sharh {c.xplain}: mentions abrogation (نسخ)"])
        text = fit_sharh(clean_sharh(raw))
        problems = sharh_problems(text) if text else ["no full-sentence sharh fits the description"]
        problems += sharh_explains(hadith, clean_sharh(raw)) if text else []
        if problems:
            verdict.reasons.append(f"sharh {c.xplain}: " + "; ".join(problems))
            continue
        return Verdict(True, text, [], False, c)
    verdict.transient = verdict.transient and not verdict.sharh
    return verdict
