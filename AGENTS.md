# Hadith Bot (social-media)

Automated daily Sahih hadith video pipeline posting to TikTok, with approved background styles and a local web dashboard (`web_ui.py`, port 1517).

> Read [CLAUDE.md](CLAUDE.md) before pushing: this repo is **PUBLIC** (never add licensed `Khaam/` files, `.env`, `telegram.json`, or `tiktok_session.json`; use `python3 scripts/push.py`).

## Where things live

| Path | What it holds |
|---|---|
| [CONTEXT.md](CONTEXT.md) | Pipeline map, active cron schedules, and factory vs. product split |
| `workflows/` | Stage contracts in execution order (`01_` .. `03_`) |
| `styles/` | Factory: approved background style recipes (`*.json`) and `pending/` previews |
| `fonts/`, `assets/`, `data/` | Factory: card fonts, visual assets, and sunnah.com reference corpora |
| `output/`, `state.json`, `hadiths_reference.json` | Product: daily renders, upload marker, logs, and posting history |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| picking or verifying today's hadith | [01_pick-and-verify](workflows/01_pick-and-verify/CONTEXT.md) | authenticity + glyph check |
| rendering card/video or ingesting Muse styles | [02_render](workflows/02_render/CONTEXT.md) | rendered MP4 or pending preview |
| uploading to TikTok or debugging session/alerts | [03_publish-and-notify](workflows/03_publish-and-notify/CONTEXT.md) | live post URL + Telegram receipt |
| checking status | inspect `output/last_upload_date`, `state.json`, `output/cron.log` | report what exists |

## The one rule

Never alter authenticated hadith text or post a narration that failed verification, font glyph coverage, or session validation.
