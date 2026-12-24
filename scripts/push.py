#!/usr/bin/env python3
"""Commit and push only the files you name, after the tests pass and nothing private is in them.

    python3 scripts/push.py -m "fix: what changed" file1 file2 ...

Any failed check stops it before the commit. A deleted file may be named too.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIG = 5_000_000
# licensed or private by name, whatever .gitignore says
PRIVATE_FILE = re.compile(r"(^|/)(khaam[^/]*/|\.env($|\.(?!example$))|[^/]*session[^/]*\.json$|[^/]*(telegram_state|telegram|cookies?)\.json$|\.tiktok-login-profile/)"
                          r"|\.(zip|pem|key|p12|db|sqlite)$", re.I)
SECRET = re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}|\bsk-[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}|\bAKIA[A-Z0-9]{16}\b"
                    r"|\bAIza[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY")


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode:
        stop(f"git {args[0]}: {r.stderr.strip()[:400]}")
    return r.stdout


def stop(why):
    sys.exit(f"NOT PUSHED: {why}")


def own_secrets():
    """The long values in .env. They are only compared, never printed."""
    env = ROOT / ".env"
    lines = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
    pairs = [line.split("=", 1) for line in lines if "=" in line and not line.lstrip().startswith("#")]
    return [v.strip().strip("\"'") for k, v in pairs if re.search(r"KEY|TOKEN|SECRET|PASS|SESSION|COOKIE", k, re.I) and len(v.strip()) >= 12]


def private(paths):
    """Why these files must not leave this computer, or None."""
    known = own_secrets()
    for name in paths:
        if PRIVATE_FILE.search(name):
            return f"{name} is private or licensed"
        path = ROOT / name
        if path.is_symlink() or not path.exists():
            continue
        if path.stat().st_size > BIG:
            return f"{name} is larger than 5 MB"
        text = path.read_bytes().decode("utf-8", "replace")
        if SECRET.search(text) or any(v in text for v in known):
            return f"{name} seems to contain a password or key"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-m", "--message", required=True)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    names = [str((Path.cwd() / f).absolute().relative_to(ROOT)) for f in a.files]
    for name in names:
        if (ROOT / name).is_dir():
            stop(f"{name} is a folder; name each file")
    branch = git("branch", "--show-current").strip()
    main_branch = git("rev-parse", "--abbrev-ref", "origin/HEAD", check=False).strip().removeprefix("origin/")
    if branch not in {main_branch, "main", "master"}:
        stop(f"this is the branch {branch!r}, not the main one")
    git("fetch", "-q", "origin", branch)
    if git("rev-list", f"HEAD..origin/{branch}").strip():
        stop("GitHub has newer commits; bring them in first")
    if git("rev-list", f"origin/{branch}..HEAD").strip():
        stop("there are older commits here that were never pushed; look at them first")
    why = private(names)
    if why:
        stop(why)
    tests = subprocess.run([str(ROOT / ".venv/bin/python"), "-m", "pytest", "-q", "tests"], cwd=ROOT, capture_output=True, text=True)
    if tests.returncode:
        stop("the tests failed\n" + tests.stdout[-1500:])
    git("add", "--", *names)
    git("commit", "-q", "-m", a.message, "--only", "--", *names)
    git("push", "-q", "origin", branch)
    print(tests.stdout.strip().splitlines()[-1])
    print("pushed", git("log", "-1", "--format=%h %s").strip())
    left = git("status", "--short").strip()
    if left:
        print("not included, still unsaved:\n" + left)


if __name__ == "__main__":
    main()
