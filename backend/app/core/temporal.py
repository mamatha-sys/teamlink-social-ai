import asyncio

from temporalio.client import Client

from app.core.config import get_settings

_client: Client | None = None
_lock = asyncio.Lock()


async def get_temporal() -> Client:
    global _client
    async with _lock:
        if _client is None:
            settings = get_settings()
            _client = await Client.connect(
                settings.temporal_address, namespace=settings.temporal_namespace
            )
        return _client
