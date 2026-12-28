import asyncio
import logging
import sys

from temporalio.client import Client
from temporalio.worker import Worker

from app.connections.store import keep_fresh, refresh
from app.core.config import get_settings
from app.registry import check_configuration
from app.workflows.campaign import CAMPAIGN_ACTIVITIES, CampaignWorkflow, wake_campaigns
from app.workflows.system_check import SystemCheckWorkflow, worker_can_reach_database


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    check_configuration()
    settings = get_settings()
    await refresh()
    saved_keys = asyncio.create_task(keep_fresh())
    client = await Client.connect(settings.temporal_address, namespace=settings.temporal_namespace)
    worker = Worker(
        client,
        task_queue=settings.temporal_task_queue,
        workflows=[SystemCheckWorkflow, CampaignWorkflow],
        activities=[worker_can_reach_database, *CAMPAIGN_ACTIVITIES],
    )
    async with worker:
        logging.info("worker started")
        await wake_campaigns()
        await asyncio.Event().wait()
    saved_keys.cancel()


if __name__ == "__main__":
    # psycopg cannot use the default event loop of Windows.
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop if sys.platform == "win32" else None)
