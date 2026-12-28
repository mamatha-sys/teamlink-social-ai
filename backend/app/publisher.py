"""The publisher: a process of its own, and the only one that can publish."""

import asyncio
import logging
import signal
import sys

from redis.exceptions import RedisError

from app.connections.store import keep_fresh
from app.core.config import get_settings
from app.core.redis import ALIVE_KEY, get_redis
from app.publishing.engine import (
    check_accounts,
    collect_metrics,
    get_publisher_engine,
    publish_due,
)
from app.registry import check_configuration

log = logging.getLogger(__name__)
PAUSE_SECONDS = 10


async def _say_alive() -> None:
    """The system page looks for this. It goes on while a long upload is running."""
    while True:
        try:
            await get_redis().set(ALIVE_KEY, "1", ex=60)
        except RedisError:
            log.warning("Redis did not answer")
        await asyncio.sleep(20)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    # Web addresses can carry secrets, so requests are not logged.
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    check_configuration()
    if not get_settings().db_publisher_password.get_secret_value():
        raise SystemExit("DB_PUBLISHER_PASSWORD is empty")
    stop = asyncio.Event()
    if sys.platform != "win32":
        for name in (signal.SIGINT, signal.SIGTERM):
            asyncio.get_running_loop().add_signal_handler(name, stop.set)
    alive = asyncio.create_task(_say_alive())
    saved_keys = asyncio.create_task(keep_fresh(get_publisher_engine()))
    log.info("publisher started")
    while not stop.is_set():
        try:
            await publish_due()
            await collect_metrics()
            await check_accounts()
        except Exception:
            log.exception("this round failed; trying again")
        try:
            await asyncio.wait_for(stop.wait(), PAUSE_SECONDS)
        except TimeoutError:
            continue
    alive.cancel()
    saved_keys.cancel()
    await get_redis().delete(ALIVE_KEY)
    await get_redis().aclose()
    await get_publisher_engine().dispose()


if __name__ == "__main__":
    # psycopg cannot use the default event loop of Windows.
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop if sys.platform == "win32" else None)
