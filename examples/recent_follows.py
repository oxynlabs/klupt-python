"""Who did @user recently follow?

    KLUPT_API_KEY=kd_test_... python examples/recent_follows.py natgeo

The following list comes back in Instagram's real newest-first order:
position 1 is the account they followed most recently.
"""

import sys

from klupt import Klupt, NotFoundError, PermissionDeniedError

username = sys.argv[1] if len(sys.argv) > 1 else "natgeo"
klupt = Klupt()  # reads KLUPT_API_KEY

try:
    page = klupt.following(username)
except PermissionDeniedError as e:
    sys.exit(f"@{username} is private." if e.code == "private_account" else str(e))
except NotFoundError:
    sys.exit(f"@{username} does not exist.")

print(f"@{username} most recently followed (order: {page.meta.get('order')}):")
for user in page.data[:20]:
    name = f" ({user['full_name']})" if user["full_name"] else ""
    print(f"{user['position']:>3}. @{user['username']}{name}")

cached = " (cached)" if page.meta["cached"] else ""
print(f"\nCost: {page.meta['credits_charged']} credits{cached}, {page.meta['credits_remaining']} left.")
