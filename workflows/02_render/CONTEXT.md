# 02_render - generate card, video, and style previews

One job: render the verified hadith as a 1080x1920 vertical video using the next rotated recipe in `styles/*.json`, and separately ingest/preview new Muse style proposals.

## Inputs
- Working (this run): `../../state.json`
- Working (this run): `../../output/`
- Working (this run): `../../styles/pending/`
- Reference (every run): `../../CLAUDE.md`
- Reference (every run): `../../config.py`
- Reference (every run): `../../render.py`
- Reference (every run): `../../image_gen.py`
- Reference (every run): `../../video_gen.py`
- Reference (every run): `../../khaam_render.py`
- Reference (every run): `../../styles.py`
- Reference (every run): `../../styles/classic.json`
- Reference (every run): `../../muse_styles.py`

Do NOT load: `tiktok_poster.py`, `data/bukhari.json`, or `data/muslim.json`.

## Process
1. Test locally without uploading: run `.venv/bin/python run_daily.py --no-post` from the workspace root (override style via `STYLE=<name>`).
2. `render.render_post(hadith)` pulls the next recipe from the shuffled bag of approved `styles/*.json`: `classic` draws the gradient card (`image_gen.py`) and 7-second zoom MP4 (`video_gen.py`); `khaam` recipes composite the text card over an animated Khaam Motion scene (`khaam_render.py`, falling back to `classic` on failure).
3. Every 15 minutes, cron runs `.venv/bin/python muse_styles.py ingest` to validate JSON recipes returned by Muse via `styles.validate()`, save passing candidates to `styles/pending/`, render draft previews, and send them to Telegram for dashboard approval.

## Outputs
- Rendered PNG card and MP4 video -> `../../output/`
- Pending Muse style JSON + draft PNG/MP4 previews -> `../../styles/pending/`
- Ingest log -> `../../output/muse_styles.log`

## Check
Automated validation: `render_post` must return an existing card PNG and MP4 in `output/` (with automatic fallback to `classic` if Khaam fails). For Muse styles, `styles.validate()` rejects invalid recipes and nothing enters `styles/*.json` rotation until approved by the owner on the dashboard or via `.venv/bin/python muse_styles.py approve <name>`.
