"""Generate src/klupt/_client.py (Klupt + AsyncKlupt) from the endpoint table below.

The table mirrors the Klupt API v1 routes in https://api.klupt.io/openapi.json.
When the API adds a route, add a row here and run:

    python scripts/generate.py && ruff format src
"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

OUT = pathlib.Path(__file__).resolve().parent.parent / "src" / "klupt" / "_client.py"


@dataclass
class P:
    """An extra keyword parameter: python name, annotation, default (None = optional), query name."""

    name: str
    annotation: str
    doc: str
    required: bool = False
    query: Optional[str] = None

    @property
    def qname(self) -> str:
        return self.query or self.name


BY = P("by", "Optional[UserBy]", '"username" or "id": say what ``user`` is instead of guessing from the digits.')
STRICT = P(
    "strict_order",
    "Optional[bool]",
    "True: ask for newest-first order. Never causes an error: check ``meta['order']`` on each page.",
)
REELS_SORT = P("sort", "Optional[ReelsSort]", '"recent" (default) or "views".')
COMMENTS_SORT = P("sort", "Optional[CommentsSort]", '"top" (default) or "newest".')
PLACE_SORT = P("sort", "Optional[PlacePostsSort]", '"top" (default) or "recent".')
POST_REQ = P("post", "str", "The post the comment belongs to (shortcode or id).", required=True)
Q_OPT = P("q", "Optional[str]", "Place name to search for.")
LAT = P("lat", "Optional[float]", "Latitude (with ``lng``: places near a point).")
LNG = P("lng", "Optional[float]", "Longitude.")


@dataclass
class E:
    name: str
    path: str  # with {key} placeholder for the positional argument
    key: Optional[str]  # positional argument name; None = no positional argument
    item: str
    doc: str
    extra: List[P] = field(default_factory=list)
    key_in_query: bool = False  # search: the positional argument is the ?q= value
    key_doc: str = ""


USER_DOC = 'Username ("nasa", "@nasa") or numeric user id ("25025320"). Ids are cheaper: a username we have to look up costs 1 extra credit.'
POST_DOC = "Post shortcode, numeric post id, or an instagram.com/p|reel URL."

SINGLES: List[E] = [
    E(
        "profile",
        "/users/{user}",
        "user",
        "Profile",
        "Profile by username or numeric id (1 credit).",
        [BY],
        key_doc=USER_DOC,
    ),
    E(
        "profile_by_username",
        "/users/by-username/{username}",
        "username",
        "Profile",
        "Profile by username (1 credit). Includes the numeric ``id``: store it and send ids from then on.",
        key_doc="Instagram username, with or without @.",
    ),
    E(
        "profile_by_id",
        "/users/by-id/{user_id}",
        "user_id",
        "Profile",
        "Profile by numeric user id (1 credit).",
        key_doc="Numeric Instagram user id.",
    ),
    E(
        "account_details",
        "/users/{user}/account-details",
        "user",
        "AccountDetails",
        "When the account joined, its country and how many times it changed username (1 credit).",
        [BY],
        key_doc=USER_DOC,
    ),
    E(
        "post",
        "/posts/{post}",
        "post",
        "Media",
        "One post or reel by shortcode, numeric id or instagram.com URL (1 credit).",
        key_doc=POST_DOC,
    ),
    E(
        "story",
        "/stories/{story_id}",
        "story_id",
        "Story",
        "One story by numeric id (1 credit).",
        key_doc="Numeric story id.",
    ),
    E(
        "hashtag",
        "/hashtags/{tag}",
        "tag",
        "Hashtag",
        "A hashtag and its post count (1 credit).",
        key_doc="Hashtag, with or without #.",
    ),
    E(
        "place",
        "/places/{place_id}",
        "place_id",
        "Place",
        "A place: name, category, address, contact (1 credit).",
        key_doc="Numeric place (location) id.",
    ),
    E(
        "audio",
        "/audio/{audio_id}",
        "audio_id",
        "Audio",
        "A song or original audio (1 credit).",
        key_doc="Numeric audio id.",
    ),
]

LISTS: List[E] = [
    E(
        "followers",
        "/users/{user}/followers",
        "user",
        "FollowItem",
        "Followers, up to 25 a page, 1 credit a page. Pass ``strict_order=True`` to ask for newest first (``position`` 1 is the most recent follower): a page that comes back newest first costs 3 credits. ``meta['order']`` says which order it is in.",
        [BY, STRICT],
        key_doc=USER_DOC,
    ),
    E(
        "following",
        "/users/{user}/following",
        "user",
        "FollowItem",
        "Following, newest first: ``position`` 1 is the account followed most recently. About 200 a page, 2 credits a page (not billed from cache).",
        [BY, STRICT],
        key_doc=USER_DOC,
    ),
    E(
        "posts",
        "/users/{user}/posts",
        "user",
        "Post",
        "Recent posts, newest first. About 12 a page, 1 credit a page.",
        [BY],
        key_doc=USER_DOC,
    ),
    E(
        "reels",
        "/users/{user}/reels",
        "user",
        "Media",
        "Reels of an account, newest first (or ``sort='views'``). About 12 a page.",
        [BY, REELS_SORT],
        key_doc=USER_DOC,
    ),
    E("tagged", "/users/{user}/tagged", "user", "Media", "Posts the account is tagged in.", [BY], key_doc=USER_DOC),
    E("reposts", "/users/{user}/reposts", "user", "Media", "Posts the account reposted.", [BY], key_doc=USER_DOC),
    E("stories", "/users/{user}/stories", "user", "Story", "Live stories (last 24 hours).", [BY], key_doc=USER_DOC),
    E(
        "highlights",
        "/users/{user}/highlights",
        "user",
        "Highlight",
        "Story highlights of an account. Use ``highlight(id)`` for the stories inside one.",
        [BY],
        key_doc=USER_DOC,
    ),
    E(
        "related",
        "/users/{user}/related",
        "user",
        "User",
        "Accounts similar to this one. Up to about 80.",
        [BY],
        key_doc=USER_DOC,
    ),
    E(
        "search_users",
        "/search/users",
        "q",
        "User",
        "Search accounts by name. Up to about 40 results in total.",
        key_in_query=True,
        key_doc="What to search for (1 to 64 characters).",
    ),
    E(
        "search_hashtags",
        "/search/hashtags",
        "q",
        "Hashtag",
        "Find hashtags.",
        key_in_query=True,
        key_doc="What to search for.",
    ),
    E(
        "search_audio",
        "/search/audio",
        "q",
        "Audio",
        "Find songs and original audio.",
        key_in_query=True,
        key_doc="What to search for.",
    ),
    E(
        "search_places",
        "/search/places",
        None,
        "Place",
        "Find places by name (``q``) or near a point (``lat`` + ``lng``).",
        [Q_OPT, LAT, LNG],
    ),
    E(
        "post_comments",
        "/posts/{post}/comments",
        "post",
        "Comment",
        "Comments on a post. About 15 a page.",
        [COMMENTS_SORT],
        key_doc=POST_DOC,
    ),
    E(
        "post_likers",
        "/posts/{post}/likers",
        "post",
        "User",
        "Accounts that liked a post. About 100 a page.",
        key_doc=POST_DOC,
    ),
    E(
        "comment_replies",
        "/comments/{comment_id}/replies",
        "comment_id",
        "Comment",
        "Replies to a comment. ``post`` (the post it belongs to) is required.",
        [POST_REQ],
        key_doc="Numeric comment id.",
    ),
    E(
        "comment_likers",
        "/comments/{comment_id}/likers",
        "comment_id",
        "User",
        "Accounts that liked a comment.",
        key_doc="Numeric comment id.",
    ),
    E(
        "highlight",
        "/highlights/{highlight_id}",
        "highlight_id",
        "Story",
        "The stories inside a highlight.",
        key_doc="Numeric highlight id.",
    ),
    E(
        "hashtag_posts",
        "/hashtags/{tag}/posts",
        "tag",
        "Media",
        "Top posts for a hashtag.",
        key_doc="Hashtag, with or without #.",
    ),
    E(
        "place_posts",
        "/places/{place_id}/posts",
        "place_id",
        "Media",
        "Top or recent posts tagged at a place.",
        [PLACE_SORT],
        key_doc="Numeric place (location) id.",
    ),
    E(
        "audio_reels",
        "/audio/{audio_id}/reels",
        "audio_id",
        "Media",
        "Reels that use an audio.",
        key_doc="Numeric audio id.",
    ),
    E("audio_trending", "/audio/trending", None, "Audio", "Trending audio on Reels."),
]


def camel(name: str) -> str:
    return "".join(p.capitalize() for p in name.split("_"))


def path_expr(e: E) -> str:
    if e.key and not e.key_in_query and "{" in e.path:
        return 'f"' + e.path.replace("{" + e.key + "}", "{seg(" + e.key + ")}") + '"'
    return '"' + e.path + '"'


def params_expr(e: E, list_: bool) -> str:
    items: List[Tuple[str, str]] = []
    if e.key and e.key_in_query:
        items.append(("q", e.key))
    for p in e.extra:
        items.append((p.qname, p.name))
    if list_:
        items.append(("cursor", "cursor"))
    items.append(("fresh", "fresh"))
    return "{" + ", ".join(f'"{q}": {v}' for q, v in items) + "}"


def sig(e: E, list_: bool, mode: str) -> str:
    """mode: call | iterate | pages"""
    parts = ["self"]
    if e.key:
        parts.append(f"{e.key}: str")
    parts.append("*")
    for p in e.extra:
        parts.append(f"{p.name}: {p.annotation}" if p.required else f"{p.name}: {p.annotation} = None")
    if list_:
        parts.append("cursor: Optional[str] = None")
    parts.append("fresh: Optional[bool] = None")
    if mode in ("iterate", "pages"):
        parts.append("limit: Optional[int] = None")
        parts.append("max_pages: Optional[int] = None")
    parts.append("timeout: Optional[float] = None")
    return ", ".join(parts)


def forward(e: E, cursor_expr: str, with_limits: bool) -> str:
    parts = []
    if e.key:
        parts.append(e.key)
    for p in e.extra:
        parts.append(f"{p.name}={p.name}")
    parts.append(f"cursor={cursor_expr}")
    parts.append("fresh=fresh")
    if with_limits:
        parts += ["limit=limit", "max_pages=max_pages"]
    parts.append("timeout=timeout")
    return ", ".join(parts)


def args_doc(e: E, list_: bool, iterate: bool = False) -> str:
    lines = []
    if e.key:
        lines.append(f"            {e.key}: {e.key_doc}")
    for p in e.extra:
        lines.append(f"            {p.name}: {p.doc}")
    if list_:
        lines.append(
            "            cursor: ``next_cursor`` from the previous page" + (" (start point)." if iterate else ".")
        )
    lines.append("            fresh: True skips the cache (billed as a live call).")
    if iterate:
        lines.append("            limit: Stop after this many items.")
        lines.append("            max_pages: Stop after this many pages (each page is one billed call).")
    lines.append("            timeout: Seconds for this call (default: the client's timeout).")
    return "\n".join(lines)


def list_class(e: E, is_async: bool) -> str:
    base = "AsyncListMethod" if is_async else "SyncListMethod"
    cls = ("Async" if is_async else "") + camel(e.name) + "Method"
    it = f"AsyncIterator[{e.item}]" if is_async else f"Iterator[{e.item}]"
    pit = f"AsyncIterator[Page[{e.item}]]" if is_async else f"Iterator[Page[{e.item}]]"
    adef = "async def" if is_async else "def"
    aw = "await " if is_async else ""
    loop = "async for" if is_async else "for"
    example_key = {"user": '"nasa"', "q": '"coffee"'}.get(e.key or "", '"..."')
    ex_args = example_key if e.key else ""
    if e.name == "comment_replies":
        ex_args = '"...", post="..."'
    return f'''
class {cls}({base}[{e.item}]):
    """{e.doc}

    Call it for one page, or walk every page::

        page = {aw}klupt.{e.name}({ex_args})
        {loop} item in klupt.{e.name}.iterate({ex_args}{", " if ex_args else ""}limit=100):
            ...
    """

    {adef} __call__({sig(e, True, "call")}) -> Page[{e.item}]:
        """{e.doc}

        Args:
{args_doc(e, True)}
        """
        return {aw}self._page({path_expr(e)}, {params_expr(e, True)}, timeout)

    def iterate({sig(e, True, "iterate")}) -> {it}:
        """Every item across pages, following ``next_cursor``. Lazy: stopping early stops billing.

        Args:
{args_doc(e, True, iterate=True)}
        """
        return self._items(self.pages({forward(e, "cursor", True)}), limit)

    def pages({sig(e, True, "pages")}) -> {pit}:
        """Every page, following ``next_cursor`` until it is None.

        Args:
{args_doc(e, True, iterate=True)}
        """
        return self._walk(lambda c: self({forward(e, "c", False)}), cursor, limit, max_pages)
'''


def single_method(e: E, is_async: bool) -> str:
    adef = "async def" if is_async else "def"
    aw = "await " if is_async else ""
    return f'''
    {adef} {e.name}({sig(e, False, "call")}) -> Response[{e.item}]:
        """{e.doc}

        Args:
{args_doc(e, False)}
        """
        return Response._from({aw}self.get({path_expr(e)}, {params_expr(e, False)}, timeout=timeout))
'''


def manual_methods(is_async: bool) -> str:
    adef = "async def" if is_async else "def"
    aw = "await " if is_async else ""
    return f'''
    {adef} post_stats(self, ids: Union[Sequence[str], str], *, fresh: Optional[bool] = None, timeout: Optional[float] = None) -> Response[List[MediaStats]]:
        """Like, comment and view counts for 1 to 20 posts in one call (1 credit).

        Args:
            ids: Shortcodes or numeric ids (a list, or one comma-separated string).
            fresh: True skips the cache (billed as a live call).
            timeout: Seconds for this call (default: the client's timeout).
        """
        joined = ids if isinstance(ids, str) else ",".join(ids)
        return Response._from({aw}self.get("/posts/stats", {{"ids": joined, "fresh": fresh}}, timeout=timeout))

    {adef} resolve(self, url: str, *, timeout: Optional[float] = None) -> Response[ResolveResult]:
        """Instagram URL to type and ids. Parsed by the API, never billed."""
        return Response._from({aw}self.get("/resolve", {{"url": url}}, timeout=timeout))

    {adef} account(self, *, timeout: Optional[float] = None) -> Response[Account]:
        """Your plan, credit balance, limits and this key's monthly spend. Never billed; a good health check."""
        return Response._from({aw}self.get("/account", timeout=timeout))

    {adef} status(self, *, timeout: Optional[float] = None) -> Response[Status]:
        """Service status. Needs no key."""
        return Response._from({aw}self.get("/status", timeout=timeout, auth=False))
'''


def client_class(is_async: bool) -> str:
    name = "AsyncKlupt" if is_async else "Klupt"
    base = "AsyncAPIClient" if is_async else "SyncAPIClient"
    http = "httpx.AsyncClient" if is_async else "httpx.Client"
    aw = "await " if is_async else ""
    ctx = "async with AsyncKlupt() as klupt" if is_async else "klupt = Klupt()"
    attrs = "\n".join(f"    {e.name}: {('Async' if is_async else '') + camel(e.name)}Method" for e in LISTS)
    inits = "\n".join(
        f"        self.{e.name} = {('Async' if is_async else '') + camel(e.name)}Method(self)" for e in LISTS
    )
    singles = "".join(single_method(e, is_async) for e in SINGLES)
    return f'''

class {name}({base}):
    """{"Async client" if is_async else "Client"} for the Klupt API: Instagram followers and following lists in real
    newest-first order, plus profiles, posts, reels, stories and search.

    ::

        {ctx}{":" if is_async else ""}
        {"    " if is_async else ""}page = {aw}klupt.following("nasa")
        {"    " if is_async else ""}print(page.data[0]["username"])  # the account @nasa followed most recently

    Args:
        api_key: ``kd_live_...`` or ``kd_test_...`` (sample data). Defaults to the ``KLUPT_API_KEY`` environment variable.
        base_url: Defaults to https://api.klupt.io/v1 (or ``KLUPT_BASE_URL``).
        timeout: Seconds per attempt. Default 60.
        max_retries: Retries on 429, 5xx, timeouts and network errors, with backoff and Retry-After. Default 2.
        max_retry_after: Longest Retry-After (seconds) the client waits on its own. Default 30.
        default_headers: Extra headers on every request.
        on_warning: Called with safety warnings (``meta.warning``). Default: ``warnings.warn`` with ``KluptWarning``.
        http_client: Your own ``{http}`` (proxies, transports, tests).
    """

{attrs}

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_retry_after: float = DEFAULT_MAX_RETRY_AFTER,
        default_headers: Optional[Mapping[str, str]] = None,
        on_warning: Optional[Callable[[str], None]] = None,
        http_client: Optional[{http}] = None,
    ) -> None:
        super().__init__(
            api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            max_retry_after=max_retry_after,
            default_headers=default_headers,
            on_warning=on_warning,
            http_client=http_client,
        )
{inits}
{singles}{manual_methods(is_async)}'''


HEADER = '''# This file is generated by scripts/generate.py. Do not edit it by hand.
"""Klupt and AsyncKlupt: one method per Klupt API v1 endpoint."""

from __future__ import annotations

from typing import AsyncIterator, Callable, Iterator, List, Mapping, Optional, Sequence, Union

import httpx

from ._base import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_MAX_RETRY_AFTER,
    DEFAULT_TIMEOUT,
    AsyncAPIClient,
    AsyncListMethod,
    SyncAPIClient,
    SyncListMethod,
    seg,
)
from ._types import (
    Account,
    AccountDetails,
    Audio,
    Comment,
    CommentsSort,
    FollowItem,
    Hashtag,
    Highlight,
    Media,
    MediaStats,
    Page,
    Place,
    PlacePostsSort,
    Post,
    Profile,
    ReelsSort,
    ResolveResult,
    Response,
    Status,
    Story,
    User,
    UserBy,
)

__all__ = ["Klupt", "AsyncKlupt"]
'''


def main() -> None:
    body = HEADER
    body += "".join(list_class(e, False) for e in LISTS)
    body += "".join(list_class(e, True) for e in LISTS)
    body += client_class(False)
    body += client_class(True)
    OUT.write_text(body.rstrip() + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
