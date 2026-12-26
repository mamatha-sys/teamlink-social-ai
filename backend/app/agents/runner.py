"""Runs one agent task: budget check, model call, validation, and a record of all of it."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from psycopg import Error as DatabaseError
from pydantic import BaseModel, ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.config import get_settings
from app.core.db import transaction
from app.providers.base import ErrorKind, LLMRequest, ProviderError
from app.registry import get_llm, get_review_llm

# Three tries with the usual model, then one with the stronger one (Section 4.5).
MAX_TRIES = 4
CAP_ERRORS = {"TL001": "MONTHLY_CAP", "TL002": "CAMPAIGN_CAP"}


class Provider(Protocol):
    @property
    def key(self) -> str: ...

    @property
    def is_mock(self) -> bool: ...


class AgentFailed(Exception):
    """The task did not finish. `code` is shown to the user as a message."""

    def __init__(self, code: str, *, retry: bool = False, retry_after: float | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.retry = retry
        self.retry_after = retry_after


@dataclass(frozen=True)
class AgentTask[Output: BaseModel]:
    agent: str
    prompt_version: str
    system: str
    prompt: str
    output_model: type[Output]
    check: Callable[[Output], list[str]]  # business rules; returns what is wrong
    sample: Callable[[], dict[str, Any]]
    max_output_tokens: int = 16_000
    reviewer: bool = False  # use the reviewing model, never the one that wrote the text


@dataclass(frozen=True)
class AgentResult[Output: BaseModel]:
    output: Output
    is_mock: bool


@dataclass(frozen=True)
class Call:
    """One paid call: a row in agent_executions."""

    org_id: UUID
    campaign_id: UUID
    node_key: str
    id: UUID
    reserved_inr: Decimal
    provider: str


async def run_task[Output: BaseModel](
    org_id: UUID,
    campaign_id: UUID,
    node_key: str,
    task: AgentTask[Output],
    content_item_id: UUID | None = None,
) -> AgentResult[Output]:
    """Safe to call again with the same node_key: a finished result is reused, not bought twice."""
    llm = get_review_llm() if task.reviewer else get_llm()
    await close_interrupted(org_id, campaign_id, node_key)
    while True:
        done, tries, feedback = await history(org_id, campaign_id, node_key)
        if done is not None:
            return AgentResult(task.output_model.model_validate(done.output), done.is_mock)
        if tries >= MAX_TRIES:
            raise AgentFailed("VALIDATION")
        request = LLMRequest(
            system=task.system,
            prompt=task.prompt
            + (f"\n\nYour last answer was rejected. Fix this: {feedback}" if feedback else ""),
            output_schema=task.output_model.model_json_schema(),
            max_output_tokens=task.max_output_tokens,
            tier="strong" if tries < MAX_TRIES - 1 else "escalation",
            sample=task.sample,
        )
        call = await start_call(
            org_id,
            campaign_id,
            node_key,
            agent=task.agent,
            version=task.prompt_version,
            provider=llm,
            worst_usd=llm.worst_case_cost_usd(request),
            content_item_id=content_item_id,
        )
        try:
            result = await llm.complete(request)
        except ProviderError as exc:
            await finish_call(
                call,
                error=exc.kind,
                message=str(exc),
                model=exc.model,
                units=exc.units,
                cost_usd=exc.cost_usd,
            )
            if exc.kind is ErrorKind.VALIDATION:
                continue
            raise AgentFailed(
                exc.kind,
                retry=exc.kind in (ErrorKind.TRANSIENT, ErrorKind.RATE_LIMIT),
                retry_after=exc.retry_after,
            ) from exc

        try:
            output = task.output_model.model_validate(result.output)
            problems = task.check(output)
        except ValidationError as exc:
            problems = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
        await finish_call(
            call,
            error=ErrorKind.VALIDATION if problems else None,
            message="; ".join(problems)[:2000] or None,
            model=result.model,
            units=result.units,
            cost_usd=result.cost_usd,
            output=None if problems else result.output,
        )


async def history(
    org_id: UUID, campaign_id: UUID, node_key: str
) -> tuple[Any | None, int, str | None]:
    async with transaction(org_id=org_id) as conn:
        rows = (
            await conn.execute(
                text(
                    "SELECT status, error_code, error_message, output, is_mock"
                    " FROM agent_executions WHERE campaign_id = :c AND node_key = :n"
                    " ORDER BY attempt"
                ),
                {"c": campaign_id, "n": node_key},
            )
        ).all()
    done = next((r for r in rows if r.status == "succeeded"), None)
    rejected = [r.error_message for r in rows if r.error_code == ErrorKind.VALIDATION]
    return done, len(rejected), rejected[-1] if rejected else None


async def start_call(
    org_id: UUID,
    campaign_id: UUID,
    node_key: str,
    *,
    agent: str,
    version: str,
    provider: Provider,
    worst_usd: Decimal,
    content_item_id: UUID | None,
) -> Call:
    """Reserves the most this call can cost. The database refuses it when a cap would break."""
    try:
        async with transaction(org_id=org_id) as conn:
            row = (
                await conn.execute(
                    text(
                        "INSERT INTO agent_executions (org_id, campaign_id, agent_id,"
                        " workflow_execution_id, node_key, attempt, api_provider_id, is_mock,"
                        " prompt_version, reserved_inr, content_item_id)"
                        " SELECT :org, c.id, a.id, c.workflow_execution_id, :node,"
                        "  1 + (SELECT count(*) FROM agent_executions e"
                        "       WHERE e.campaign_id = c.id AND e.node_key = :node),"
                        "  p.id, :mock, :version, :reserved, :item"
                        " FROM campaigns c, ai_agents a, api_providers p"
                        " WHERE c.id = :campaign AND c.status <> 'cancelled'"
                        " AND a.code = :agent AND p.key = :provider"
                        " RETURNING id, reserved_inr"
                    ),
                    {
                        "org": org_id,
                        "campaign": campaign_id,
                        "node": node_key,
                        "agent": agent,
                        "provider": provider.key,
                        "mock": provider.is_mock,
                        "version": version,
                        "reserved": worst_usd * get_settings().usd_inr,
                        "item": content_item_id,
                    },
                )
            ).one_or_none()
    except DBAPIError as exc:
        state = exc.orig.sqlstate if isinstance(exc.orig, DatabaseError) else None
        if state in CAP_ERRORS:
            raise AgentFailed(CAP_ERRORS[state]) from exc
        raise
    if row is None:
        raise AgentFailed("CANCELLED")  # do not pay for work nobody wants any more
    return Call(org_id, campaign_id, node_key, row.id, row.reserved_inr, provider.key)


async def finish_call(
    call: Call,
    *,
    error: str | None,
    message: str | None,
    model: str | None,
    units: dict[str, float],
    cost_usd: Decimal | None,
    output: dict[str, Any] | None = None,
    category: str = "llm",
    unit_name: str = "tokens",
) -> None:
    """Closes the call and writes its cost, in one transaction."""
    fx = get_settings().usd_inr
    cost_inr = call.reserved_inr if cost_usd is None else cost_usd * fx
    async with transaction(org_id=call.org_id) as conn:
        closed = await conn.execute(
            text(
                "UPDATE agent_executions SET status = :status, error_code = :error,"
                " error_message = :message, model = :model, input_tokens = :tin,"
                " output_tokens = :tout, cost_usd = :usd, output = CAST(:output AS jsonb),"
                " finished_at = clock_timestamp() WHERE id = :id AND status = 'running'"
            ),
            {
                "status": "failed" if error else "succeeded",
                "error": error,
                "message": message,
                "model": model,
                "tin": int(units.get("input_tokens", 0)),
                "tout": int(units.get("output_tokens", 0)),
                "usd": cost_inr / fx,
                "output": json.dumps(output) if output is not None else None,
                "id": call.id,
            },
        )
        # Not running any more: another worker took over and has already recorded the cost.
        if closed.rowcount == 0 or cost_inr == 0:
            return
        await conn.execute(
            text(
                "INSERT INTO cost_transactions (org_id, campaign_id, agent_execution_id,"
                " provider_id, category, amount_inr, amount_usd, fx_rate, units, unit_name,"
                " content_item_id)"
                " SELECT :org, :campaign, e.id, p.id, :category, :inr, :usd, :fx, :units, :unit,"
                "  e.content_item_id"
                " FROM agent_executions e, api_providers p"
                " WHERE e.id = :execution AND p.key = :provider"
            ),
            {
                "org": call.org_id,
                "campaign": call.campaign_id,
                "execution": call.id,
                "provider": call.provider,
                "inr": cost_inr,
                "usd": cost_inr / fx,
                "fx": fx,
                "units": sum(units.values()),
                "unit": unit_name,
                "category": category,
            },
        )


async def close_interrupted(
    org_id: UUID, campaign_id: UUID, node_key: str, category: str = "llm", unit_name: str = "tokens"
) -> None:
    """A worker stopped in the middle of a call. It may have been billed, so count it in full."""
    async with transaction(org_id=org_id) as conn:
        rows = (
            await conn.execute(
                text(
                    "SELECT e.id, e.reserved_inr, p.key FROM agent_executions e"
                    " JOIN api_providers p ON p.id = e.api_provider_id"
                    " WHERE e.campaign_id = :c AND e.node_key = :n AND e.status = 'running'"
                ),
                {"c": campaign_id, "n": node_key},
            )
        ).all()
    for row in rows:
        await finish_call(
            Call(org_id, campaign_id, node_key, row.id, row.reserved_inr, row.key),
            error="INTERRUPTED",
            message="The worker stopped during this call",
            model=None,
            units={},
            cost_usd=None,
            category=category,
            unit_name=unit_name,
        )
