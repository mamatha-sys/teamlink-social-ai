"""Money and retries: every paid call is capped, recorded, and never bought twice."""

import asyncio
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import psycopg
import pytest
from pydantic import BaseModel

from app.agents import runner
from app.agents.runner import AgentFailed, AgentTask, run_task
from app.core.config import get_settings
from app.providers.base import ErrorKind, LLMRequest, LLMResult, ProviderError
from tests.conftest import Tenant
from tests.content import Post, make_post

FX = get_settings().usd_inr
Reply = dict[str, Any] | Exception


class PaidLLM:
    """Behaves like a real provider: it costs money and is not a mock."""

    key = "anthropic"
    is_mock = False

    def __init__(self, *replies: Reply, cost: str = "0.10", worst: str = "0.20") -> None:
        self.replies = list(replies)
        self.cost, self.worst = Decimal(cost), Decimal(worst)
        self.requests: list[LLMRequest] = []

    def worst_case_cost_usd(self, request: LLMRequest) -> Decimal:
        return self.worst

    async def complete(self, request: LLMRequest) -> LLMResult:
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return LLMResult("anthropic", "test-model", self.cost, {"input_tokens": 5}, output=reply)


class Word(BaseModel):
    word: str


def task(check: Callable[[Word], list[str]] = lambda _: []) -> AgentTask[Word]:
    return AgentTask("A04", "test@1", "system", "prompt", Word, check, dict)


@pytest.fixture
async def post(tenant: Tenant) -> Post:
    return await make_post(tenant)


def use(monkeypatch: pytest.MonkeyPatch, llm: PaidLLM) -> PaidLLM:
    monkeypatch.setattr(runner, "get_llm", lambda: llm)
    return llm


def spent(admin: psycopg.Connection, post: Post) -> Decimal:
    row = admin.execute(
        "SELECT coalesce(sum(amount_inr), 0) FROM cost_transactions WHERE campaign_id = %s",
        [post.campaign_id],
    ).fetchone()
    assert row
    return row[0]


def set_budget(admin: psycopg.Connection, post: Post, rupees: object) -> None:
    admin.execute("UPDATE campaigns SET budget_inr = %s WHERE id = %s", [rupees, post.campaign_id])


async def test_cost_is_recorded_and_a_result_is_not_bought_twice(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    llm = use(monkeypatch, PaidLLM({"word": "a"}))
    for _ in range(2):
        result = await run_task(tenant.org_id, post.campaign_id, "n:1", task())
        assert result.output.word == "a" and not result.is_mock
    assert len(llm.requests) == 1
    assert spent(admin, post) == Decimal("0.10") * FX


async def test_rejected_answers_are_explained_then_escalated_then_stopped(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    llm = use(monkeypatch, PaidLLM({"nope": 1}, *[{"word": "bad"}] * 4))
    with pytest.raises(AgentFailed, match="VALIDATION") as failure:
        await run_task(tenant.org_id, post.campaign_id, "n:1", task(lambda _: ["too bad"]))
    assert not failure.value.retry
    assert [r.tier for r in llm.requests] == ["strong"] * 3 + ["escalation"]
    assert "too bad" in llm.requests[-1].prompt
    assert spent(admin, post) == 4 * Decimal("0.10") * FX  # failed answers cost money too


async def test_a_refusal_is_not_tried_again(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    refusal = ProviderError(ErrorKind.POLICY, "declined", cost_usd=Decimal("0.01"))
    llm = use(monkeypatch, PaidLLM(refusal))
    with pytest.raises(AgentFailed, match="POLICY") as failure:
        await run_task(tenant.org_id, post.campaign_id, "n:1", task())
    assert not failure.value.retry and len(llm.requests) == 1
    assert spent(admin, post) == Decimal("0.01") * FX


async def test_an_unknown_cost_is_counted_in_full(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    use(monkeypatch, PaidLLM(ProviderError(ErrorKind.TRANSIENT, "broke off", cost_usd=None)))
    with pytest.raises(AgentFailed) as failure:
        await run_task(tenant.org_id, post.campaign_id, "n:1", task())
    assert failure.value.retry
    assert spent(admin, post) == Decimal("0.20") * FX


async def test_campaign_cap_stops_the_call_before_it_is_made(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    llm = use(monkeypatch, PaidLLM({"word": "a"}))
    set_budget(admin, post, Decimal("0.20") * FX - 1)
    with pytest.raises(AgentFailed, match="CAMPAIGN_CAP"):
        await run_task(tenant.org_id, post.campaign_id, "n:1", task())
    assert llm.requests == [] and spent(admin, post) == 0


async def test_a_big_campaign_budget_cannot_pass_the_organisation_caps(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    llm = use(monkeypatch, PaidLLM({"word": "a"}, worst="32"))  # over Rs 3,000
    set_budget(admin, post, 1_000_000)
    with pytest.raises(AgentFailed, match="CAMPAIGN_CAP"):
        await run_task(tenant.org_id, post.campaign_id, "n:1", task())

    other = await make_post(tenant)
    admin.execute(
        "INSERT INTO cost_transactions (org_id, campaign_id, category, amount_inr)"
        " VALUES (%s, %s, 'llm', 9990)",
        [tenant.org_id, other.campaign_id],
    )
    llm.worst = Decimal("0.20")
    with pytest.raises(AgentFailed, match="MONTHLY_CAP"):
        await run_task(tenant.org_id, post.campaign_id, "n:1", task())
    assert llm.requests == []


async def test_parallel_calls_cannot_pass_the_cap_together(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    llm = use(monkeypatch, PaidLLM(*[{"word": "a"}] * 10, cost="0.20"))
    set_budget(admin, post, Decimal("0.20") * FX * 3)
    results = await asyncio.gather(
        *(run_task(tenant.org_id, post.campaign_id, f"n:{i}", task()) for i in range(10)),
        return_exceptions=True,
    )
    assert sum(isinstance(r, AgentFailed) for r in results) == 7
    assert len(llm.requests) == 3
    assert spent(admin, post) == Decimal("0.20") * FX * 3


async def test_calls_finishing_while_others_start_stay_under_the_cap(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    """A call must be counted at every moment, also while it turns from reserved into spent."""
    use(monkeypatch, PaidLLM(*[{"word": "a"}] * 2000, cost="0.20"))
    for round_no in range(1, 41):
        cap = Decimal("0.20") * FX * 3 * round_no
        set_budget(admin, post, cap)
        await asyncio.gather(
            *(
                run_task(tenant.org_id, post.campaign_id, f"n:{round_no}:{i}", task())
                for i in range(10)
            ),
            return_exceptions=True,
        )
        assert spent(admin, post) <= cap


async def test_a_crash_during_a_call_is_counted_and_then_repeated(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    use(monkeypatch, PaidLLM(RuntimeError("worker died"), {"word": "a"}))
    with pytest.raises(RuntimeError):
        await run_task(tenant.org_id, post.campaign_id, "n:1", task())
    result = await run_task(tenant.org_id, post.campaign_id, "n:1", task())
    assert result.output.word == "a"
    assert spent(admin, post) == Decimal("0.30") * FX


async def test_nothing_is_bought_for_a_cancelled_campaign(
    monkeypatch: pytest.MonkeyPatch, tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    llm = use(monkeypatch, PaidLLM({"word": "a"}))
    admin.execute("UPDATE campaigns SET status = 'cancelled' WHERE id = %s", [post.campaign_id])
    with pytest.raises(AgentFailed, match="CANCELLED"):
        await run_task(tenant.org_id, post.campaign_id, "n:1", task())
    assert llm.requests == []


async def test_the_database_refuses_a_paid_call_without_a_reservation(
    tenant: Tenant, post: Post, admin: psycopg.Connection
) -> None:
    with pytest.raises(psycopg.errors.CheckViolation, match="paid_calls_reserve_money"):
        admin.execute(
            "INSERT INTO agent_executions (org_id, campaign_id, agent_id, api_provider_id)"
            " SELECT %s, %s, a.id, p.id FROM ai_agents a, api_providers p"
            " WHERE a.code = 'A04' AND p.key = 'anthropic'",
            [tenant.org_id, post.campaign_id],
        )
