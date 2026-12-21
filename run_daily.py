import argparse
import sys
import traceback
from datetime import date

import hadeethenc
from render import render_post
from telegram_notify import send_telegram
from tiktok_poster import build_caption, login, post_video, session_ok

from config import OUTPUT_DIR, SESSION_FILE


def main():
    parser = argparse.ArgumentParser(description="Post a daily hadith to TikTok")
    parser.add_argument("--login", action="store_true", help="log in to TikTok in a browser and save the session")
    parser.add_argument("--no-post", action="store_true", help="generate the video but do not post")
    args = parser.parse_args()

    if args.login:
        login()
        return

    if not SESSION_FILE.exists() and not args.no_post:
        msg = "No TikTok session found. Run: python run_daily.py --login"
        print(msg)
        if not args.no_post:
            send_telegram("TikTok post FAILED\nNo TikTok session saved on the server. Log in via the dashboard (Login to TikTok -> QR).")
        sys.exit(1)

    marker = OUTPUT_DIR / "last_upload_date"  # one upload attempt per day, so the cron's retries can never post twice
    today = date.today().isoformat()
    if not args.no_post and marker.exists() and marker.read_text() == today:
        print("Already uploaded (or tried to) today, nothing to do.")
        return

    hadith = None
    try:
        if not args.no_post and not session_ok():  # leaves today's attempt unused, so a later run can post
            raise RuntimeError("TikTok session expired. Log in on the dashboard: Login with QR.")
        hadith, sharh = hadeethenc.pick_today()  # graded صحيح, from al-Bukhari and/or Muslim, with its explanation
        if hadith is None:
            print("No unused hadiths left. Delete state.json to start over.")
            sys.exit(1)

        _image, video_path = render_post(hadith)
        print("Created:", video_path)
        caption = build_caption(hadith, sharh=sharh)
        print("Caption:", caption.replace("\n", " | "))

        if args.no_post:
            print("Skipping upload (--no-post).")
            return

        marker.write_text(today)
        post_url = post_video(
            video_path, caption, post_number=hadith.get("post_number", 1),
            sharh=sharh, hadith=hadith,
        )
    except Exception as exc:
        traceback.print_exc()
        ref = ""
        if hadith:  # never pick again here: a failed verification gives the pick back, and a new pick would consume another hadith
            ref = f"\nHadith {hadith['collection']} #{hadith.get('hadith_number')} (post {hadith.get('post_number', '?')})"
        send_telegram(f"TikTok post FAILED\n{str(exc)[:280]}{ref}")
        sys.exit(1)

    msg = f"{hadith['arabic']}\n\nPosted - Hadith {hadith.get('hadith_number')}"
    if post_url:
        msg += f"\n{post_url}"

    ok = send_telegram(msg)
    if not ok:
        print(
            "ALERT DELIVERY FAILED: post succeeded but the Telegram notification "
            "could not be delivered after retries. Check telegram.json.",
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
