# Changelog

All notable changes to this package are documented here. This project follows [Semantic Versioning](https://semver.org/).

## 0.1.0 (2026-12-01)

First release.

- `Klupt` (sync) and `AsyncKlupt` (async) clients for every Klupt API v1 endpoint: profiles, newest-first followers and following, posts, reels, tagged, reposts, stories, highlights, account details, related accounts, search (users, hashtags, places, audio), posts and post stats, comments and replies, likers, hashtags, places, audio, URL resolve, account and status.
- `.iterate()` and `.pages()` on every list method (lazy iterators that follow `next_cursor`, with `limit` and `max_pages`).
- Typed exceptions (`KluptError` and subclasses) with `status`, `code`, `request_id`, `retry_after`.
- Retries with exponential backoff and jitter on 429/5xx/network errors, honouring `Retry-After`.
- Per-client and per-call `timeout`; bring your own `httpx` client.
- `meta.warning` surfaced as `KluptWarning` (or `on_warning`).
- `py.typed`, `TypedDict` response items.
