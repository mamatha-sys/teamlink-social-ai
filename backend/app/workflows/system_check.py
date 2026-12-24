from datetime import timedelta

from temporalio import activity, workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from sqlalchemy import text

    from app.core.db import get_engine


@activity.defn
async def worker_can_reach_database() -> bool:
    async with get_engine().connect() as conn:
        return bool((await conn.execute(text("SELECT true"))).scalar_one())


@workflow.defn
class SystemCheckWorkflow:
    """Proves that the API, Temporal, the worker and the database work together."""

    @workflow.run
    async def run(self) -> bool:
        return await workflow.execute_activity(
            worker_can_reach_database,
            start_to_close_timeout=timedelta(seconds=10),
            retry_policy=RetryPolicy(maximum_attempts=2),
        )
