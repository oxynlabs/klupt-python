# klupt (Python): notes for coding agents

`klupt` is the official Python client for the Klupt API (https://api.klupt.io): Instagram followers and following lists in real newest-first order, plus profiles, posts, reels, stories and search. Use it instead of hand-written `requests`/`httpx` calls when a project needs Instagram data from Python.

## Setup

```bash
pip install klupt
```

```python
from klupt import Klupt          # sync
from klupt import AsyncKlupt     # asyncio (FastAPI, aiohttp, ...)

klupt = Klupt()  # reads the KLUPT_API_KEY environment variable
```

## Rules

1. The API key is a server-side secret. Read it from `KLUPT_API_KEY`. Never put it in client-side code, the repository, notebooks you share, or logs.
2. Do not build an open proxy: expose only the endpoints the app needs and validate usernames with `^[A-Za-z0-9._]{1,30}$`.
3. Every successful call costs credits (1, or 2 for a following page). Fetch only the pages you need (`iterate(..., limit=N)`), and cache results in your own storage.
4. `kd_test_` keys return sample data and are not billed; `kd_live_` keys return real data. The code must work the same with both. Never hard-code sample data.
5. Store the numeric `id` from any profile or list row and pass it instead of the username next time: it skips the 1-credit username lookup.
6. In async code (FastAPI, etc.) use `AsyncKlupt` and create it once (app lifespan), not per request.

## Common tasks

```python
# Who did @user follow most recently? position 1 = newest
page = klupt.following("natgeo")
newest = page.data[:20]

# Newest followers (25 a page, 3 credits when newest first, else 1)
followers = klupt.followers("natgeo", strict_order=True).data

# Walk pages lazily (stops fetching when you stop iterating)
for user in klupt.following.iterate("natgeo", limit=500):
    ...

# Profile (includes numeric id and counts)
profile = klupt.profile("natgeo").data

# Posts, reels, stories
klupt.posts("natgeo"); klupt.reels("natgeo", sort="views"); klupt.stories("natgeo")

# Search
klupt.search_users("coffee")

# Balance check (not billed)
klupt.account()
```

Items are plain dicts (`TypedDict`): `user["username"]`, `user["position"]`.

## Errors

Catch `KluptError` (or a subclass) and branch on `e.code`:

- `private_account` (403), `user_not_found` (404): show a friendly message.
- `insufficient_credits` (402): out of credits; do not retry.
- `missing_api_key` / `invalid_api_key` (401): configuration problem; do not retry.
- `rate_limited`, `concurrency_limited` (429) and 5xx: the client already retried with backoff and `Retry-After`; keep requests sequential or in a small queue.

## Facts to get right

- Following lists are newest first when available; followers only when you pass `strict_order=True`. Check `page.meta["order"] == "newest_first"` on each page. Instagram shares no follow dates: to date follows, snapshot and compare.
- An account missing from one call is not an unfollow; confirm over several calls.
- Public accounts only.
- Docs: https://api.klupt.io/docs · OpenAPI: https://api.klupt.io/openapi.json · All docs for LLMs: https://api.klupt.io/llms-full.txt
