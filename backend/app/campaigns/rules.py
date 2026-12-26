"""Rules decided by code, not by a model: risk, schedule, cost estimate, wording."""

import re
from collections.abc import Iterable, Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

Platform = Literal["youtube", "instagram", "facebook"]
Format = Literal["short_video", "image", "carousel"]

MAX_PIECES = 40

# Topics that always need a person's approval (Section 4.6). A word start is enough, so
# "clinic" also finds "clinics". A false alarm only means one more manual check.
SENSITIVE_WORDS = {
    "health": (
        r"health|medic|doctor|\bdr\.|hospital|clinic|dental|dentist|patient|pharma|ayurved|"
        r"surgery|therap|disease|cancer|diabet|weight loss|fertility|"
        r"ఆరోగ్య|వైద్య|డాక్టర్|హాస్పిటల్|ఆసుపత్రి|క్లినిక్|రోగ|చికిత్స|మందు"
    ),
    "finance": (
        r"financ|\bloans?\b|insurance|invest|mutual fund|stock market|trading|crypto|bitcoin|"
        r"\btax|credit card|\bbank|రుణ|లోన్|బీమా|పెట్టుబడ|ఇన్సూరెన్స్|షేర్ మార్కెట్"
    ),
    "legal": r"\blegal|\blaw\b|lawyer|advocate|\bcourt|litigation|న్యాయ|లాయర్|చట్ట|కోర్టు",
    "politics": (
        r"politic|election|\bvote|\bmla\b|\bmp\b|minister|\bparty (?:leader|worker)|"
        r"రాజకీయ|ఎన్నిక|ఓటు|మంత్రి"
    ),
}
_SENSITIVE = {topic: re.compile(words, re.IGNORECASE) for topic, words in SENSITIVE_WORDS.items()}

# No post may promise a result, whatever the brand kit says.
ALWAYS_BANNED = (
    "guaranteed viral",
    "100% guarantee",
    "100% success",
    "guaranteed results",
    "guaranteed cure",
    "100% గ్యారెంటీ",
)

# Section 19.2, economy tier, in rupees. Estimates for the form only;
# the caps count what each call really costs.
PIECE_COST_INR: dict[str, Decimal] = {
    "image": Decimal(29),
    "carousel": Decimal(57),
    "short_video": Decimal(87),
}
REWORK = Decimal("1.25")


def sensitive_topics(*texts: str) -> list[str]:
    joined = " ".join(texts)
    return [topic for topic, pattern in _SENSITIVE.items() if pattern.search(joined)]


def banned_found(text: str, banned: Iterable[str]) -> list[str]:
    folded = " ".join(text.casefold().split())
    return [p for p in (*ALWAYS_BANNED, *banned) if " ".join(p.casefold().split()) in folded]


def looks_telugu(text: str) -> bool:
    """English technical words are normal in Telugu posts, so a third is enough."""
    letters = [c for c in text if c.isalpha() or "\u0c00" <= c <= "\u0c7f"]
    telugu = sum("\u0c00" <= c <= "\u0c7f" for c in letters)
    return bool(letters) and telugu / len(letters) >= 1 / 3


def schedule(start: date, end: date, per_week: int) -> list[date]:
    """Spreads the posts evenly over each week."""
    offsets = [i * 7 // per_week for i in range(per_week)]
    days = (end - start).days + 1
    return [
        start + timedelta(days=week + offset)
        for week in range(0, days, 7)
        for offset in offsets
        if week + offset < days
    ]


def platforms_for(fmt: str, platforms: Iterable[str]) -> list[str]:
    """YouTube takes only videos."""
    return [p for p in platforms if p != "youtube" or fmt == "short_video"]


def allowed_formats(platforms: Sequence[str]) -> list[str]:
    return (
        ["short_video"] if set(platforms) == {"youtube"} else ["short_video", "image", "carousel"]
    )


def estimate_inr(formats: Iterable[str]) -> Decimal:
    return sum((PIECE_COST_INR[f] for f in formats), Decimal(0)) * REWORK
