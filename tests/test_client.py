from __future__ import annotations

import json
import warnings
from typing import Any, Dict, List, Optional

import httpx
import pytest
import respx

import klupt._base as base
from klupt import (
    AsyncKlupt,
    AuthenticationError,
    InsufficientCreditsError,
    Klupt,
    KluptConnectionError,
    KluptTimeoutError,
    KluptWarning,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
)

BASE = "https://api.klupt.io/v1"


def meta(**extra: Any) -> Dict[str, Any]:
    m: Dict[str, Any] = {
        "request_id": "req_test",
        "cached": False,
        "cache_age_seconds": 0,
        "credits_charged": 1,
        "credits_remaining": 999,
    }
    m.update(extra)
    return m


def row(position: int) -> Dict[str, Any]:
    return {
        "position": position,
        "id": str(1000 + position),
        "username": f"user_{position}",
        "full_name": f"User {position}",
        "is_private": False,
        "is_verified": False,
        "profile_pic_url": "https://example.com/p.jpg",
    }


def page(start: int, count: int, next_cursor: Optional[str]) -> Dict[str, Any]:
    return {
        "data": [row(start + i) for i in range(count)],
        "pagination": {"next_cursor": next_cursor, "has_more": next_cursor is not None, "page_size": count},
        "meta": meta(order="newest_first", credits_charged=2),
    }


def error_body(code: str, message: str = "msg") -> Dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "request_id": "req_err",
            "docs": "https://api.klupt.io/docs/errors",
        },
        "meta": {"request_id": "req_err", "credits_charged": 0},
    }


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> List[float]:
    """Record retry waits instead of sleeping."""
    waits: List[float] = []

    async def fake_async_sleep(s: float) -> None:
        waits.append(s)

    monkeypatch.setattr(base.time, "sleep", lambda s: waits.append(s))
    monkeypatch.setattr(base.asyncio, "sleep", fake_async_sleep)
    monkeypatch.delenv("KLUPT_API_KEY", raising=False)
    monkeypatch.delenv("KLUPT_BASE_URL", raising=False)
    return waits


# ------------------------------------------------------------------ requests


@respx.mock
def test_sends_key_and_builds_url() -> None:
    route = respx.get(f"{BASE}/users/nasa/following").mock(return_value=httpx.Response(200, json=page(1, 2, None)))
    k = Klupt(api_key="kd_test_abc")
    res = k.following("nasa", strict_order=True, by="username")

    req = route.calls.last.request
    assert req.url.params["strict_order"] == "true"
    assert req.url.params["by"] == "username"
    assert req.headers["x-api-key"] == "kd_test_abc"
    assert req.headers["user-agent"].startswith("klupt-python/")
    assert res.data[0]["position"] == 1
    assert res.meta["order"] == "newest_first"
    assert res.meta["credits_charged"] == 2
    assert len(res) == 2
    assert res.next_cursor is None and res.has_more is False


@respx.mock
def test_reads_env_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KLUPT_API_KEY", "kd_test_env")
    route = respx.get(f"{BASE}/account").mock(return_value=httpx.Response(200, json={"data": {}, "meta": meta()}))
    Klupt().account()
    assert route.calls.last.request.headers["x-api-key"] == "kd_test_env"


@respx.mock
def test_missing_key_raises_before_any_call() -> None:
    route = respx.get(f"{BASE}/users/nasa").mock(return_value=httpx.Response(200, json={}))
    with pytest.raises(AuthenticationError) as exc:
        Klupt().profile("nasa")
    assert exc.value.code == "missing_api_key"
    assert not route.called


@respx.mock
def test_status_needs_no_key() -> None:
    route = respx.get(f"{BASE}/status").mock(return_value=httpx.Response(200, json={"data": {"status": "ok"}}))
    res = Klupt().status()
    assert res.data["status"] == "ok"
    assert "x-api-key" not in route.calls.last.request.headers


@respx.mock
def test_every_endpoint_path() -> None:
    respx.get(url__startswith=BASE).mock(
        return_value=httpx.Response(
            200, json={"data": [], "pagination": {"next_cursor": None, "has_more": False}, "meta": meta()}
        )
    )
    k = Klupt(api_key="kd_test_x")
    k.profile("@12345")
    k.profile_by_username("nasa")
    k.profile_by_id("25025320", fresh=True)
    k.followers("25025320", cursor="abcdefghijklmnopq")
    k.posts("nasa")
    k.reels("nasa", sort="views")
    k.tagged("nasa")
    k.reposts("nasa")
    k.stories("nasa")
    k.highlights("nasa")
    k.account_details("nasa")
    k.related("nasa")
    k.search_users("nasa")
    k.search_hashtags("space")
    k.search_places(lat=1.5, lng=2.5)
    k.search_audio("song")
    k.post("https://www.instagram.com/p/C0abc123/")
    k.post_stats(["a1", "b2"])
    k.post_comments("C0abc123", sort="newest")
    k.post_likers("C0abc123")
    k.comment_replies("111", post="C0abc123")
    k.comment_likers("111")
    k.story("222")
    k.highlight("333")
    k.hashtag("#space")
    k.hashtag_posts("space")
    k.place("444")
    k.place_posts("444", sort="recent")
    k.audio("555")
    k.audio_reels("555")
    k.audio_trending()
    k.resolve("https://instagram.com/nasa")
    k.account()
    k.status()

    paths = [str(c.request.url).replace(BASE, "") for c in respx.calls]
    assert paths == [
        "/users/%4012345",
        "/users/by-username/nasa",
        "/users/by-id/25025320?fresh=true",
        "/users/25025320/followers?cursor=abcdefghijklmnopq",
        "/users/nasa/posts",
        "/users/nasa/reels?sort=views",
        "/users/nasa/tagged",
        "/users/nasa/reposts",
        "/users/nasa/stories",
        "/users/nasa/highlights",
        "/users/nasa/account-details",
        "/users/nasa/related",
        "/search/users?q=nasa",
        "/search/hashtags?q=space",
        "/search/places?lat=1.5&lng=2.5",
        "/search/audio?q=song",
        "/posts/https%3A%2F%2Fwww.instagram.com%2Fp%2FC0abc123%2F",
        "/posts/stats?ids=a1%2Cb2",
        "/posts/C0abc123/comments?sort=newest",
        "/posts/C0abc123/likers",
        "/comments/111/replies?post=C0abc123",
        "/comments/111/likers",
        "/stories/222",
        "/highlights/333",
        "/hashtags/%23space",
        "/hashtags/space/posts",
        "/places/444",
        "/places/444/posts?sort=recent",
        "/audio/555",
        "/audio/555/reels",
        "/audio/trending",
        "/resolve?url=https%3A%2F%2Finstagram.com%2Fnasa",
        "/account",
        "/status",
    ]


@respx.mock
def test_custom_base_url() -> None:
    route = respx.get("http://localhost:8080/v1/account").mock(
        return_value=httpx.Response(200, json={"data": {}, "meta": meta()})
    )
    Klupt(api_key="kd_test_x", base_url="http://localhost:8080/v1/").account()
    assert route.called


# ------------------------------------------------------------------ pagination


@respx.mock
def test_iterate_follows_cursor_and_stops_at_limit() -> None:
    route = respx.get(f"{BASE}/users/nasa/following").mock(
        side_effect=[
            httpx.Response(200, json=page(1, 200, "cursor_page_2_xxxxxxx")),
            httpx.Response(200, json=page(201, 200, "cursor_page_3_xxxxxxx")),
            httpx.Response(200, json=page(401, 200, "cursor_page_4_xxxxxxx")),
        ]
    )
    k = Klupt(api_key="kd_test_x")
    users = list(k.following.iterate("nasa", limit=250))
    assert len(users) == 250
    assert users[-1]["position"] == 250
    assert route.call_count == 2
    assert route.calls[1].request.url.params["cursor"] == "cursor_page_2_xxxxxxx"


@respx.mock
def test_iterate_ends_on_null_cursor() -> None:
    respx.get(f"{BASE}/users/nasa/followers").mock(
        side_effect=[
            httpx.Response(200, json=page(1, 25, "c2_xxxxxxxxxxxxxxxx")),
            httpx.Response(200, json=page(26, 10, None)),
        ]
    )
    names = [u["username"] for u in Klupt(api_key="kd_test_x").followers.iterate("nasa")]
    assert len(names) == 35


@respx.mock
def test_pages_respects_max_pages() -> None:
    route = respx.get(f"{BASE}/users/nasa/posts").mock(
        return_value=httpx.Response(200, json=page(1, 12, "c2_xxxxxxxxxxxxxxxx"))
    )
    pages = list(Klupt(api_key="kd_test_x").posts.pages("nasa", max_pages=2))
    assert len(pages) == 2
    assert route.call_count == 2


@respx.mock
def test_keyless_list_iterates() -> None:
    respx.get(f"{BASE}/audio/trending").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [{"id": "1"}, {"id": "2"}],
                "pagination": {"next_cursor": None, "has_more": False},
                "meta": meta(),
            },
        )
    )
    assert [a["id"] for a in Klupt(api_key="kd_test_x").audio_trending.iterate()] == ["1", "2"]


# ------------------------------------------------------------------ errors


@pytest.mark.parametrize(
    "status,code,cls",
    [
        (401, "invalid_api_key", AuthenticationError),
        (402, "insufficient_credits", InsufficientCreditsError),
        (403, "private_account", PermissionDeniedError),
        (404, "user_not_found", NotFoundError),
    ],
)
@respx.mock
def test_maps_errors_without_retry(status: int, code: str, cls: type) -> None:
    route = respx.get(f"{BASE}/users/nasa").mock(return_value=httpx.Response(status, json=error_body(code, "nope")))
    with pytest.raises(cls) as exc:
        Klupt(api_key="kd_live_x").profile("nasa")
    err = exc.value
    assert err.status == status
    assert err.code == code
    assert err.message == "nope"
    assert err.request_id == "req_err"
    assert route.call_count == 1


@respx.mock
def test_retries_429_after_retry_after(no_sleep: List[float]) -> None:
    route = respx.get(f"{BASE}/users/nasa").mock(
        side_effect=[
            httpx.Response(429, json=error_body("rate_limited"), headers={"Retry-After": "2"}),
            httpx.Response(200, json={"data": {"id": "1"}, "meta": meta()}),
        ]
    )
    res = Klupt(api_key="kd_live_x").profile("nasa")
    assert res.data == {"id": "1"}
    assert route.call_count == 2
    assert 2.0 <= no_sleep[0] <= 2.25


@respx.mock
def test_retries_5xx_then_gives_up(no_sleep: List[float]) -> None:
    route = respx.get(f"{BASE}/users/nasa/following").mock(
        side_effect=[
            httpx.Response(502, json=error_body("upstream_unavailable")),
            httpx.Response(503, json=error_body("service_busy")),
            httpx.Response(503, json=error_body("service_busy")),
        ]
    )
    with pytest.raises(ServerError) as exc:
        Klupt(api_key="kd_live_x", max_retries=2).following("nasa")
    assert exc.value.code == "service_busy"
    assert route.call_count == 3
    assert len(no_sleep) == 2


@respx.mock
def test_no_retry_on_monthly_cap() -> None:
    route = respx.get(f"{BASE}/users/nasa").mock(
        return_value=httpx.Response(429, json=error_body("key_quota_exceeded"))
    )
    with pytest.raises(RateLimitError):
        Klupt(api_key="kd_live_x").profile("nasa")
    assert route.call_count == 1


@respx.mock
def test_no_retry_when_retry_after_too_long() -> None:
    route = respx.get(f"{BASE}/users/nasa").mock(
        return_value=httpx.Response(429, json=error_body("rate_limited"), headers={"Retry-After": "120"})
    )
    with pytest.raises(RateLimitError) as exc:
        Klupt(api_key="kd_live_x").profile("nasa")
    assert exc.value.retry_after == 120
    assert route.call_count == 1


@respx.mock
def test_connection_error_after_retries() -> None:
    route = respx.get(f"{BASE}/users/nasa").mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(KluptConnectionError) as exc:
        Klupt(api_key="kd_live_x", max_retries=1).profile("nasa")
    assert exc.value.code == "connection_error"
    assert route.call_count == 2


@respx.mock
def test_timeout_error() -> None:
    respx.get(f"{BASE}/users/nasa").mock(side_effect=httpx.ReadTimeout("slow"))
    with pytest.raises(KluptTimeoutError) as exc:
        Klupt(api_key="kd_live_x", max_retries=0).profile("nasa")
    assert exc.value.code == "timeout"


@respx.mock
def test_meta_warning_is_surfaced_once() -> None:
    respx.get(f"{BASE}/users/nasa").mock(
        return_value=httpx.Response(200, json={"data": {}, "meta": meta(warning="live key from a browser")})
    )
    seen: List[str] = []
    k = Klupt(api_key="kd_live_x", on_warning=seen.append)
    k.profile("nasa")
    k.profile("nasa")
    assert seen == ["live key from a browser"]

    k2 = Klupt(api_key="kd_live_x")
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        k2.profile("nasa")
    assert any(issubclass(x.category, KluptWarning) for x in w)


@respx.mock
def test_context_manager_closes() -> None:
    respx.get(f"{BASE}/account").mock(return_value=httpx.Response(200, json={"data": {}, "meta": meta()}))
    with Klupt(api_key="kd_test_x") as k:
        k.account()
    assert k._client.is_closed


def test_raw_get_with_injected_http_client() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"path": request.url.path}, "meta": meta()})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    body = Klupt(api_key="kd_test_x", http_client=http).get("/users/nasa/new-route", {"x": 1})
    assert json.loads(json.dumps(body))["data"]["path"] == "/v1/users/nasa/new-route"


# ------------------------------------------------------------------ async


@respx.mock
async def test_async_page_and_iterate() -> None:
    route = respx.get(f"{BASE}/users/nasa/followers").mock(
        side_effect=[
            httpx.Response(200, json=page(1, 25, "c2_xxxxxxxxxxxxxxxx")),
            httpx.Response(200, json=page(26, 25, "c3_xxxxxxxxxxxxxxxx")),
            httpx.Response(200, json=page(51, 25, None)),
        ]
    )
    async with AsyncKlupt(api_key="kd_test_x") as k:
        users = [u async for u in k.followers.iterate("nasa", limit=30)]
    assert len(users) == 30
    assert users[29]["position"] == 30
    assert route.call_count == 2


@respx.mock
async def test_async_single_and_errors(no_sleep: List[float]) -> None:
    respx.get(f"{BASE}/users/nasa").mock(
        side_effect=[
            httpx.Response(503, json=error_body("service_busy")),
            httpx.Response(200, json={"data": {"id": "1", "username": "nasa"}, "meta": meta()}),
        ]
    )
    respx.get(f"{BASE}/users/ghost_x").mock(return_value=httpx.Response(404, json=error_body("user_not_found")))
    async with AsyncKlupt(api_key="kd_test_x") as k:
        res = await k.profile("nasa")
        assert res.data["username"] == "nasa"
        assert len(no_sleep) == 1
        with pytest.raises(NotFoundError):
            await k.profile("ghost_x")


@respx.mock
async def test_async_pages_and_keyless() -> None:
    respx.get(f"{BASE}/search/places").mock(
        return_value=httpx.Response(
            200, json={"data": [{"id": "p1"}], "pagination": {"next_cursor": None, "has_more": False}, "meta": meta()}
        )
    )
    async with AsyncKlupt(api_key="kd_test_x") as k:
        pages = [p async for p in k.search_places.pages(q="cafe")]
    assert len(pages) == 1
    assert pages[0].data[0]["id"] == "p1"
