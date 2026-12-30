"""Response types for the Klupt API (https://api.klupt.io/openapi.json, OpenAPI 3.1).

Items are plain dicts typed with ``TypedDict``; field names match the JSON the API
sends (snake_case).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Generic, Iterator, List, Literal, Optional, TypedDict, TypeVar

__all__ = [
    "User",
    "FollowItem",
    "Profile",
    "ProfileCounts",
    "Counts",
    "Post",
    "Media",
    "MediaStats",
    "Story",
    "Highlight",
    "Comment",
    "Hashtag",
    "Place",
    "Audio",
    "AccountDetails",
    "Account",
    "ResolveResult",
    "Status",
    "Pagination",
    "Meta",
    "ListMeta",
    "Page",
    "Response",
    "UserBy",
    "ReelsSort",
    "CommentsSort",
    "PlacePostsSort",
]

T = TypeVar("T")

UserBy = Literal["username", "id"]
ReelsSort = Literal["recent", "views"]
CommentsSort = Literal["top", "newest"]
PlacePostsSort = Literal["top", "recent"]


class User(TypedDict):
    """An Instagram account as it appears in lists and search results."""

    id: str  #: Instagram user id. A string because it can exceed 2^53.
    username: str
    full_name: str
    is_private: bool
    is_verified: bool
    profile_pic_url: str


class FollowItem(User):
    """A row of a followers or following list."""

    position: int  #: 1 = the most recent follow. Keeps counting across pages.


class ProfileCounts(TypedDict):
    followers: int
    following: int
    posts: int


class Profile(User):
    """The full public profile."""

    biography: str
    external_url: Optional[str]
    category: Optional[str]
    is_business: bool
    profile_pic_url_hd: str
    counts: ProfileCounts


class Counts(TypedDict):
    likes: Optional[int]
    comments: Optional[int]
    views: Optional[int]


class Post(TypedDict):
    """A post from ``posts()``."""

    id: str
    shortcode: str
    url: str
    taken_at: Optional[str]  #: ISO 8601 date-time.
    media_type: Literal["photo", "video", "carousel"]
    caption: str
    counts: Counts
    thumbnail_url: str


class Media(TypedDict, total=False):
    """A post, reel or carousel (reels, tagged, reposts, hashtag, place and audio feeds, single posts)."""

    id: str
    shortcode: str
    url: str
    taken_at: Optional[str]
    media_type: Literal["photo", "video", "carousel", "reel"]
    caption: str
    counts: Counts
    thumbnail_url: str
    video_url: Optional[str]
    duration_seconds: Optional[float]
    owner: Optional[User]
    location: Optional[Dict[str, str]]
    audio: Optional[Dict[str, str]]
    carousel: Optional[List[Dict[str, Any]]]


class MediaStats(TypedDict, total=False):
    id: str
    shortcode: str
    counts: Counts


class Story(TypedDict, total=False):
    id: str
    taken_at: Optional[str]
    expires_at: Optional[str]
    media_type: Literal["photo", "video"]
    thumbnail_url: str
    video_url: Optional[str]
    duration_seconds: Optional[float]
    owner: Optional[User]


class Highlight(TypedDict, total=False):
    id: str
    title: str
    item_count: Optional[int]
    cover_url: str


class Comment(TypedDict, total=False):
    id: str
    text: str
    created_at: Optional[str]
    like_count: Optional[int]
    reply_count: Optional[int]
    author: Optional[User]


class Hashtag(TypedDict, total=False):
    id: str
    name: str
    post_count: Optional[int]


class Place(TypedDict, total=False):
    id: str
    name: str
    category: Optional[str]
    address: Optional[str]
    city: Optional[str]
    lat: Optional[float]
    lng: Optional[float]
    phone: Optional[str]
    website: Optional[str]


class Audio(TypedDict, total=False):
    id: str
    title: str
    artist: str
    is_original: bool
    duration_seconds: Optional[float]
    reel_count: Optional[int]
    cover_url: str


class AccountDetails(TypedDict, total=False):
    joined: Optional[str]  #: Month and year, e.g. "June 2017".
    country: Optional[str]
    is_verified: bool
    former_username_count: Optional[int]


class Account(TypedDict, total=False):
    """Your plan, balance and limits (``account()``, never billed)."""

    plan: Literal["payg", "starter", "growth", "scale"]
    pricing_version: int
    status: str
    credits: Dict[str, float]
    limits: Dict[str, int]
    key: Dict[str, Any]


class ResolveResult(TypedDict, total=False):
    """What an Instagram URL points at (``resolve()``, never billed)."""

    type: Literal["user", "post", "story", "highlight", "hashtag", "place", "audio"]
    id: Optional[str]
    shortcode: str
    shortcode_from_id: str
    username: str
    name: str
    api: str  #: The API path to fetch it, e.g. "/v1/posts/C0abc123".


class Status(TypedDict, total=False):
    status: str
    sources: List[Dict[str, str]]


class _PaginationRequired(TypedDict):
    next_cursor: Optional[str]  #: Pass back as ``cursor``. None = last page. Opaque: never build or edit it.
    has_more: bool


class Pagination(_PaginationRequired, total=False):
    page_size: int  #: Rows on this page.


class _MetaRequired(TypedDict):
    request_id: str
    cached: bool  #: True when the answer came from the cache (cached answers are not billed).
    cache_age_seconds: int
    #: 1 credit (2 for a following page, 3 for a followers page asked for and returned newest first),
    #: 0 for a cache hit, sandbox keys and errors.
    credits_charged: float
    credits_remaining: float


class Meta(_MetaRequired, total=False):
    """Sent with every successful answer."""

    lookup_credits: float  #: Part of credits_charged paid for looking up a username. Send the numeric id to skip it.
    sandbox: bool  #: Present on kd_test_ keys: sample data.
    warning: str  #: The integration does something unsafe (e.g. a live key sent from a browser). Read it.


class ListMeta(Meta, total=False):
    order: Literal["newest_first", "unspecified"]  #: Follow lists only.
    list_hidden: bool  #: The profile hides this list: the page is empty, the list is not.


@dataclass
class Response(Generic[T]):
    """A single-object answer: ``data`` plus ``meta`` (credits, cache, request id)."""

    data: T
    meta: Meta
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def _from(cls, body: Dict[str, Any]) -> "Response[Any]":
        return cls(data=body.get("data"), meta=body.get("meta") or {}, raw=body)  # type: ignore[arg-type]


@dataclass
class Page(Generic[T]):
    """One page of a list. Iterate it for its items; ``next_cursor`` is None on the last page."""

    data: List[T]
    pagination: Pagination
    meta: ListMeta
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def next_cursor(self) -> Optional[str]:
        return self.pagination.get("next_cursor") if self.pagination else None

    @property
    def has_more(self) -> bool:
        return bool(self.next_cursor) and bool(self.pagination.get("has_more", True))

    def __iter__(self) -> Iterator[T]:
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)

    @classmethod
    def _from(cls, body: Dict[str, Any]) -> "Page[Any]":
        return cls(
            data=list(body.get("data") or []),
            pagination=body.get("pagination") or {"next_cursor": None, "has_more": False},  # type: ignore[arg-type]
            meta=body.get("meta") or {},  # type: ignore[arg-type]
            raw=body,
        )
