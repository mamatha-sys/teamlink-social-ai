"""Instagram and Facebook Pages through the official Graph API. Checked on 26 Dec 2026 against
https://developers.facebook.com/docs/instagram-platform/content-publishing and
https://developers.facebook.com/docs/graph-api/reference/page/video_reels.
"""

import json
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2

from app.core.config import get_settings
from app.platforms.base import (
    Access,
    BeforeSending,
    CapabilitySet,
    Metrics,
    PlatformError,
    PostDraft,
    PostFile,
    Progress,
    Published,
    Trouble,
)
from app.platforms.http import body, call
from app.platforms.vault import Tokens

POLL_SECONDS = 60
MAX_POLLS = 30
TOKEN_ERRORS = {102, 190}
LIMIT_ERRORS = {4, 9, 17, 32, 341, 368, 613}
PASSING_ERRORS = {1, 2}


def graph(path: str = "") -> str:
    return f"https://graph.facebook.com/{get_settings().meta_graph_version}{path}"


def failure(answer: httpx2.Response) -> PlatformError:
    error = body(answer).get("error")
    error = error if isinstance(error, dict) else {}
    code = int(error.get("code") or 0)
    said = error.get("error_user_msg") or error.get("message") or ""
    message = f"{code}/{error.get('error_subcode', '')}: {said}"[:500]
    status = answer.status_code
    if code in TOKEN_ERRORS or code == 10 or 200 <= code < 300:
        return PlatformError(Trouble.REAUTH, "NEEDS_REAUTH", message, http_status=status)
    if code in LIMIT_ERRORS or status == 429 or 80000 <= code < 80100:
        return PlatformError(
            Trouble.WAIT, "PLATFORM_LIMIT", message, http_status=status, wait_seconds=3600
        )
    if error.get("is_transient") or code in PASSING_ERRORS or status >= 500:
        return PlatformError(Trouble.RETRY, "PLATFORM_BUSY", message, http_status=status)
    return PlatformError(Trouble.REFUSED, "PLATFORM_REFUSED", message, http_status=status)


class _Meta:
    is_mock = False

    def __init__(self, http: httpx2.AsyncClient | None = None) -> None:
        self._http = http

    async def _ask(self, access: Access, method: str, path: str, **fields: Any) -> dict[str, Any]:
        options: dict[str, Any] = {"params" if method == "GET" else "data": fields}
        answer = await call(
            self._http,
            method,
            graph(path),
            headers={"Authorization": f"Bearer {access.token}"},
            **options,
        )
        found = body(answer)
        if answer.status_code != 200 or "error" in found:
            raise failure(answer)
        return found

    async def refresh(self, tokens: Tokens) -> Tokens | None:
        """A Page token made from a long-lived user token has no end date."""
        return None

    async def check(self, access: Access) -> None:
        await self._ask(access, "GET", f"/{access.account_id}", fields="id")

    async def _insights(self, access: Access, path: str, names: list[str]) -> dict[str, Any]:
        """Meta renames these often, and one unknown name spoils the whole question. A name it
        no longer knows is left out, so that number stays empty instead of wrong."""
        try:
            found = await self._ask(access, "GET", path, metric=",".join(names))
        except PlatformError as exc:
            if exc.trouble is not Trouble.REFUSED:
                raise
            if len(names) == 1:
                return {}
            values: dict[str, Any] = {}
            for name in names:
                values |= await self._insights(access, path, [name])
            return values
        values = {}
        for row in found.get("data") or []:
            given = row.get("values") or [row.get("total_value") or {}]
            values[row.get("name")] = given[-1].get("value")
        return values


def _total(value: Any) -> int | None:
    if isinstance(value, dict):
        return sum(int(v) for v in value.values())
    return int(value) if isinstance(value, int | float) else None


class Instagram(_Meta):
    platform = "instagram"

    def capabilities(self) -> CapabilitySet:
        return CapabilitySet(
            actions={"image": "api", "carousel": "api", "short_video": "api", "ai_label": "api"},
            verified_on="2026-12-26",
            source_url=(
                "https://developers.facebook.com/docs/instagram-platform/content-publishing"
            ),
        )

    def problems(self, post: PostDraft) -> list[str]:
        found = []
        if post.format == "carousel" and not 2 <= len(post.files) <= 10:
            found.append("FORMAT_NOT_SUPPORTED")
        if get_settings().storage_provider == "local":
            found.append("NEEDS_PUBLIC_STORAGE")  # Instagram fetches the files itself
        return found

    async def advance(
        self, access: Access, post: PostDraft, state: dict[str, Any], before_sending: BeforeSending
    ) -> Progress:
        if "container" not in state:
            return await self._prepare(access, post, state)
        found = await self._ask(
            access, "GET", f"/{state['container']}", fields="status_code,status"
        )
        match found.get("status_code"):
            case "FINISHED":
                pass
            case "IN_PROGRESS":
                polls = state.get("polls", 0) + 1
                if polls > MAX_POLLS:
                    raise PlatformError(Trouble.REFUSED, "REJECTED_BY_PLATFORM", "processing")
                return Progress({**state, "polls": polls}, wait_seconds=POLL_SECONDS)
            case "EXPIRED":
                # It was never published, so making it again cannot post twice.
                return Progress({"job": state["job"]}, wait_seconds=1)
            case "PUBLISHED":
                return await self._find(access, post, state)
            case _:
                raise PlatformError(
                    Trouble.REFUSED, "REJECTED_BY_PLATFORM", str(found.get("status", ""))[:500]
                )
        await self._check_limit(access)
        state = {**state, "sending": datetime.now(UTC).isoformat()}
        await before_sending(state)
        made = await self._ask(
            access, "POST", f"/{access.account_id}/media_publish", creation_id=state["container"]
        )
        return Progress(state, done=await self._published(access, str(made["id"])))

    async def _prepare(self, access: Access, post: PostDraft, state: dict[str, Any]) -> Progress:
        ai = {"is_ai_generated": "true"} if post.ai_generated else {}
        path = f"/{access.account_id}/media"
        if post.format == "short_video":
            fields = {
                "media_type": "REELS",
                "video_url": await _link(post.files[0]),
                "share_to_feed": "true",
                "caption": post.text,
                **ai,
            }
            if post.cover:
                fields["cover_url"] = await _link(post.cover)
        elif len(post.files) == 1:
            fields = {"image_url": await _link(post.files[0]), "caption": post.text, **ai}
        else:
            children: list[str] = list(state.get("children", []))
            if len(children) < len(post.files):
                child = await self._ask(
                    access,
                    "POST",
                    path,
                    image_url=await _link(post.files[len(children)]),
                    is_carousel_item="true",
                )
                return Progress({**state, "children": [*children, str(child["id"])]})
            fields = {
                "media_type": "CAROUSEL",
                "children": ",".join(children),
                "caption": post.text,
                **ai,
            }
        made = await self._ask(access, "POST", path, **fields)
        wait = POLL_SECONDS if post.format == "short_video" else 5
        return Progress({**state, "container": str(made["id"])}, wait_seconds=wait)

    async def _check_limit(self, access: Access) -> None:
        found = await self._ask(
            access,
            "GET",
            f"/{access.account_id}/content_publishing_limit",
            fields="quota_usage,config",
        )
        for row in found.get("data") or []:
            total = (row.get("config") or {}).get("quota_total")
            if total and row.get("quota_usage", 0) >= total:
                raise PlatformError(Trouble.WAIT, "PLATFORM_LIMIT", wait_seconds=3600)

    async def _published(self, access: Access, post_id: str) -> Published:
        try:
            found = await self._ask(access, "GET", f"/{post_id}", fields="permalink")
        except PlatformError:
            found = {}  # it is posted; only the link is missing
        return Published(post_id, found.get("permalink"))

    async def _find(self, access: Access, post: PostDraft, state: dict[str, Any]) -> Progress:
        """Instagram published it, but the answer never reached us."""
        found = await self._ask(
            access, "GET", f"/{access.account_id}/media", fields="id,permalink,caption,timestamp"
        )
        for row in found.get("data") or []:
            if row.get("caption", "").strip() == post.text.strip() and _since(
                row.get("timestamp"), state.get("sending")
            ):
                return Progress(state, done=Published(str(row["id"]), row.get("permalink")))
        raise PlatformError(Trouble.UNSURE, "UNSURE")

    async def metrics(self, access: Access, post_id: str, format: str) -> Metrics:
        names = ["views", "reach", "likes", "comments", "saved", "shares", "total_interactions"]
        if format == "short_video":
            names += ["ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]
        found = await self._insights(access, f"/{post_id}/insights", names)
        average = _total(found.get("ig_reels_avg_watch_time"))
        watched = _total(found.get("ig_reels_video_view_total_time"))
        return Metrics(
            views=_total(found.get("views")),
            reach=_total(found.get("reach")),
            likes=_total(found.get("likes")),
            comments=_total(found.get("comments")),
            saves=_total(found.get("saved")),
            shares=_total(found.get("shares")),
            avg_view_duration_seconds=average / 1000 if average is not None else None,
            watch_time_seconds=watched // 1000 if watched is not None else None,
            raw=found,
        )


class Facebook(_Meta):
    platform = "facebook"

    def capabilities(self) -> CapabilitySet:
        return CapabilitySet(
            actions={
                "image": "api",
                "carousel": "api",
                "short_video": "api",
                "ai_label_video": "api",
                "ai_label": "manual",  # Meta documents the flag for Reels only
            },
            verified_on="2026-12-26",
            source_url=(
                "https://developers.facebook.com/docs/graph-api/reference/page/video_reels"
            ),
        )

    def problems(self, post: PostDraft) -> list[str]:
        return []

    async def advance(
        self, access: Access, post: PostDraft, state: dict[str, Any], before_sending: BeforeSending
    ) -> Progress:
        if post.format == "short_video":
            return await self._reel(access, post, state, before_sending)
        return await self._photos(access, post, state, before_sending)

    async def _photos(
        self, access: Access, post: PostDraft, state: dict[str, Any], before_sending: BeforeSending
    ) -> Progress:
        """The pictures are uploaded unseen first. Only the feed post makes them public."""
        photos: list[str] = list(state.get("photos", []))
        if len(photos) < len(post.files):
            file = post.files[len(photos)]
            answer = await call(
                self._http,
                "POST",
                graph(f"/{access.account_id}/photos"),
                headers={"Authorization": f"Bearer {access.token}"},
                data={"published": "false"},
                files={"source": ("picture.jpg", await file.read(), file.mime_type)},
            )
            if answer.status_code != 200 or "id" not in body(answer):
                raise failure(answer)
            return Progress({**state, "photos": [*photos, str(body(answer)["id"])]})
        manual = "FACEBOOK_AI_LABEL" if post.ai_generated else None
        if state.get("sending"):
            return Progress(state, done=await self._find(access, post, state, manual))
        state = {**state, "sending": datetime.now(UTC).isoformat()}
        await before_sending(state)
        attached = {
            f"attached_media[{n}]": json.dumps({"media_fbid": p}) for n, p in enumerate(photos)
        }
        try:
            made = await self._ask(
                access, "POST", f"/{access.account_id}/feed", message=post.text, **attached
            )
        except PlatformError as exc:
            if exc.trouble is not Trouble.RETRY:  # Facebook said no, so nothing was posted
                exc.state = {k: v for k, v in state.items() if k != "sending"}
            raise
        return Progress(state, done=await self._published(access, str(made["id"]), manual))

    async def _find(
        self, access: Access, post: PostDraft, state: dict[str, Any], manual: str | None
    ) -> Published:
        found = await self._ask(
            access,
            "GET",
            f"/{access.account_id}/published_posts",
            fields="id,message,created_time,permalink_url",
            limit=25,
        )
        for row in found.get("data") or []:
            if row.get("message", "").strip() == post.text.strip() and _since(
                row.get("created_time"), state["sending"]
            ):
                return Published(str(row["id"]), row.get("permalink_url"), manual)
        raise PlatformError(Trouble.UNSURE, "UNSURE")

    async def _reel(
        self, access: Access, post: PostDraft, state: dict[str, Any], before_sending: BeforeSending
    ) -> Progress:
        path = f"/{access.account_id}/video_reels"
        if "video_id" not in state:
            made = await self._ask(access, "POST", path, upload_phase="start")
            return Progress({**state, "video_id": str(made["video_id"])})
        if not state.get("uploaded"):
            await self._upload(access, post, state["video_id"])
            return Progress({**state, "uploaded": True}, wait_seconds=5)
        if state.get("sending"):
            phase = await self._phase(access, state["video_id"])
            if phase == "complete":
                reel = await self._published(access, state["video_id"], None)
                return Progress(state, done=reel)
            polls = state.get("polls", 0) + 1
            if phase == "in_progress" or (state.get("accepted") and polls <= MAX_POLLS):
                return Progress({**state, "polls": polls}, wait_seconds=POLL_SECONDS)
            if state.get("accepted"):
                raise PlatformError(Trouble.UNSURE, "UNSURE")
            # Not started: the earlier request never arrived, so it is sent again below.
        state = {**state, "sending": datetime.now(UTC).isoformat()}
        await before_sending(state)
        fields = {
            "upload_phase": "finish",
            "video_id": state["video_id"],
            "video_state": "PUBLISHED",
            "description": post.text,
        }
        if post.ai_generated:
            fields["is_ai_generated"] = "true"
        await self._ask(access, "POST", path, **fields)
        return Progress({**state, "accepted": True}, wait_seconds=POLL_SECONDS)

    async def _upload(self, access: Access, post: PostDraft, video_id: str) -> None:
        video = await post.files[0].read()
        answer = await call(
            self._http,
            "POST",
            "https://rupload.facebook.com/video-upload/"
            f"{get_settings().meta_graph_version}/{video_id}",
            headers={
                "Authorization": f"OAuth {access.token}",
                "offset": "0",
                "file_size": str(len(video)),
                "Content-Type": "application/octet-stream",
            },
            content=video,
        )
        if answer.status_code != 200 or not body(answer).get("success"):
            raise failure(answer)

    async def _phase(self, access: Access, video_id: str) -> str:
        found = await self._ask(access, "GET", f"/{video_id}", fields="status")
        status = found.get("status") or {}
        for phase in ("uploading_phase", "processing_phase", "publishing_phase"):
            error = (status.get(phase) or {}).get("error")
            if error or (status.get(phase) or {}).get("status") == "error":
                message = str((error or {}).get("message", ""))[:500]
                raise PlatformError(Trouble.REFUSED, "REJECTED_BY_PLATFORM", message)
        return str((status.get("publishing_phase") or {}).get("status", "not_started"))

    async def _published(self, access: Access, post_id: str, manual: str | None) -> Published:
        try:
            found = await self._ask(access, "GET", f"/{post_id}", fields="permalink_url")
        except PlatformError:
            found = {}
        link = found.get("permalink_url")
        if link and link.startswith("/"):
            link = f"https://www.facebook.com{link}"
        return Published(post_id, link, manual)

    async def metrics(self, access: Access, post_id: str, format: str) -> Metrics:
        if format == "short_video":
            found = await self._insights(
                access,
                f"/{post_id}/video_insights",
                [
                    "blue_reels_play_count",
                    "post_video_avg_time_watched",
                    "post_video_view_time",
                    "post_video_likes_by_reaction_type",
                    "post_video_social_actions",
                ],
            )
            social = found.get("post_video_social_actions") or {}
            social = {k.lower(): v for k, v in social.items()} if isinstance(social, dict) else {}
            average = _total(found.get("post_video_avg_time_watched"))
            watched = _total(found.get("post_video_view_time"))
            return Metrics(
                views=_total(found.get("blue_reels_play_count")),
                likes=_total(found.get("post_video_likes_by_reaction_type")),
                comments=_total(social.get("comment")),
                shares=_total(social.get("share")),
                avg_view_duration_seconds=average / 1000 if average is not None else None,
                watch_time_seconds=watched // 1000 if watched is not None else None,
                raw=found,
            )
        found = await self._insights(
            access,
            f"/{post_id}/insights",
            ["post_media_view", "post_total_media_view_unique", "post_reactions_by_type_total"],
        )
        counts = await self._ask(
            access,
            "GET",
            f"/{post_id}",
            fields="comments.summary(true).limit(0),shares",
        )
        found["comments"] = ((counts.get("comments") or {}).get("summary") or {}).get("total_count")
        # Facebook leaves `shares` out when there are none.
        found["shares"] = (counts.get("shares") or {}).get("count", 0)
        return Metrics(
            views=_total(found.get("post_media_view")),
            reach=_total(found.get("post_total_media_view_unique")),
            likes=_total(found.get("post_reactions_by_type_total")),
            comments=_total(found["comments"]),
            shares=_total(found["shares"]),
            raw=found,
        )


async def _link(file: PostFile) -> str:
    link = await file.public_url()
    if link is None:
        raise PlatformError(Trouble.REFUSED, "NEEDS_PUBLIC_STORAGE")
    return link


def _since(made: str | None, asked: str | None) -> bool:
    """Whether the post is from our request, allowing two minutes for clocks that differ."""
    if not made or not asked:
        return False
    return datetime.fromisoformat(made) >= datetime.fromisoformat(asked) - timedelta(minutes=2)
