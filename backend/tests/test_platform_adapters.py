"""YouTube, Instagram and Facebook, against the documented shapes of their answers. Real accounts
have not been used yet."""

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs

import httpx2
import pytest

from app.core.config import get_settings
from app.platforms.base import Access, PlatformError, PostDraft, PostFile, Progress, Trouble
from app.platforms.google import YouTube
from app.platforms.meta import Facebook, Instagram
from app.platforms.vault import Tokens

ACCESS = Access("token-1", "acct")
VIDEO = b"0123456789"
SESSION = "https://www.googleapis.com/upload/youtube/v3/videos?upload_id=1"
type Handler = Callable[[httpx2.Request], httpx2.Response]


def ok(**body: Any) -> httpx2.Response:
    return httpx2.Response(200, json=body)


def error(status: int = 400, **fields: Any) -> httpx2.Response:
    return httpx2.Response(status, json={"error": fields})


def draft(fmt: str = "short_video", files: int = 1, ai: bool = True) -> PostDraft:
    async def read() -> bytes:
        return VIDEO

    async def link() -> str | None:
        return "https://files.example/x?signature=1"

    file = PostFile("video/mp4" if fmt == "short_video" else "image/jpeg", read, link)
    return PostDraft(fmt, "శీర్షిక", "వివరణ #tag", ["tag"], [file] * files, ai, file)


class Server:
    """Answers one request after the other and remembers them."""

    def __init__(self, *answers: httpx2.Response | Exception) -> None:
        self.answers = list(answers)
        self.asked: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.asked.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def client(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(transport=httpx2.MockTransport(self))

    def form(self, n: int) -> dict[str, str]:
        return {k: v[0] for k, v in parse_qs(self.asked[n].content.decode()).items()}


class Saved:
    """What the publisher stored before the step that cannot be undone."""

    def __init__(self) -> None:
        self.state: dict[str, Any] | None = None

    async def __call__(self, state: dict[str, Any]) -> None:
        self.state = state


async def run(adapter: Any, post: PostDraft, state: dict[str, Any] | None = None) -> Progress:
    progress = Progress(state or {"job": "j"})
    for _ in range(20):
        progress = await adapter.advance(ACCESS, post, progress.state, Saved())
        if progress.done:
            return progress
    raise AssertionError("never finished")


# ---------------------------------------------------------------- YouTube


def session() -> httpx2.Response:
    return httpx2.Response(200, headers={"location": SESSION})


def video(upload: str = "processed", privacy: str = "public") -> httpx2.Response:
    return ok(items=[{"status": {"uploadStatus": upload, "privacyStatus": privacy}}])


def uploaded(privacy: str = "public") -> httpx2.Response:
    return ok(id="vid", status={"privacyStatus": privacy})


async def test_youtube_uploads_with_the_ai_flag() -> None:
    server = Server(session(), uploaded(), video("uploaded"), video())
    done = (await run(YouTube(server.client()), draft())).done
    assert done and (done.post_id, done.manual_step) == ("vid", None)
    assert done.url == "https://www.youtube.com/shorts/vid"
    details = json.loads(server.asked[0].content)
    assert details["snippet"]["title"] == "శీర్షిక"
    assert details["status"] == {
        "privacyStatus": "public",
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": True,
    }
    assert server.asked[1].content == VIDEO


async def test_youtube_private_video_needs_a_manual_step() -> None:
    server = Server(session(), uploaded("private"), video(privacy="private"))
    done = (await run(YouTube(server.client()), draft())).done
    assert done and done.manual_step == "YOUTUBE_PRIVATE"


async def test_youtube_continues_an_upload_that_was_cut_off() -> None:
    saved = Saved()
    server = Server(session(), httpx2.ReadError("cut"))
    with pytest.raises(PlatformError) as stopped:
        await YouTube(server.client()).advance(ACCESS, draft(), {"job": "j"}, saved)
    assert stopped.value.trouble is Trouble.RETRY
    assert saved.state

    half = httpx2.Response(308, headers={"range": "bytes=0-3"})
    server = Server(half, uploaded(), video())
    assert (await run(YouTube(server.client()), draft(), saved.state)).done
    assert server.asked[0].headers["content-range"] == "bytes */10"
    assert server.asked[1].headers["content-range"] == "bytes 4-9/10"
    assert server.asked[1].content == VIDEO[4:]

    # It had arrived after all: the video is found, not uploaded again.
    server = Server(uploaded(), video())
    assert (await run(YouTube(server.client()), draft(), saved.state)).done
    assert len(server.asked) == 2

    # The address is gone, so nobody can say.
    with pytest.raises(PlatformError) as lost:
        await run(YouTube(Server(httpx2.Response(404)).client()), draft(), saved.state)
    assert lost.value.trouble is Trouble.UNSURE


@pytest.mark.parametrize(
    ("answer", "trouble"),
    [
        (error(403, errors=[{"reason": "quotaExceeded"}]), Trouble.WAIT),
        (error(400, errors=[{"reason": "uploadLimitExceeded"}]), Trouble.WAIT),
        (error(401, errors=[{"reason": "authError"}]), Trouble.REAUTH),
        (error(400, errors=[{"reason": "invalidTitle"}]), Trouble.REFUSED),
        (httpx2.Response(503), Trouble.RETRY),
    ],
)
async def test_youtube_failures(answer: httpx2.Response, trouble: Trouble) -> None:
    with pytest.raises(PlatformError) as failed:
        await run(YouTube(Server(answer).client()), draft())
    assert failed.value.trouble is trouble


async def test_youtube_renews_its_token_only_when_needed() -> None:
    soon, later = (datetime.now(UTC) + timedelta(minutes=m) for m in (1, 50))
    server = Server(ok(access_token="new", expires_in=3600))
    adapter = YouTube(server.client())
    assert await adapter.refresh(Tokens("old", "r", later)) is None
    renewed = await adapter.refresh(Tokens("old", "r", soon))
    assert renewed and (renewed.access, renewed.refresh) == ("new", "r")
    revoked = Server(httpx2.Response(400, json={"error": "invalid_grant"}))
    with pytest.raises(PlatformError) as failed:
        await YouTube(revoked.client()).refresh(Tokens("old", "r", soon))
    assert failed.value.trouble is Trouble.REAUTH


# ---------------------------------------------------------------- Instagram

LIMIT = {"data": [{"quota_usage": 1, "config": {"quota_total": 100}}]}


async def test_instagram_carousel_flags_the_whole_post() -> None:
    server = Server(
        ok(id="c1"),
        ok(id="c2"),
        ok(id="box"),
        ok(status_code="FINISHED"),
        ok(**LIMIT),
        ok(id="post"),
        ok(permalink="https://www.instagram.com/p/1/"),
    )
    done = (await run(Instagram(server.client()), draft("carousel", 2))).done
    assert done and (done.post_id, done.url) == ("post", "https://www.instagram.com/p/1/")
    assert "is_ai_generated" not in server.form(0)
    box = server.form(2)
    assert (box["media_type"], box["children"]) == ("CAROUSEL", "c1,c2")
    assert box["is_ai_generated"] == "true"
    assert server.form(5) == {"creation_id": "box"}
    # The token travels in a header, never in an address that might be logged.
    assert all("token-1" not in str(r.url) for r in server.asked)


async def test_instagram_reel_waits_until_it_is_ready() -> None:
    server = Server(
        ok(id="box"),
        ok(status_code="IN_PROGRESS"),
        ok(status_code="FINISHED"),
        ok(**LIMIT),
        ok(id="post"),
        error(500),
    )
    done = (await run(Instagram(server.client()), draft())).done
    assert done and (done.post_id, done.url) == ("post", None)
    reel = server.form(0)
    assert (reel["media_type"], reel["is_ai_generated"]) == ("REELS", "true")
    assert reel["cover_url"].startswith("https://")


async def test_instagram_finds_a_post_whose_answer_was_lost() -> None:
    now = datetime.now(UTC)
    state = {"job": "j", "container": "box", "sending": now.isoformat()}
    old = {"id": "0", "caption": "వివరణ #tag", "timestamp": "2026-01-01T00:00:00+0000"}
    new = {"id": "1", "caption": "వివరణ #tag", "timestamp": now.isoformat(), "permalink": "p"}
    server = Server(ok(status_code="PUBLISHED"), ok(data=[old, new]))
    done = (await run(Instagram(server.client()), draft("image"), state)).done
    assert done and done.post_id == "1"
    server = Server(ok(status_code="PUBLISHED"), ok(data=[old]))
    with pytest.raises(PlatformError) as failed:
        await run(Instagram(server.client()), draft("image"), state)
    assert failed.value.trouble is Trouble.UNSURE


async def test_instagram_makes_an_expired_container_again() -> None:
    server = Server(ok(status_code="EXPIRED"), ok(id="new"))
    adapter, state = Instagram(server.client()), {"job": "j", "container": "old", "polls": 3}
    first = await adapter.advance(ACCESS, draft("image"), state, Saved())
    second = await adapter.advance(ACCESS, draft("image"), first.state, Saved())
    assert second.state == {"job": "j", "container": "new"}


def test_instagram_needs_files_it_can_fetch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert Instagram().problems(draft("image")) == ["NEEDS_PUBLIC_STORAGE"]
    monkeypatch.setattr(get_settings(), "storage_provider", "s3")
    assert Instagram().problems(draft("image")) == []
    assert Instagram().problems(draft("carousel", 11)) == ["FORMAT_NOT_SUPPORTED"]


@pytest.mark.parametrize(
    ("answer", "trouble"),
    [
        (error(400, code=190), Trouble.REAUTH),
        (error(400, code=10), Trouble.REAUTH),
        (error(403, code=4), Trouble.WAIT),
        (error(400, code=9, error_subcode=2207042), Trouble.WAIT),
        (error(500, code=2, is_transient=True), Trouble.RETRY),
        (error(400, code=36003), Trouble.REFUSED),
    ],
)
async def test_meta_failures(answer: httpx2.Response, trouble: Trouble) -> None:
    with pytest.raises(PlatformError) as failed:
        await run(Instagram(Server(answer).client()), draft("image"))
    assert failed.value.trouble is trouble


# ---------------------------------------------------------------- Facebook


async def test_facebook_pictures_stay_hidden_until_the_post() -> None:
    server = Server(
        ok(id="f1"), ok(id="f2"), ok(id="page_1"), ok(permalink_url="https://www.facebook.com/1")
    )
    done = (await run(Facebook(server.client()), draft("carousel", 2))).done
    assert done and (done.post_id, done.url) == ("page_1", "https://www.facebook.com/1")
    # Meta documents the AI flag for Reels only, so a person has to add it here.
    assert done.manual_step == "FACEBOOK_AI_LABEL"
    assert b'name="published"\r\n\r\nfalse' in server.asked[0].content
    sent = server.form(2)
    assert sent["message"] == "వివరణ #tag"
    assert json.loads(sent["attached_media[1]"]) == {"media_fbid": "f2"}


async def test_facebook_never_posts_twice() -> None:
    now = datetime.now(UTC).isoformat()
    state = {"job": "j", "photos": ["f1"], "sending": now}
    row = {"id": "page_1", "message": "వివరణ #tag", "created_time": now, "permalink_url": "u"}
    server = Server(ok(data=[row]))
    done = (await run(Facebook(server.client()), draft("image"), state)).done
    assert done and done.post_id == "page_1"
    with pytest.raises(PlatformError) as failed:
        await run(Facebook(Server(ok(data=[])).client()), draft("image"), state)
    assert failed.value.trouble is Trouble.UNSURE

    # A clear no from Facebook means nothing was posted, so a later try may send it.
    refused = Server(error(400, code=4))
    with pytest.raises(PlatformError) as limit:
        await run(Facebook(refused.client()), draft("image"), {"job": "j", "photos": ["f1"]})
    assert limit.value.state == {"job": "j", "photos": ["f1"]}


async def test_facebook_reel() -> None:
    def status(publishing: str) -> httpx2.Response:
        return ok(status={"publishing_phase": {"status": publishing}})

    server = Server(
        ok(video_id="v", upload_url="x"),
        ok(success=True),
        ok(success=True, post_id="p"),
        status("in_progress"),
        status("complete"),
        ok(permalink_url="/reel/v/"),
    )
    done = (await run(Facebook(server.client()), draft())).done
    assert done and (done.post_id, done.url) == ("v", "https://www.facebook.com/reel/v/")
    assert done.manual_step is None
    upload = server.asked[1]
    assert upload.headers["authorization"] == "OAuth token-1"
    assert (upload.headers["file_size"], upload.content) == ("10", VIDEO)
    finish = server.form(2)
    assert (finish["video_state"], finish["is_ai_generated"]) == ("PUBLISHED", "true")

    failed_status = ok(status={"processing_phase": {"status": "error", "error": {"message": "no"}}})
    state = {"job": "j", "video_id": "v", "uploaded": True, "sending": "x", "accepted": True}
    with pytest.raises(PlatformError) as failed:
        await run(Facebook(Server(failed_status).client()), draft(), state)
    assert failed.value.code == "REJECTED_BY_PLATFORM"


async def test_one_unknown_metric_does_not_hide_the_others() -> None:
    def handle(request: httpx2.Request) -> httpx2.Response:
        names = request.url.params["metric"].split(",")
        if "saved" in names:
            return error(400, code=100, message="unknown metric")
        return ok(data=[{"name": n, "values": [{"value": 7}]} for n in names])

    client = httpx2.AsyncClient(transport=httpx2.MockTransport(handle))
    found = await Instagram(client).metrics(ACCESS, "post", "image")
    assert (found.views, found.likes, found.saves) == (7, 7, None)
