"""Where pictures and videos are kept. Files are written once and never changed."""

import asyncio
import mimetypes
from pathlib import Path
from typing import Any, Protocol

from app.core.config import get_settings


class Storage(Protocol):
    async def put(self, key: str, data: bytes, mime_type: str) -> None: ...

    async def get(self, key: str) -> bytes: ...

    def path(self, key: str) -> Path | None:
        """The file on this computer, when there is one."""
        ...

    async def public_url(self, key: str, seconds: int) -> str | None:
        """An address that anyone with the link can open for a while. Instagram needs one."""
        ...


class LocalStorage:
    """A folder on this computer."""

    def __init__(self, folder: Path | None = None) -> None:
        self._folder = (folder or Path(get_settings().media_dir)).resolve()

    def path(self, key: str) -> Path:
        found = (self._folder / key).resolve()
        if not found.is_relative_to(self._folder):
            raise ValueError("a file outside the media folder was asked for")
        return found

    async def put(self, key: str, data: bytes, mime_type: str) -> None:
        def write() -> None:
            target = self.path(key)
            target.parent.mkdir(parents=True, exist_ok=True)
            # A half-written file never has the final name.
            part = target.with_name(target.name + ".part")
            part.write_bytes(data)
            part.replace(target)

        await asyncio.to_thread(write)

    async def get(self, key: str) -> bytes:
        return await asyncio.to_thread(self.path(key).read_bytes)

    async def public_url(self, key: str, seconds: int) -> str | None:
        return None


class S3Storage:
    """Cloudflare R2 or any other S3-compatible store. The bucket stays private."""

    def __init__(self, client: Any = None) -> None:
        s = get_settings()
        self._bucket = s.s3_bucket
        self._local = LocalStorage()
        if client is None:
            import boto3
            from botocore.config import Config

            client = boto3.client(
                "s3",
                endpoint_url=s.s3_endpoint_url,
                aws_access_key_id=s.s3_access_key_id.get_secret_value(),
                aws_secret_access_key=s.s3_secret_access_key.get_secret_value(),
                region_name="auto",
                # R2 does not support the checksums that newer clients add by themselves.
                config=Config(
                    signature_version="s3v4",
                    request_checksum_calculation="when_required",
                    response_checksum_validation="when_required",
                ),
            )
        self._client = client

    def path(self, key: str) -> Path | None:
        return None

    async def put(self, key: str, data: bytes, mime_type: str) -> None:
        await asyncio.to_thread(
            self._client.put_object, Bucket=self._bucket, Key=key, Body=data, ContentType=mime_type
        )

    async def get(self, key: str) -> bytes:
        def read() -> bytes:
            body: bytes = self._client.get_object(Bucket=self._bucket, Key=key)["Body"].read()
            return body

        try:
            return await asyncio.to_thread(read)
        except Exception:
            # A file made before the bucket was connected is still on this computer.
            here = self._local.path(key)
            if not here.is_file():
                raise
            return await asyncio.to_thread(here.read_bytes)

    async def _send_local_file(self, key: str) -> None:
        here = self._local.path(key)
        if not here.is_file():
            return
        try:
            await asyncio.to_thread(self._client.head_object, Bucket=self._bucket, Key=key)
        except Exception:
            mime = mimetypes.guess_type(key)[0] or "application/octet-stream"
            await self.put(key, await asyncio.to_thread(here.read_bytes), mime)

    async def public_url(self, key: str, seconds: int) -> str | None:
        await self._send_local_file(key)
        url: str = await asyncio.to_thread(
            self._client.generate_presigned_url,
            "get_object",
            Params={"Bucket": self._bucket, "Key": key},
            ExpiresIn=seconds,
        )
        return url
