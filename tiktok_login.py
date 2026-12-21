"""Log in to TikTok by hand in a normal Chrome window, then save that login for the bot.

Run it inside a desktop (Remote Desktop) session. Log in, then close the Chrome window.
"""
import subprocess

from playwright.sync_api import sync_playwright

from config import BASE_DIR, SESSION_FILE
from telegram_notify import send_telegram
from tiktok_poster import session_ok

PROFILE = BASE_DIR / ".tiktok-login-profile"


def save_session():
    """Copy the cookies of the closed login window into the bot's session file. False when not logged in."""
    with sync_playwright() as pw:
        context = pw.chromium.launch_persistent_context(str(PROFILE), channel="chrome", headless=True)
        try:
            if not any(c["name"] == "sessionid" and "tiktok" in c["domain"] for c in context.cookies()):
                return False
            context.storage_state(path=str(SESSION_FILE))
            SESSION_FILE.chmod(0o600)
            return True
        finally:
            context.close()


def main():
    PROFILE.mkdir(mode=0o700, exist_ok=True)
    print("Log in to TikTok in the window that opens, then CLOSE that window.")
    # Plain Chrome, not driven by automation. password-store=basic lets save_session() read the cookies.
    subprocess.run(["google-chrome", f"--user-data-dir={PROFILE}", "--password-store=basic",
                    "--no-first-run", "--no-default-browser-check", "https://www.tiktok.com/login"])
    if not save_session():
        message = "TikTok login not saved: the window was closed before you were logged in. Open TikTok login again."
    elif session_ok():
        message = "TikTok login saved. The bot can post automatically again."
    else:
        message = "TikTok login saved, but TikTok still refuses it from the bot's browser. Tell Claude."
    print(message)
    send_telegram(message)
    input("Press Enter to close. ")


if __name__ == "__main__":
    main()
