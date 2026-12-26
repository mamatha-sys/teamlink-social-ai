"""A16, the part done by code: words that sensitive fields may not use in advertising.

A match is not proof of a problem ("the best time to call" is harmless). It only means that a
person must read it. The reviewing model looks for the same problems in other words.
"""

import re

_COMMON = {
    "superiority": r"\bbest\b|\bno\.?\s?1\b|number one|\btop[- ]rated\b|"
    r"నంబర్\s?(?:1|వన్)|నెం\.?\s?1|అత్యుత్తమ|బెస్ట్",
    "promise": r"guarante|100\s?%|assured|risk[- ]free|గ్యారెంటీ|గ్యారంటీ|వంద శాతం|ఖచ్చితంగా తగ్గ",
}
PACKS: dict[str, dict[str, str]] = {
    "health": {
        "testimonial": r"testimonial|patient (?:says|story|review)|పేషెంట్ (?:చెప్ప|అనుభవ)",
        "before_after": r"before\s?(?:and|&|/|-)\s?after|ముందు\s?[-/,]?\s?తర్వాత ఫోటో",
        "discount": r"discount|\boffer\b|\d+\s?% off|free (?:surgery|treatment)|"
        r"డిస్కౌంట్|ఆఫర్|తగ్గింపు ధర",
        "cure": r"\bcures?\b|permanent(?:ly)? (?:relief|solution)|శాశ్వత (?:పరిష్కార|నివారణ)|పూర్తిగా నయ",
    },
    "finance": {
        "returns": r"(?:fixed|sure|high) returns?|double your money|లాభం ఖాయం|డబ్బు రెట్టింపు",
    },
    "legal": {"outcome": r"win your case|కేసు గెలి"},
    "politics": {"vote": r"vote for|ఓటు వేయండి"},
}


def policy_matches(text: str, topics: list[str]) -> list[tuple[str, str]]:
    """(the words found, the rule) for each match. Ordinary topics have no pack."""
    if not topics:
        return []
    rules = dict(_COMMON)
    for topic in topics:
        rules |= PACKS.get(topic, {})
    found: dict[tuple[str, str], None] = {}
    for rule, pattern in rules.items():
        for match in re.finditer(pattern, text, re.IGNORECASE):
            line = text[: match.start()].rsplit("\n", 1)[-1] + text[match.start() :].split("\n")[0]
            found[(line.strip()[:300], rule)] = None
    return list(found)
