# 03_publish-and-notify - mix audio, upload to TikTok, alert

One job: verify the saved TikTok session, mix an Islamic vocal (ابتهال) audio track, upload the rendered video via TikTok Studio, confirm it live, and send a plain-text Telegram confirmation.

## Inputs
- Working (this run): `../../output/`
- Working (this run): `../../state.json`
- Reference (every run): `../../CLAUDE.md`
- Reference (every run): `../../config.py`
- Reference (every run): `../../run_daily.py`
- Reference (every run): `../../tiktok_poster.py`
- Reference (every run): `../../telegram_notify.py`

Do NOT load: `data/bukhari.json`, `data/muslim.json`, or `Khaam/`.

## Process
1. Confirm `tiktok_session.json` exists and passes `session_ok()` before writing `output/last_upload_date` (if expired, alert Telegram and leave today's slot unused so a later cron slot can post after QR login on `web_ui.py`).
2. Build the caption via `tiktok_poster.build_caption(hadith, sharh=sharh)` (sharh is embedded in the description; the separate comment cron is paused).
3. Run `.venv/bin/python run_daily.py` from the workspace root (cron runs at 19:00, 21:00, 23:00 Cairo under `flock -n /tmp/hadith.lock`). `post_video()` mixes an ابتهال track with ffmpeg, uploads through Playwright Chrome, sets the cover, fills the caption, and verifies the post on the profile.
4. Send plain-text confirmation (zero emojis) through `telegram_notify.send_telegram()`.

## Outputs
- Single-attempt daily guard -> `../../output/last_upload_date`
- Updated posted history & last sound/palette -> `../../state.json`
- Run log and any failure screenshots -> `../../output/cron.log` and `../../output/`

## Check
`tiktok_poster.post_video` verifies the uploaded video appears on the TikTok profile before returning a URL (never auto-retrying after an upload click; CAPTCHAs are never bypassed), and `run_daily.py` exits non-zero if either upload or Telegram delivery fails.
