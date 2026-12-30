# klupt

[![PyPI](https://img.shields.io/pypi/v/klupt.svg)](https://pypi.org/project/klupt/)
[![Python](https://img.shields.io/pypi/pyversions/klupt.svg)](https://pypi.org/project/klupt/)
[![CI](https://github.com/oxynlabs/klupt-python/actions/workflows/ci.yml/badge.svg)](https://github.com/oxynlabs/klupt-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Official Python client for the Klupt API: Instagram followers and following lists in real newest-first order, plus profiles, posts, reels, stories and search.

- **Newest first:** `position` 1 is the most recent follow, on following and on followers you ask for with `strict_order=True`. Every list says its order in `meta["order"]`.
- **Sync and async:** `Klupt` and `AsyncKlupt`, built on `httpx`. Python 3.10+.
- **Typed:** `py.typed`, `TypedDict` items, fully annotated methods for every endpoint.
- **Batteries included:** iterators for pagination, retries with backoff that respect `Retry-After`, timeouts, typed exceptions, and what each call cost in `meta`.

The JavaScript/TypeScript client is [`klupt` on npm](https://github.com/oxynlabs/klupt-js).

## Install

```bash
pip install klupt
# or: uv add klupt / poetry add klupt
```

Get an API key at [api.klupt.io](https://api.klupt.io/signup) and set it as `KLUPT_API_KEY` on your server.

## Quickstart

```python
from klupt import Klupt

klupt = Klupt()  # reads the KLUPT_API_KEY environment variable
page = klupt.following("nasa")
print(page.data[0]["username"])  # the account @nasa followed most recently
```

## Who did @user recently follow?

`following()` returns the accounts a public profile follows in Instagram's real reverse-chronological order. The first page holds the newest ~200 follows.

```python
from klupt import Klupt

klupt = Klupt()
page = klupt.following("natgeo")

print(page.meta["order"])  # "newest_first"
for user in page.data[:10]:
    print(user["position"], user["username"], user["full_name"])
# 1 new_friend New Friend
# 2 coffee.place Coffee Place
# ...
```

For newest followers, ask for them with `strict_order=True`:

```python
newest_followers = klupt.followers("natgeo", strict_order=True).data  # 25 a page
```

Instagram does not share follow dates with anyone. To know *when* a follow happened, save the first page on a schedule and compare: see [`examples/new_followers_diff.py`](examples/new_followers_diff.py). An account missing from a single call is not an unfollow (a page can come back one row short); confirm over several calls before acting on it.

Without `strict_order=True`, a followers page comes in no set order and costs 1 credit. With it, a page that comes back newest first costs 3 credits, and a page in any other order still costs 1. It never causes an error, but newest first is not guaranteed on every call, so check `meta["order"]` on each page.

## Async

```python
import asyncio
from klupt import AsyncKlupt

async def main() -> None:
    async with AsyncKlupt() as klupt:
        page = await klupt.following("nasa")
        async for user in klupt.followers.iterate("nasa", limit=100):
            print(user["position"], user["username"])

asyncio.run(main())
```

## Pagination

Every list method returns one `Page` (`data`, `pagination`, `meta`, plus `next_cursor` and `has_more`). To walk the cursor, use `.iterate()` for items or `.pages()` for whole pages. Both fetch lazily, so breaking out of the loop stops further (billed) calls.

```python
# The 500 most recent follows (3 pages of ~200)
for user in klupt.following.iterate("nasa", limit=500):
    print(user["position"], user["username"])

# Page by page, at most 4 pages
for page in klupt.followers.pages("nasa", max_pages=4):
    print(len(page), page.meta["credits_charged"])

# Manual cursor
first = klupt.posts("nasa")
if first.next_cursor:
    second = klupt.posts("nasa", cursor=first.next_cursor)
```

Cursors are opaque and sealed: pass `next_cursor` back as-is, never build or edit one.

## Errors

Every failure raises a `KluptError` subclass with `status`, `code`, `message`, `request_id`, `details` and `retry_after`. Failed calls are never billed.

```python
from klupt import Klupt, KluptError, NotFoundError, PermissionDeniedError, InsufficientCreditsError, RateLimitError

klupt = Klupt()
try:
    klupt.following("someone")
except PermissionDeniedError as e:
    if e.code == "private_account":
        ...  # public accounts only
except NotFoundError:
    ...  # no such account
except InsufficientCreditsError:
    ...  # out of credits: buy more in the dashboard
except RateLimitError as e:
    ...  # still limited after the automatic retries; e.retry_after is in seconds
except KluptError as e:
    print(e.status, e.code, e.message, e.request_id)
```

| Exception | HTTP | Example codes |
|---|---|---|
| `InvalidRequestError` | 400 | `invalid_request`, `invalid_cursor` |
| `AuthenticationError` | 401 | `missing_api_key`, `invalid_api_key` |
| `InsufficientCreditsError` | 402 | `insufficient_credits` |
| `PermissionDeniedError` | 403 | `private_account`, `account_not_approved`, `ip_not_allowed` |
| `NotFoundError` | 404 | `user_not_found` |
| `RateLimitError` | 429 | `rate_limited`, `concurrency_limited`, `key_quota_exceeded` |
| `ServerError` | 5xx | `upstream_unavailable`, `service_busy`, `upstream_timeout` |
| `KluptConnectionError` | none | `connection_error` (network) |
| `KluptTimeoutError` | none | `timeout` |

Full list: [api.klupt.io/docs/errors](https://api.klupt.io/docs/errors).

## Retries and timeouts

`429`, `500`, `502`, `503`, `504`, network errors and timeouts are retried twice by default with exponential backoff and jitter. When the API sends `Retry-After`, the client waits that long (up to `max_retry_after`, 30 s by default). A monthly key cap (`key_quota_exceeded`) is not retried.

```python
import os

klupt = Klupt(
    api_key=os.environ["KLUPT_API_KEY"],  # default
    timeout=30.0,                         # seconds per attempt, default 60
    max_retries=3,                        # default 2
)
klupt.profile("nasa", timeout=10.0)       # per call
```

Bring your own `httpx.Client` / `httpx.AsyncClient` (proxies, custom transports) with `http_client=`.

## Credits, cache and meta

Every answer carries `meta`:

```python
page = klupt.following("nasa")
page.meta["credits_charged"]    # 2 (0 when cached)
page.meta["credits_remaining"]  # your balance
page.meta["cached"]             # True = served from cache, not billed
page.meta.get("lookup_credits") # present when 1 credit paid for looking up a username
page.meta.get("order")          # "newest_first" | "unspecified" (follow lists)
page.meta["request_id"]         # quote it to support
```

Tip: profiles and list rows include the numeric `id`. Store it and pass the id instead of the username to skip the username lookup credit. For an all-digit username write `"@12345"` or pass `by="username"`.

Check your balance without being billed with `klupt.account()`.

## Sandbox keys

Keys that start with `kd_test_` return realistic sample data in exactly the live schema and are not billed. Use them in development and CI. Special usernames test your error handling: `private_anything` (403), `ghost_anything` (404), `hidden_anything` (empty list with `meta["list_hidden"]`). Code written against a test key works unchanged with a `kd_live_` key.

## Keep your key on the server

The API key is a secret that spends your credits. Keep it in an environment variable or secret manager on your server, never in client-side code or the repository. If the API flags an unsafe integration (for example a live key sent from a browser), it adds `meta["warning"]`; the client surfaces it once as a `KluptWarning` (or through your `on_warning` callback). See [`examples/fastapi_app.py`](examples/fastapi_app.py) for a safe backend endpoint.

## All methods

| Method | Endpoint | Returns |
|---|---|---|
| `profile(user)` | `GET /v1/users/{user}` | `Response[Profile]` |
| `profile_by_username(username)` | `GET /v1/users/by-username/{username}` | `Response[Profile]` |
| `profile_by_id(user_id)` | `GET /v1/users/by-id/{id}` | `Response[Profile]` |
| `followers(user)` | `GET /v1/users/{user}/followers` | `Page[FollowItem]`, newest first with `strict_order=True` |
| `following(user)` | `GET /v1/users/{user}/following` | `Page[FollowItem]`, newest first |
| `posts(user)` | `GET /v1/users/{user}/posts` | `Page[Post]` |
| `reels(user, sort=)` | `GET /v1/users/{user}/reels` | `Page[Media]` |
| `tagged(user)` | `GET /v1/users/{user}/tagged` | `Page[Media]` |
| `reposts(user)` | `GET /v1/users/{user}/reposts` | `Page[Media]` |
| `stories(user)` | `GET /v1/users/{user}/stories` | `Page[Story]` |
| `highlights(user)` | `GET /v1/users/{user}/highlights` | `Page[Highlight]` |
| `account_details(user)` | `GET /v1/users/{user}/account-details` | `Response[AccountDetails]` |
| `related(user)` | `GET /v1/users/{user}/related` | `Page[User]` |
| `search_users(q)` | `GET /v1/search/users` | `Page[User]` |
| `search_hashtags(q)` | `GET /v1/search/hashtags` | `Page[Hashtag]` |
| `search_places(q=, lat=, lng=)` | `GET /v1/search/places` | `Page[Place]` |
| `search_audio(q)` | `GET /v1/search/audio` | `Page[Audio]` |
| `post(post)` | `GET /v1/posts/{post}` | `Response[Media]` |
| `post_stats(ids)` | `GET /v1/posts/stats` | `Response[List[MediaStats]]` (1 to 20 posts) |
| `post_comments(post, sort=)` | `GET /v1/posts/{post}/comments` | `Page[Comment]` |
| `post_likers(post)` | `GET /v1/posts/{post}/likers` | `Page[User]` |
| `comment_replies(comment_id, post=)` | `GET /v1/comments/{comment}/replies` | `Page[Comment]` |
| `comment_likers(comment_id)` | `GET /v1/comments/{comment}/likers` | `Page[User]` |
| `story(story_id)` | `GET /v1/stories/{story}` | `Response[Story]` |
| `highlight(highlight_id)` | `GET /v1/highlights/{highlight}` | `Page[Story]` |
| `hashtag(tag)` | `GET /v1/hashtags/{tag}` | `Response[Hashtag]` |
| `hashtag_posts(tag)` | `GET /v1/hashtags/{tag}/posts` | `Page[Media]` |
| `place(place_id)` | `GET /v1/places/{place}` | `Response[Place]` |
| `place_posts(place_id, sort=)` | `GET /v1/places/{place}/posts` | `Page[Media]` |
| `audio(audio_id)` | `GET /v1/audio/{audio}` | `Response[Audio]` |
| `audio_reels(audio_id)` | `GET /v1/audio/{audio}/reels` | `Page[Media]` |
| `audio_trending()` | `GET /v1/audio/trending` | `Page[Audio]` |
| `resolve(url)` | `GET /v1/resolve` | `Response[ResolveResult]` (not billed) |
| `account()` | `GET /v1/account` | `Response[Account]` (not billed) |
| `status()` | `GET /v1/status` | service status (no key) |
| `get(path, params)` | any `GET /v1/...` | raw JSON `dict` |

Every list method also has `.iterate()` and `.pages()`. `user` is a username (`"nasa"`, `"@nasa"`) or a numeric id (`"25025320"`). All data methods accept `fresh=True` to skip the cache (billed as a live call). Public accounts only.

## Pricing

From $2.00 per 1,000 credits, pay as you go: 1 credit per successful call, 2 for a following page of up to about 200 accounts, 3 for a followers page you ask for newest first and get newest first. Failed calls and cached answers are not billed, and every answer shows its cost in `meta["credits_charged"]`. See [api.klupt.io/pricing](https://api.klupt.io/pricing).

## MCP server for AI assistants

Prefer asking in plain words? The hosted Klupt MCP server gives Claude, Cursor, VS Code Copilot and other assistants the same endpoints with the same key: [api.klupt.io/docs/mcp](https://api.klupt.io/docs/mcp).

## Links

- Docs: [api.klupt.io/docs](https://api.klupt.io/docs)
- Newest-first order explained: [api.klupt.io/docs/newest-first-order](https://api.klupt.io/docs/newest-first-order)
- OpenAPI 3.1 spec: [api.klupt.io/openapi.json](https://api.klupt.io/openapi.json)
- All docs for LLMs: [api.klupt.io/llms-full.txt](https://api.klupt.io/llms-full.txt)
- Notes for coding agents: [AGENTS.md](AGENTS.md)
- Support: [api@klupt.io](mailto:api@klupt.io)

## License

MIT © Oxynlabs, LLC
