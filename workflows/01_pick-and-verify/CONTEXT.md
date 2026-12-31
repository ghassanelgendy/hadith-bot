# 01_pick-and-verify - select verified Sahih hadith

One job: pick one unused Sahih hadith (al-Bukhari and/or Muslim) with its Arabic sharh and English translation from HadeethEnc, ensuring zero duplication and complete Arabic font glyph coverage.

## Inputs
- Working (this run): `../../state.json`
- Working (this run): `../../hadiths_reference.json`
- Reference (every run): `../../CLAUDE.md`
- Reference (every run): `../../config.py`
- Reference (every run): `../../hadeethenc.py`
- Reference (every run): `../../hadith_verify.py`
- Reference (every run): `../../hadith_picker.py`
- Reference (every run): `../../data/bukhari.json`
- Reference (every run): `../../data/muslim.json`

Do NOT load: `tiktok_poster.py`, `Khaam/`, or old renders in `output/`.

## Process
1. If `output/last_upload_date` already equals today (when posting live), stop immediately so retries never duplicate a post.
2. `run_daily.py` calls `hadeethenc.pick_today()`, which queries the HadeethEnc API and filters strictly for: graded صحيح, attributed to Sahih al-Bukhari and/or Sahih Muslim, not abrogated, length within card bounds, not previously posted (by ID and matn fingerprint in `state.json`), and every Arabic letter drawable by the configured card font.
3. Never modify or paraphrase authenticated hadith text or the reference corpus.

## Outputs
- Selected hadith & sharh in memory for `02_render`, with tracking updated in `../../state.json` and `../../hadiths_reference.json`.

## Check
Automated verification inside `hadeethenc.py` (`pick_today`) and `hadith_verify.py`: if no valid Sahih narration passes grade, source, deduplication, and font glyph checks (or the API is unreachable), `run_daily.py` exits non-zero and alerts Telegram without rendering or consuming a post.
