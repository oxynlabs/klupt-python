"""Official Python client for the Klupt API: Instagram followers and following lists in
real newest-first order, plus profiles, posts, reels, stories and search.

    from klupt import Klupt

    klupt = Klupt()  # reads KLUPT_API_KEY
    page = klupt.following("nasa")
    print(page.data[0]["username"])  # the account @nasa followed most recently

Docs: https://api.klupt.io/docs
"""

from ._base import DEFAULT_BASE_URL
from ._client import AsyncKlupt, Klupt
from ._errors import (
    AuthenticationError,
    InsufficientCreditsError,
    InvalidRequestError,
    KluptConnectionError,
    KluptError,
    KluptTimeoutError,
    KluptWarning,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
)
from ._types import (
    Account,
    AccountDetails,
    Audio,
    Comment,
    Counts,
    FollowItem,
    Hashtag,
    Highlight,
    ListMeta,
    Media,
    MediaStats,
    Meta,
    Page,
    Pagination,
    Place,
    Post,
    Profile,
    ResolveResult,
    Response,
    Status,
    Story,
    User,
)
from ._version import __version__

__all__ = [
    "Klupt",
    "AsyncKlupt",
    "DEFAULT_BASE_URL",
    "KluptError",
    "InvalidRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "PermissionDeniedError",
    "NotFoundError",
    "RateLimitError",
    "ServerError",
    "KluptConnectionError",
    "KluptTimeoutError",
    "KluptWarning",
    "Account",
    "AccountDetails",
    "Audio",
    "Comment",
    "Counts",
    "FollowItem",
    "Hashtag",
    "Highlight",
    "ListMeta",
    "Media",
    "MediaStats",
    "Meta",
    "Page",
    "Pagination",
    "Place",
    "Post",
    "Profile",
    "ResolveResult",
    "Response",
    "Status",
    "Story",
    "User",
    "__version__",
]
