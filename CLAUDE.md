# hadith-bot

## Push finished work automatically

The owner asked for this on 2026-12-24. When a change is finished, commit and push it without asking:

    python3 scripts/push.py -m "fix: what changed" file1 file2 ...

- Name only the files you changed for this task. If a file also holds edits that are not yours, stop and ask.
- The script runs the tests and refuses private, licensed or very large files. If it refuses, do not work around it
  (no plain `git push`, no `--force`): fix the cause, or tell the owner.
- Read your own diff first. The script knows keys and file names, not personal details.
- Never push half-finished work, and never on a timer.
- Tell the owner in one line what was pushed.
- This repository is PUBLIC: anything pushed can be read by anybody. Never add the `Khaam/` files, they are licensed.
