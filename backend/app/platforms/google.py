"""YouTube Shorts through the YouTube Data API v3. Checked against
https://developers.google.com/youtube/v3/docs/videos/insert on 26 Dec 2026.

A Google project that YouTube has not audited can upload, but YouTube keeps those videos private.
The adapter notices this and says that a manual step is needed.
"""

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx2

from app.core.config import get_settings
from app.platforms.base import (
    Access,
    BeforeSending,
    CapabilitySet,
    Metrics,
    PlatformError,
    PostDraft,
    Progress,
    Published,
    Trouble,
)
from app.platforms.http import body, call
from app.platforms.vault import Tokens

API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"
TOKEN = "https://oauth2.googleapis.com/token"  # noqa: S105 - an address, not a secret
CATEGORY_PEOPLE_AND_BLOGS = "22"
POLL_SECONDS = 60
MAX_POLLS = 60
LIMITS = {"quotaExceeded", "uploadLimitExceeded", "dailyLimitExceeded"}


def _seconds_to_reset() -> int:
    """The daily limits start again at midnight in California."""
    now = datetime.now(ZoneInfo("America/Los_Angeles"))
    reset = (now + timedelta(days=1)).replace(hour=0, minute=10, second=0, microsecond=0)
    return int((reset - now).total_seconds())


def failure(answer: httpx2.Response) -> PlatformError:
    error = body(answer).get("error")
    if isinstance(error, str):  # the sign-in service answers in another form
        expired = error in ("invalid_grant", "invalid_client", "unauthorized_client")
        return PlatformError(
            Trouble.REAUTH if expired else Trouble.REFUSED,
            "NEEDS_REAUTH" if expired else "PLATFORM_REFUSED",
            error,
            http_status=answer.status_code,
        )
    error = error or {}
    reasons = [str(e.get("reason", "")) for e in error.get("errors") or []]
    reason = reasons[0] if reasons else ""
    message = f"{reason}: {error.get('message', '')}"[:500]
    status = answer.status_code
    if reason in LIMITS:
        return PlatformError(
            Trouble.WAIT,
            "PLATFORM_LIMIT",
            message,
            http_status=status,
            wait_seconds=_seconds_to_reset(),
        )
    if status == 401 or reason in ("youtubeSignupRequired", "insufficientPermissions"):
        return PlatformError(Trouble.REAUTH, "NEEDS_REAUTH", message, http_status=status)
    if status in (408, 429) or status >= 500 or reason in ("rateLimitExceeded",):
        return PlatformError(Trouble.RETRY, "PLATFORM_BUSY", message, http_status=status)
    return PlatformError(Trouble.REFUSED, "PLATFORM_REFUSED", message, http_status=status)


class YouTube:
    platform = "youtube"
    is_mock = False

    def __init__(self, http: httpx2.AsyncClient | None = None) -> None:
        self._http = http

    def capabilities(self) -> CapabilitySet:
        return CapabilitySet(
            actions={
                "short_video": "api",
                "image": "unsupported",
                "carousel": "unsupported",
                "ai_label": "api",
                "cover": "manual",
            },
            verified_on="2026-12-26",
            source_url="https://developers.google.com/youtube/v3/docs/videos/insert",
        )

    def problems(self, post: PostDraft) -> list[str]:
        return [] if post.format == "short_video" else ["FORMAT_NOT_SUPPORTED"]

    async def advance(
        self, access: Access, post: PostDraft, state: dict[str, Any], before_sending: BeforeSending
    ) -> Progress:
        if "video_id" in state:
            return await self._follow(access, state)
        video = await post.files[0].read()
        if "session" not in state:
            state = {**state, "session": await self._start(access, post, len(video))}
        sent = 0
        if state.get("sending"):
            # An earlier try was cut off. YouTube says how much of the file it has.
            answer = await self._put(state["session"], b"", f"bytes */{len(video)}")
            if answer.status_code == 308:
                sent = _received(answer)
            else:
                return self._finished(answer, state)
        else:
            state = {**state, "sending": True}
        await before_sending(state)
        last = len(video) - 1
        answer = await self._put(
            state["session"], video[sent:], f"bytes {sent}-{last}/{len(video)}"
        )
        if answer.status_code == 308:
            return Progress(state, wait_seconds=5)
        return self._finished(answer, state)

    async def _start(self, access: Access, post: PostDraft, size: int) -> str:
        details = {
            "snippet": {
                "title": post.title,
                "description": post.text,
                "tags": post.tags,
                "categoryId": CATEGORY_PEOPLE_AND_BLOGS,
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False,
                "containsSyntheticMedia": post.ai_generated,
            },
        }
        answer = await call(
            self._http,
            "POST",
            UPLOAD,
            params={"uploadType": "resumable", "part": "snippet,status"},
            headers={
                "Authorization": f"Bearer {access.token}",
                "X-Upload-Content-Type": post.files[0].mime_type,
                "X-Upload-Content-Length": str(size),
                "Content-Type": "application/json; charset=UTF-8",
            },
            content=json.dumps(details, ensure_ascii=False).encode(),
        )
        session = answer.headers.get("location", "")
        if answer.status_code != 200 or not session.startswith("https://www.googleapis.com/"):
            raise failure(answer)
        return session

    async def _put(self, session: str, data: bytes, span: str) -> httpx2.Response:
        return await call(self._http, "PUT", session, content=data, headers={"Content-Range": span})

    def _finished(self, answer: httpx2.Response, state: dict[str, Any]) -> Progress:
        if answer.status_code in (200, 201):
            made = body(answer)
            if made.get("id"):
                private = (made.get("status") or {}).get("privacyStatus") != "public"
                return Progress(
                    {**state, "video_id": made["id"], "private": private}, wait_seconds=POLL_SECONDS
                )
        if answer.status_code in (200, 201, 404, 410):
            # The upload address is gone. The video may or may not be there.
            raise PlatformError(Trouble.UNSURE, "UNSURE", http_status=answer.status_code)
        raise failure(answer)

    async def _follow(self, access: Access, state: dict[str, Any]) -> Progress:
        polls = state.get("polls", 0) + 1
        answer = await self._get(access, "/videos", id=state["video_id"], part="status")
        items = answer.get("items") or []
        if not items:
            raise PlatformError(Trouble.REFUSED, "REMOVED_BY_PLATFORM")
        status = items[0].get("status") or {}
        if status.get("uploadStatus") in ("rejected", "failed", "deleted"):
            why = status.get("rejectionReason") or status.get("failureReason") or ""
            raise PlatformError(Trouble.REFUSED, "REJECTED_BY_PLATFORM", str(why))
        if status.get("uploadStatus") != "processed" and polls < MAX_POLLS:
            return Progress({**state, "polls": polls}, wait_seconds=POLL_SECONDS)
        private = status.get("privacyStatus") != "public"
        return Progress(
            state,
            done=Published(
                state["video_id"],
                f"https://www.youtube.com/shorts/{state['video_id']}",
                "YOUTUBE_PRIVATE" if private else None,
            ),
        )

    async def _get(self, access: Access, path: str, **params: str) -> dict[str, Any]:
        answer = await call(
            self._http,
            "GET",
            API + path,
            params=params,
            headers={"Authorization": f"Bearer {access.token}"},
        )
        if answer.status_code != 200:
            raise failure(answer)
        return body(answer)

    async def refresh(self, tokens: Tokens) -> Tokens | None:
        soon = datetime.now(UTC) + timedelta(minutes=10)
        if tokens.access_expires_at and tokens.access_expires_at > soon:
            return None
        settings = get_settings()
        answer = await call(
            self._http,
            "POST",
            TOKEN,
            data={
                "grant_type": "refresh_token",
                "refresh_token": tokens.refresh or "",
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret.get_secret_value(),
            },
        )
        if answer.status_code != 200:
            raise failure(answer)
        found = body(answer)
        return Tokens(
            access=found["access_token"],
            refresh=found.get("refresh_token") or tokens.refresh,
            access_expires_at=datetime.now(UTC) + timedelta(seconds=int(found["expires_in"])),
        )

    async def check(self, access: Access) -> None:
        found = await self._get(access, "/channels", part="id", mine="true")
        if access.account_id not in [c.get("id") for c in found.get("items") or []]:
            raise PlatformError(Trouble.REAUTH, "NEEDS_REAUTH")

    async def metrics(self, access: Access, post_id: str, format: str) -> Metrics:
        found = await self._get(access, "/videos", id=post_id, part="statistics")
        items = found.get("items") or []
        if not items:
            raise PlatformError(Trouble.REFUSED, "REMOVED_BY_PLATFORM")
        numbers = items[0].get("statistics") or {}

        def number(name: str) -> int | None:
            return int(numbers[name]) if name in numbers else None

        return Metrics(
            views=number("viewCount"),
            likes=number("likeCount"),
            comments=number("commentCount"),
            raw=numbers,
        )


def _received(answer: httpx2.Response) -> int:
    """`Range: bytes=0-999` means that 1000 bytes arrived. No header means none did."""
    found = answer.headers.get("range", "")
    return int(found.rsplit("-", 1)[1]) + 1 if "-" in found else 0
