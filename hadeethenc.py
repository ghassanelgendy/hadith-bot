"""Daily hadith from HadeethEnc (موسوعة الأحاديث النبوية) through its public API.

A hadith is used only when HadeethEnc grades it exactly صحيح and attributes it to al-Bukhari, Muslim or both,
its explanation does not mention abrogation, and every letter can be drawn. Anything else is passed over for the next.
"""
import hashlib
import json
import re
import urllib.request
from datetime import date

import hadith_picker as hp
import hadith_verify as hv
from config import MAX_ARABIC_LEN, MAX_ENGLISH_LEN, OUTPUT_DIR

API = "https://hadeethenc.com/api/v1/"
IDS_FILE = OUTPUT_DIR / "hadeethenc_ids.json"
ATTRIBUTIONS = {"متفق عليه": "Agreed upon (al-Bukhari and Muslim)", "رواه البخاري": "Sahih al-Bukhari",
                "رواه مسلم": "Sahih Muslim"}
MAX_TRIES = 80

VerificationUnavailable = hp.VerificationUnavailable


def _get(path):
    try:
        request = urllib.request.Request(API + path, headers={"User-Agent": "hadith-bot"})
        with urllib.request.urlopen(request, timeout=30) as resp:
            return json.load(resp)
    except Exception as exc:
        raise VerificationUnavailable(f"HadeethEnc lookup failed: {type(exc).__name__}: {str(exc)[:120]}") from exc


def all_ids():
    """Every Arabic hadith id, fetched once. Returned in a fixed shuffled order so the next pick is predictable."""
    try:
        ids = json.loads(IDS_FILE.read_text())
    except (OSError, ValueError):
        found = set()
        for root in _get("categories/roots/?language=ar"):
            page, last = 1, 1
            while page <= last:
                data = _get(f"hadeeths/list/?language=ar&category_id={root['id']}&page={page}&per_page=200")
                found.update(h["id"] for h in data["data"])
                page, last = page + 1, int(data["meta"]["last_page"])
        ids = sorted(found)
        OUTPUT_DIR.mkdir(exist_ok=True)
        IDS_FILE.write_text(json.dumps(ids))
    return sorted(ids, key=lambda i: hashlib.sha1(str(i).encode()).hexdigest())


def _drawable(text):
    """The text as the card can draw it, or None when drawing it would lose a letter."""
    text = (text or "").replace("ﷺ", hp.SALLALLAH)
    clean = hp.sanitize(text)
    return clean if hp._letters(clean) == hp._letters(text) else None


def build(record, english):
    """-> (hadith, sharh, "") when the record passes every rule, else (None, "", why)."""
    if record.get("grade", "").strip() != "صحيح":
        return None, "", f"grade {record.get('grade')!r}"
    source = record.get("attribution", "").strip().rstrip(".")
    if source not in ATTRIBUTIONS:
        return None, "", f"attribution {source!r}"
    explanation = record.get("explanation", "")
    if hv.mentions_abrogation(" ".join([explanation, *record.get("hints", [])])):
        return None, "", "mentions abrogation"
    whole = " ".join(record.get("hadeeth", "").split())
    split = re.match(r'^(.*?:)\s*([«"“].*)$', whole, re.S)  # narrator line / the words; nothing is dropped
    isnad, matn = (_drawable(split.group(1)), _drawable(split.group(2))) if split else ("", _drawable(whole))
    if matn is None or isnad is None:
        return None, "", "a letter the card font cannot draw"
    if not hp.MIN_ARABIC_LEN <= len(isnad) + len(matn) <= MAX_ARABIC_LEN:
        return None, "", "Arabic length does not fit the card"
    translation = " ".join((english.get("hadeeth") or "").split())
    if not hp.MIN_ENGLISH_LEN <= len(translation) <= MAX_ENGLISH_LEN:
        return None, "", "English length"
    text = hv.TASHKEEL.sub("", explanation).replace("ﷺ", hp.SALLALLAH)
    sharh = hv.fit_sharh(" ".join(text.split()))
    if not sharh or hv.sharh_problems(sharh):
        return None, "", "explanation not clean: " + "; ".join(hv.sharh_problems(sharh))[:150]
    hadith = {"id": f"he-{record['id']}", "collection": source, "hadith_number": int(record["id"]), "book": "",
              "arabic": matn, "isnad": isnad, "english": translation, "narrator": "",
              "reference_ar": f"{source} • موسوعة الأحاديث النبوية", "reference_en": f"{ATTRIBUTIONS[source]} - HadeethEnc {record['id']}"}
    return hadith, sharh, ""


def _already_posted(state):
    """Wordings posted before (from either source), normalised."""
    posted = set(state.get("posted", []))
    old = [h["arabic"] for h in hp.load_hadiths() if h["id"] in posted]
    old += [v["arabic"] for v in state.get("verified", {}).values() if v.get("arabic")]
    return [hv.norm(a) for a in old]


def _repeats(arabic, old):
    new = hv.norm(arabic)
    return any(o and (o in new or new in o or hv.difflib.SequenceMatcher(None, o, new).ratio() >= 0.8) for o in old)


def _candidates(state, remember):
    """Passing hadiths in order. With `remember`, the ones that fail are noted so they are not fetched again."""
    skip = set(state.get("posted", [])) | set(state.get("he_skipped", []))
    old, tries = _already_posted(state), 0
    for number in all_ids():
        hid = f"he-{number}"
        if hid in skip:
            continue
        tries += 1
        if tries > MAX_TRIES:
            return
        record = _get(f"hadeeths/one/?language=ar&id={number}")
        worth_english = record.get("grade", "").strip() == "صحيح" and record.get("attribution", "").strip().rstrip(".") in ATTRIBUTIONS
        english = _get(f"hadeeths/one/?language=en&id={number}") if worth_english and "en" in record.get("translations", []) else {}
        hadith, sharh, why = build(record, english)
        if hadith and _repeats(hadith["arabic"], old):
            hadith, why = None, "already posted"
        if hadith:
            yield hadith, sharh
        elif remember:
            state.setdefault("he_skipped", []).append(hid)
            print(f"passed over {hid}: {why}")


def pick_today():
    """-> (hadith, sharh). The same pick all day; recorded in state.json like the dataset picks were."""
    state = hp.load_state()
    today = date.today().isoformat()
    current = state.get("today") or {}
    if state.get("last_date") == today and current.get("id", "").startswith("he-"):
        return current, state["verified"][current["id"]]["sharh"]
    for hadith, sharh in _candidates(state, remember=True):
        state["posted"].append(hadith["id"])
        state.setdefault("matn_hashes", []).append(hp.matn_fingerprint(hadith["arabic"]))
        state["history"].append({"date": today, "id": hadith["id"], "collection": hadith["collection"],
                                 "hadith_number": hadith["hadith_number"], "book": ""})
        hadith["post_number"] = len(state["history"])
        state["today"], state["last_date"] = hadith, today
        state.setdefault("verified", {})[hadith["id"]] = {"sharh": sharh, "arabic": hadith["arabic"], "date": today}
        hp.save_state(state)
        return hadith, sharh
    hp.save_state(state)  # keep what was passed over, so the next run continues further down the list
    raise VerificationUnavailable(f"no hadith passed in {MAX_TRIES} candidates")


def preview_next():
    """The hadith a fresh pick would choose, without recording anything."""
    state = hp.load_state()
    for hadith, _sharh in _candidates(state, remember=False):
        hadith["post_number"] = len(state["history"]) + 1
        return hadith
    return None
