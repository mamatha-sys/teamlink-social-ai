"""What code checks in a post, and how a review becomes a decision."""

from typing import Any

import pytest

from app.agents.post import PostInput, write_task
from app.agents.review import Quote, Review, decide
from app.agents.strategy import Pillar, Strategy
from app.brands.kit import BrandKit
from app.posts.draft import Claim, Draft, content_problems
from app.posts.policy import policy_matches

KIT = BrandKit(
    name="Teamlink",
    languages=["te", "en"],
    phone="+91 98765 43210",
    website="https://www.teamlink.example.in",
    description="We have served 40 clinics since 2015",
    banned_phrases=["cheap"],
)
STRATEGY = Strategy(
    summary="s",
    persona="p",
    pillars=[Pillar(name=str(n), purpose="x") for n in range(3)],
    key_messages=["a", "b"],
)


def post(fmt: str = "short_video", language: str = "en") -> PostInput:
    platforms = ["facebook", "instagram"] + (["youtube"] if fmt == "short_video" else [])
    return PostInput(
        topic="Hiring",
        angle="A",
        pillar="P",
        format=fmt,
        language=language,
        platforms=platforms,
        brief="b",
        sensitive_topics=[],
    )


def draft(fmt: str = "short_video", language: str = "en") -> Draft:
    return Draft.model_validate(write_task(post(fmt, language), KIT, STRATEGY, None, None).sample())


def problems(d: Draft, fmt: str = "short_video", language: str = "en") -> str:
    p = post(fmt, language)
    return " | ".join(
        content_problems(d, fmt=p.format, language=p.language, platforms=p.platforms, kit=KIT)
    )


@pytest.mark.parametrize("fmt", ["short_video", "image", "carousel"])
@pytest.mark.parametrize("language", ["te", "en"])
def test_the_samples_follow_the_rules(fmt: str, language: str) -> None:
    assert problems(draft(fmt, language), fmt, language) == ""


@pytest.mark.parametrize(
    ("where", "field", "value", "message"),
    [
        ("instagram", "caption", "x" * 2200, "over 2200"),
        ("instagram", "hashtags", [f"#t{n}" for n in range(6)], "at most 5"),
        ("facebook", "hashtags", ["#two words"], "no space"),
        ("facebook", "hashtags", ["#A", "#a"], "repeated"),
        ("youtube", "title", "x" * 101, "1 to 100"),
        ("youtube", "title", "", "1 to 100"),
        ("youtube", "title", "a < b", "not allowed"),
        ("youtube", "tags", ["two words"] * 40, None),
        ("youtube", "tags", ["two words long"] * 40, "over 500"),
        ("instagram", "caption", "So cheap", '"cheap" is not allowed'),
        ("instagram", "caption", "Guaranteed results", "not allowed"),
        ("instagram", "caption", "Call 98765 43210", None),
        ("instagram", "caption", "Call +91-98765-43210", None),
        ("instagram", "caption", "Call 98765 43211", "not the phone"),
        ("instagram", "caption", "See www.teamlink.example.in/jobs", None),
        ("instagram", "caption", "See teamlink-jobs.com", "not in the brand kit"),
        ("instagram", "caption", "From 10,000 to 20,000 people", None),
    ],
)
def test_platform_limits_and_contacts(
    where: str, field: str, value: Any, message: str | None
) -> None:
    d = draft()
    setattr(next(p for p in d.posts if p.platform == where), field, value)
    found = problems(d)
    assert (message in found) if message else found == ""


def test_video_length_and_telugu() -> None:
    d = draft()
    d.scenes = d.scenes[:3]
    assert "18 seconds" in problems(d)
    d = draft()
    d.scenes[0].voiceover = "Short"
    for s in d.scenes[1:]:
        s.voiceover = ""
    assert "voice-over takes" in problems(d)
    assert "Telugu script" in problems(draft(), language="te")
    assert "3 to 8 slides" in problems(draft("image"), "carousel")
    d = draft()
    d.posts.pop()
    assert "one text for each platform" in problems(d)


def test_policy_words_are_found_only_for_sensitive_topics() -> None:
    line = "హైదరాబాద్ లో నంబర్ 1 క్లినిక్\nBest care"
    assert policy_matches(line, []) == []
    assert {rule for _, rule in policy_matches(line, ["health"])} == {"superiority"}
    assert {r for _, r in policy_matches("Before and after, 20% off", ["health"])} == {
        "before_after",
        "discount",
    }
    assert policy_matches("This cures you", ["finance"]) == []


def review(total: int = 100, **lists: Any) -> Review:
    top = {
        "brief_fit": 20,
        "factual": 20,
        "brand_voice": 15,
        "platform_fit": 15,
        "language": 15,
        "originality": 10,
        "technical": 5,
    }
    lost = 100 - total
    for name, most in top.items():
        cut = min(most, lost)
        top[name], lost = most - cut, lost - cut
    empty: dict[str, Any] = {"problems": [], "policy": [], "missed_claims": []}
    return Review.model_validate({"scores": top} | empty | lists)


def verdict(
    r: Review, claims: list[Claim] | None = None, *, may: bool = True, topic: str = ""
) -> Any:
    d = draft()
    d.scenes[0].voiceover += " We served 40 clinics. The best team."
    facts = "We have served  40 clinics\nsince 2015"
    topics = [topic] if topic else []
    return decide(r, d, claims or [], facts=facts, topics=topics, may_rewrite=may)


@pytest.mark.parametrize(
    ("score", "may", "expected"),
    [
        (100, True, "pass"),
        (85, True, "pass"),
        (84, True, "rewrite"),
        (84, False, "person"),
        (60, True, "rewrite"),
        (59, True, "person"),
    ],
)
def test_the_score_decides(score: int, may: bool, expected: str) -> None:
    v = verdict(review(score), may=may)
    assert (v.score, v.decision) == (score, expected)


def test_a_claim_needs_a_source_that_is_really_there() -> None:
    def claim(source: str) -> list[Claim]:
        return [Claim(quote="We served 40 clinics", kind="statistic", source_quote=source)]

    assert verdict(review(), claim("served 40 clinics")).decision == "pass"
    for invented in ("served 400 clinics", "", "a"):
        v = verdict(review(), claim(invented))
        assert v.decision == "rewrite" and v.flags[0].kind == "claim"
        assert "We served 40 clinics" in v.feedback
    missed = Quote(quote="The best team", reason="comparison")
    assert verdict(review(missed_claims=[missed]), may=False).decision == "person"


def test_policy_goes_to_a_person_and_is_never_rewritten() -> None:
    v = verdict(review(70), topic="health")
    assert v.decision == "person" and [f.kind for f in v.flags] == ["policy"]
    v = verdict(review(policy=[Quote(quote="The best team", reason="fear")]))
    assert v.decision == "person"
