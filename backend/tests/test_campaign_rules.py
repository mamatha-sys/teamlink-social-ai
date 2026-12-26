from datetime import date, timedelta

import pytest

from app.agents.brief import ParsedBrief
from app.agents.strategy import Calendar, PlanInput, Strategy, calendar_check, strategy_task
from app.brands.kit import BrandKit
from app.campaigns.rules import banned_found, looks_telugu, schedule, sensitive_topics
from app.campaigns.steps import brief_fields

KIT = BrandKit(name="Teamlink", languages=["te", "en"], banned_phrases=["Best Price"])
START = date(2027, 1, 1)


def test_schedule_spreads_posts_and_stays_inside_the_campaign() -> None:
    days = schedule(START, START + timedelta(days=29), 5)
    assert len(days) == len(set(days)) == 22
    assert days[0] == START
    assert days[-1] <= START + timedelta(days=29)
    assert schedule(START, START, 7) == [START]
    assert len(schedule(START, START + timedelta(days=6), 7)) == 7


@pytest.mark.parametrize(
    ("text", "topics"),
    [
        ("digital marketing services for doctors in Hyderabad", ["health"]),
        ("క్లినిక్ కోసం posts", ["health"]),
        ("home loans and insurance", ["finance"]),
        ("న్యాయ సలహా", ["legal"]),
        ("ఎన్నికల ప్రచారం", ["politics"]),
        ("staffing services for IT companies", []),
    ],
)
def test_sensitive_topics_are_found_in_both_languages(text: str, topics: list[str]) -> None:
    assert sensitive_topics(text) == topics


def test_banned_phrases_ignore_case_and_spacing() -> None:
    assert banned_found("the BEST   price in town", ["Best Price"]) == ["Best Price"]
    assert banned_found("Guaranteed viral reels", []) == ["guaranteed viral"]
    assert banned_found("good price", ["Best Price"]) == []


def test_telugu_check() -> None:
    assert looks_telugu("మీ clinic కి Google Business Profile ఎందుకు కావాలి?")
    assert not looks_telugu("Mee clinic ki Google profile enduku kavali")


def _parsed(**changes: object) -> ParsedBrief:
    empty = {
        "name": "N",
        "offer": "",
        "audience": "",
        "location": "",
        "languages": [],
        "objective": "unknown",
        "duration_days": 0,
        "platforms": [],
        "sensitive_topics": [],
    }
    return ParsedBrief.model_validate(empty | changes)


def test_gaps_in_the_brief_are_named_not_hidden() -> None:
    fields = brief_fields("promote our staffing service", _parsed(), KIT, START)
    assert fields["brief"]["missing"] == [
        "offer",
        "audience",
        "location",
        "languages",
        "platforms",
        "objective",
        "duration_days",
    ]
    assert fields["risk_tier"] == "standard"


def test_code_finds_a_sensitive_topic_the_model_missed() -> None:
    fields = brief_fields("campaign for doctors", _parsed(), KIT, START)
    assert fields["risk_tier"] == "sensitive"
    sensitive_brand = KIT.model_copy(update={"is_sensitive": True})
    assert brief_fields("shoes", _parsed(), sensitive_brand, START)["risk_tier"] == "sensitive"


PLAN = PlanInput(
    name="n",
    offer="o",
    audience="a",
    location="",
    objective="leads",
    languages=["te", "en"],
    platforms=["youtube", "instagram"],
    sensitive_topics=[],
)
SLOTS = [START, START + timedelta(days=3)]


def _strategy() -> Strategy:
    return Strategy.model_validate(strategy_task(PLAN, KIT, None).sample())


def _calendar(*changes: dict[str, object]) -> Calendar:
    pieces = [
        {"slot": 1, "topic": "మీ team", "angle": "వివరణ ఇక్కడ", "language": "te"},
        {"slot": 2, "topic": "Hiring", "angle": "why it is hard", "language": "en"},
    ]
    base = {"pillar": "[MOCK] Pillar 1", "format": "short_video"}
    return Calendar.model_validate(
        {"pieces": [base | p | c for p, c in zip(pieces, changes, strict=True)]}
    )


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({}, None),
        ({"slot": 1}, "exactly one piece"),
        ({"topic": "మీ team"}, "repeated topics"),
        ({"pillar": "other"}, "not one of the pillar names"),
        ({"language": "te"}, "Telugu script"),
        ({"angle": "best price"}, "is not allowed"),
    ],
)
def test_calendar_check(change: dict[str, object], problem: str | None) -> None:
    found = calendar_check(PLAN, KIT, _strategy(), SLOTS)(_calendar({}, change))
    assert (found == []) if problem is None else any(problem in f for f in found)


def test_youtube_only_takes_videos() -> None:
    check = calendar_check(PLAN, KIT, _strategy(), SLOTS)
    images = _calendar({"format": "image"}, {"format": "image"})
    assert "YouTube needs at least one short_video" in check(images)
