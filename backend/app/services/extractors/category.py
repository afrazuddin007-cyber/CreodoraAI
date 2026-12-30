
import re
from collections import defaultdict


EXPLICIT_CATEGORY_PATTERNS = {
    "academic": [
        r"\bdegree\s+completion\s+certificate\b",
        r"\bacademic\s+certificate\b",
        r"\bmarksheet\b",
    ],
    "achievement": [
        r"\bcertificate\s+of\s+achievement\b",
        r"\baward\s+certificate\b",
        r"\bcertificate\s+of\s+participation\b",
    ],
    "training": [
        r"\bcertificate\s+of\s+course\s+completion\b",
        r"\btraining\s+certificate\b",
        r"\bworkshop\s+certificate\b",
    ],
    "professional": [
        r"\bprofessional\s+certification\b",
        r"\bprofessional\s+license\b",
        r"\bprofessional\s+licence\b",
    ],
}


CATEGORY_PATTERNS = {
    "academic": [
        r"\bdegree\b",
        r"\bdiploma\b",
        r"\btranscript\b",
        r"\bmarksheet\b",
        r"\bsemester\b",
        r"\bCGPA\b",
        r"\bGPA\b",
        r"\bgraduation\b",
        r"\buniversity\b",
        r"\bacademic\b",
    ],
    "achievement": [
        r"\baward\b",
        r"\bachievement\b",
        r"\bparticipat(?:ion|ing|ed)\b",
        r"\bhackathon\b",
        r"\bcompetition\b",
        r"\bfirst place\b",
        r"\bsecond place\b",
        r"\bwinner\b",
        r"\brunner[- ]up\b",
        r"\bprize\b",
    ],
    "training": [
        r"\btraining\b",
        r"\bworkshop\b",
        r"\bcourse completion\b",
        r"\bsuccessfully completed\b",
        r"\btraining program\b",
        r"\btraining programme\b",
    ],
    "professional": [
        r"\bprofessional certification\b",
        r"\bprofessional license\b",
        r"\bprofessional licence\b",
        r"\blicensed\b",
        r"\blicensure\b",
        r"\bcertified professional\b",
        r"\baccredited\b",
    ],
}


def classify_category(lines: list[dict]) -> dict:
    """Classify certificates using explicit titles and multiple signals."""

    scores = defaultdict(int)
    matched_signals = defaultdict(list)

    # Strong evidence from explicit certificate titles.
    for line in lines:
        text = line.get("text", "")

        for category, patterns in EXPLICIT_CATEGORY_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    scores[category] += 3
                    matched_signals[category].append(
                        f"explicit title: {text}"
                    )

    # Supporting textual signals.
    for line in lines:
        text = line.get("text", "")

        for category, patterns in CATEGORY_PATTERNS.items():
            for pattern in patterns:
                matches = re.findall(
                    pattern,
                    text,
                    re.IGNORECASE
                )

                if matches:
                    scores[category] += len(matches)
                    matched_signals[category].extend(matches)

    if not scores:
        return {
            "category": "unknown",
            "confidence": 0.0,
            "scores": {},
            "signals": {},
        }

    ranked_categories = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    highest_category, highest_score = ranked_categories[0]
    total_score = sum(scores.values())

    confidence = highest_score / total_score

    if highest_score < 2:
        category = "unknown"
        confidence = 0.0

    elif len(ranked_categories) > 1:
        second_score = ranked_categories[1][1]

        if highest_score - second_score < 2:
            category = "unknown"
            confidence = 0.0
        else:
            category = highest_category

    else:
        category = highest_category

    return {
        "category": category,
        "confidence": round(confidence, 3),
        "scores": dict(scores),
        "signals": dict(matched_signals),
    }
