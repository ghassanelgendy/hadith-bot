# Hadith Bot (social-media) - the pipeline

The flow in one line: pick a verified Sahih hadith + Arabic sharh from HadeethEnc, render a calligraphy card/video in the next rotated style, mix Islamic vocal audio, upload to TikTok Studio, and send a plain-text Telegram confirmation.

> Safe ICM overlay: existing root scripts (`run_daily.py`, `hadeethenc.py`, `render.py`, `tiktok_poster.py`, `muse_styles.py`, `web_ui.py`), `styles/`, `data/`, and `output/` stay in place so live crons and `hadith-dashboard` remain unbroken.

## Stages

| Stage | Job | Contract |
|---|---|---|
| `01_pick-and-verify` | Fetch Sahih hadith + sharh, dedupe, check glyph coverage | [CONTEXT.md](workflows/01_pick-and-verify/CONTEXT.md) |
| `02_render` | Render classic or Khaam Motion video & ingest Muse styles | [CONTEXT.md](workflows/02_render/CONTEXT.md) |
| `03_publish-and-notify` | Mix vocal audio, upload to TikTok Studio & notify Telegram | [CONTEXT.md](workflows/03_publish-and-notify/CONTEXT.md) |

## Active Cron Triggers & Services

- `0 19,21,23 * * * cd <repo> && /usr/bin/flock -n /tmp/hadith.lock .venv/bin/python run_daily.py >> output/cron.log 2>&1` — daily post at 19:00 Cairo with 21:00/23:00 retries (capped to one upload attempt/day by `output/last_upload_date`).
- `*/15 * * * * cd <repo> && .venv/bin/python muse_styles.py ingest >> output/muse_styles.log 2>&1` — validates and previews style recipes proposed by Muse.
- `hadith-dashboard` systemd user service — local control UI (`web_ui.py`, port 1517).

## Factory vs. Product

- **Factory (stable, every run):** [CLAUDE.md](CLAUDE.md), [README.md](README.md), `config.py`, `styles/*.json`, `fonts/`, `assets/`, `data/bukhari.json`, `data/muslim.json`
- **Product (per run / mutable state):** `state.json`, `hadiths_reference.json`, `output/`, `styles/pending/`

Status is whatever exists on disk: inspect `output/last_upload_date`, `state.json`, `output/cron.log`, and `output/muse_styles.log`.
