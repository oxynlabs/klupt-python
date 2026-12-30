"""New followers since the last run.

    KLUPT_API_KEY=kd_test_... python examples/new_followers_diff.py nasa

Instagram does not share follow dates, so we save the newest followers to a file
and compare on the next run (run it on a schedule, e.g. hourly with cron).
We ask for newest first, so the first pages hold every new follower (3 credits a page).
"""

import json
import pathlib
import sys

from klupt import Klupt

username = sys.argv[1] if len(sys.argv) > 1 else "nasa"
snapshot = pathlib.Path(f"{username}-followers.json")
klupt = Klupt()

# The newest 100 followers (4 pages of 25). Raise the limit for busy accounts.
latest = []
for page in klupt.followers.pages(username, strict_order=True, max_pages=4):
    if page.meta.get("order") != "newest_first":
        sys.exit("This list did not come back newest first. Nothing saved: run again later.")
    latest += [u["username"] for u in page.data]

if snapshot.exists():
    known = set(json.loads(snapshot.read_text()))
    added = [u for u in latest if u not in known]
    if added:
        print(f"New followers of @{username}:")
        for u in added:
            print(f"  @{u}")
    else:
        print("No new followers.")
else:
    print(f"Saved the newest {len(latest)} followers of @{username}. Run again later to see who is new.")

# Note: an account missing from one call is NOT an unfollow (a page can be one row short).
snapshot.write_text(json.dumps(latest))
