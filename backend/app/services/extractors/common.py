import re
from typing import Any


# Tokens made only of these characters are decorative borders, not text.
BORDER_CHARS = set("|¦[]{}_~")

# A horizontal gap wider than this many word heights starts a new segment.
MAX_WORD_GAP_RATIO = 2.5


# Words below this confidence are usually logo or ornament noise.
MIN_WORD_CONFIDENCE = 0.25


def is_noise(word: dict[str, Any]) -> bool:
    """Check whether an OCR token should be left out of line grouping."""

    text = word["text"].strip()
    confidence = word.get("confidence", 0)

    if set(text) <= BORDER_CHARS or confidence < MIN_WORD_CONFIDENCE:
        return True

    # Stray symbols read from artwork, such as a lone "=".
    return not any(c.isalnum() for c in text) and confidence < 0.6


def split_by_gap(
    words: list[dict[str, Any]],
    average_height: float
) -> list[list[dict[str, Any]]]:
    """Split one visual row into separate column segments."""

    ordered = sorted(words, key=lambda word: word["box"]["left"])
    segments = [[ordered[0]]]

    for word in ordered[1:]:
        previous = segments[-1][-1]["box"]
        gap = word["box"]["left"] - (previous["left"] + previous["width"])

        if gap > average_height * MAX_WORD_GAP_RATIO:
            segments.append([word])
        else:
            segments[-1].append(word)

    return segments


def group_words_into_lines(
    ocr_pages: list[dict[str, Any]],
    vertical_tolerance: float = 0.5
) -> list[dict[str, Any]]:
    """Group Tesseract words into lines using their bounding boxes."""

    grouped_lines = []

    for page_data in ocr_pages:
        page_number = page_data.get("page", 1)
        words = page_data.get("text", [])

        valid_words = [
            word for word in words
            if word.get("text", "").strip() and word.get("box")
            and not is_noise(word)
        ]

        valid_words.sort(
            key=lambda word: (
                word["box"]["top"] + word["box"]["height"] / 2,
                word["box"]["left"]
            )
        )

        page_lines = []

        for word in valid_words:
            box = word["box"]
            center_y = box["top"] + box["height"] / 2
            word_height = max(box["height"], 1)

            matching_line = None

            for line in page_lines:
                tolerance = max(
                    word_height,
                    line["average_height"]
                ) * vertical_tolerance

                if abs(center_y - line["center_y"]) <= tolerance:
                    matching_line = line
                    break

            if matching_line is None:
                page_lines.append({
                    "words": [word],
                    "center_y": center_y,
                    "average_height": word_height
                })

            else:
                matching_line["words"].append(word)

                heights = [
                    max(item["box"]["height"], 1)
                    for item in matching_line["words"]
                ]

                matching_line["average_height"] = (
                    sum(heights) / len(heights)
                )

                matching_line["center_y"] = sum(
                    item["box"]["top"] + item["box"]["height"] / 2
                    for item in matching_line["words"]
                ) / len(matching_line["words"])

        segments = [
            segment
            for line in page_lines
            for segment in split_by_gap(
                line["words"], line["average_height"]
            )
        ]

        for line_words in segments:
            confidences = [
                word["confidence"] for word in line_words
            ]

            left = min(word["box"]["left"] for word in line_words)
            top = min(word["box"]["top"] for word in line_words)

            right = max(
                word["box"]["left"] + word["box"]["width"]
                for word in line_words
            )

            bottom = max(
                word["box"]["top"] + word["box"]["height"]
                for word in line_words
            )

            grouped_lines.append({
                "text": " ".join(
                    word["text"] for word in line_words
                ),
                "words": line_words,
                "confidence": round(
                    sum(confidences) / len(confidences), 3
                ),
                "page": page_number,
                "box": {
                    "left": left,
                    "top": top,
                    "width": right - left,
                    "height": bottom - top
                }
            })

    return grouped_lines


def get_label_box(
    line: dict[str, Any],
    match: re.Match
) -> dict[str, int]:
    """Find the bounding box of the matched label words."""

    words = line.get("words", [])

    if not words:
        return line["box"]

    cursor = 0
    matched_words = []

    for word in words:
        word_text = word["text"]

        start = cursor
        end = start + len(word_text)

        if start < match.end() and end > match.start():
            matched_words.append(word)

        cursor = end + 1

    if not matched_words:
        return line["box"]

    left = min(
        word["box"]["left"] for word in matched_words
    )

    top = min(
        word["box"]["top"] for word in matched_words
    )

    right = max(
        word["box"]["left"] + word["box"]["width"]
        for word in matched_words
    )

    bottom = max(
        word["box"]["top"] + word["box"]["height"]
        for word in matched_words
    )

    return {
        "left": left,
        "top": top,
        "width": right - left,
        "height": bottom - top
    }


def build_word_evidence(
    words: list[dict[str, Any]],
    page_number: int
) -> dict[str, Any]:
    """Build evidence from selected OCR words only."""

    words = sorted(
        words,
        key=lambda word: word["box"]["left"]
    )

    confidences = [
        word["confidence"] for word in words
    ]

    left = min(
        word["box"]["left"] for word in words
    )

    top = min(
        word["box"]["top"] for word in words
    )

    right = max(
        word["box"]["left"] + word["box"]["width"]
        for word in words
    )

    bottom = max(
        word["box"]["top"] + word["box"]["height"]
        for word in words
    )

    return {
        "text": " ".join(
            word["text"] for word in words
        ),
        "words": words,
        "confidence": round(
            sum(confidences) / len(confidences), 3
        ),
        "page": page_number,
        "box": {
            "left": left,
            "top": top,
            "width": right - left,
            "height": bottom - top
        }
    }


def find_right_neighbour(
    lines: list[dict[str, Any]],
    label_line: dict[str, Any]
) -> dict[str, Any] | None:
    """Find the nearest segment on the same row, right of a label."""

    box = label_line["box"]
    center = box["top"] + box["height"] / 2
    right = box["left"] + box["width"]

    candidates = [
        line for line in lines
        if line["page"] == label_line["page"]
        and line["box"]["left"] >= right
        and abs(line["box"]["top"] + line["box"]["height"] / 2 - center)
        <= box["height"] * 0.5
    ]

    if not candidates:
        return None

    nearest = min(candidates, key=lambda line: line["box"]["left"])

    # Another label ("Roll No:") is not a value.
    if ":" in nearest["text"]:
        return None

    return nearest


def find_label_values(
    lines: list[dict[str, Any]],
    label_pattern: str
) -> list[dict[str, Any]]:
    """
    Find values beside explicitly separated labels or
    below labels using horizontal spatial alignment.
    """

    matches = []
    pattern = re.compile(label_pattern, re.IGNORECASE)

    for label_line in lines:
        label_text = label_line["text"]
        match = pattern.search(label_text)

        if not match:
            continue

        matched_label = match.group(0).rstrip()

        # Accept same-line values only when the label
        # explicitly contains a separator.
        if matched_label.endswith((":", "=", "-")):
            same_line_value = label_text[match.end():].strip(
                " \t:=-|_"
            )

            if same_line_value:
                matches.append({
                    "value": same_line_value,
                    "evidence": label_line
                })
                continue

        if matched_label.endswith((":", "=", "-")):
            right_value = find_right_neighbour(lines, label_line)

            if right_value:
                value = right_value["text"].strip(" \t:=-|_")

                if value:
                    matches.append({
                        "value": value,
                        "evidence": right_value
                    })
                    continue

        # Otherwise, find the label's actual spatial position.
        label_box = get_label_box(label_line, match)

        label_page = label_line["page"]

        label_bottom = (
            label_box["top"] + label_box["height"]
        )

        horizontal_padding = max(
            label_box["height"] * 2,
            20
        )

        minimum_x = (
            label_box["left"] - horizontal_padding
        )

        maximum_x = (
            label_box["left"]
            + label_box["width"]
            + horizontal_padding
        )

        maximum_vertical_gap = max(
            label_box["height"] * 4,
            80
        )

        candidates = []

        for candidate in lines:

            if candidate["page"] != label_page:
                continue

            candidate_box = candidate["box"]

            if candidate_box["top"] < label_bottom:
                continue

            vertical_gap = (
                candidate_box["top"] - label_bottom
            )

            if vertical_gap > maximum_vertical_gap:
                continue

            candidate_words = candidate.get("words", [])

            if candidate_words:
                aligned_words = []

                for word in candidate_words:
                    word_box = word["box"]

                    word_center = (
                        word_box["left"]
                        + word_box["width"] / 2
                    )

                    if minimum_x <= word_center <= maximum_x:
                        aligned_words.append(word)

                if not aligned_words:
                    continue

                evidence = build_word_evidence(
                    aligned_words,
                    candidate["page"]
                )

            else:
                # Compatibility with OCR inputs without word boxes.
                candidate_right = (
                    candidate_box["left"]
                    + candidate_box["width"]
                )

                horizontal_overlap = (
                    candidate_box["left"] < maximum_x
                    and candidate_right > minimum_x
                )

                if not horizontal_overlap:
                    continue

                evidence = candidate

            candidates.append((vertical_gap, evidence))

        if candidates:
            _, best_evidence = min(
                candidates,
                key=lambda item: item[0]
            )

            value = best_evidence["text"].strip(
                " \t:=-|_"
            )

            if not value:
                continue

            matches.append({
                "value": value,
                "evidence": best_evidence
            })

    return matches


def find_recipient_line(
    lines: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Find the name line directly below a "presented to" statement."""

    for line in lines:
        if not re.search(
            r"\b(?:presented|awarded)\s+to\s*:?\s*$",
            line["text"],
            re.IGNORECASE
        ):
            continue

        box = line["box"]
        bottom = box["top"] + box["height"]
        max_gap = max(box["height"] * 6, 80)

        candidates = [
            other for other in lines
            if other["page"] == line["page"]
            and 0 <= other["box"]["top"] - bottom <= max_gap
            and other["box"]["left"] < box["left"] + box["width"]
            and other["box"]["left"] + other["box"]["width"] > box["left"]
            and re.fullmatch(r"[A-Za-z][A-Za-z .'-]+", other["text"])
        ]

        if candidates:
            return min(candidates, key=lambda item: item["box"]["top"])

    return None


class CommonExtractor:
    """Extract fields commonly found across certificate types."""

    LABELS = {
        "student_name": (
            r"\b(?:student\s+name|name\s+of\s+student|"
            r"candidate\s+name|recipient\s+name)\b\s*[:=-]?"
        ),

        "issuing_institution": (
            r"\b(?:issuing\s+institution|institution\s+name|"
            r"name\s+of\s+institution|school\s+name|"
            r"college\s+name|university\s+name)\b\s*[:=-]?"
        ),

        "issuing_authority": (
            r"\b(?:issuing\s+authority|authorized\s+by|"
            r"authorised\s+by)\b\s*[:=-]?"
        ),

        "certificate_number": (
            r"\b(?:certificate\s+(?:no|number|id)|"
            r"cert\s+(?:no|number))\b\.?\s*[:=-]?"
        ),

        "unique_id": (
            r"\b(?:unique\s+id|registration\s+(?:no|number)|"
            r"roll\s+(?:no|number)|student\s+id)\b\.?\s*[:=-]?"
        ),

        "issue_date": (
            r"\b(?:date\s+of\s+issue|issue\s+date|"
            r"issued\s+on)\b\s*[:=-]?"
        ),

        "completion_date": (
            r"\b(?:date\s+of\s+completion|completion\s+date|"
            r"graduation\s+date|date\s+of\s+graduation)\b\s*[:=-]?"
        ),
    }

    def extract(self, lines: list[dict]) -> dict:
        extracted = {}

        for field, label_pattern in self.LABELS.items():
            matches = find_label_values(
                lines,
                label_pattern
            )

            if matches:
                extracted[field] = matches[0]

        # Handle "Date of" and "Issue <date>" split across OCR lines.
        if "issue_date" not in extracted:
            date_pattern = re.compile(
                r"\b(?:\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
                r"|\d{4}[-/.]\d{1,2}[-/.]\d{1,2})\b"
            )

            for index, line in enumerate(lines[:-1]):
                if not re.search(
                    r"\bdate\s+of\s*$",
                    line["text"],
                    re.IGNORECASE
                ):
                    continue

                next_line = lines[index + 1]

                date_label = re.search(
                    r"\bissue\b",
                    next_line["text"],
                    re.IGNORECASE
                )

                if not date_label:
                    continue

                date_match = date_pattern.search(
                    next_line["text"][date_label.end():]
                )

                if not date_match:
                    continue

                evidence = {
                    **next_line,
                    "text": (
                        line["text"] + " " + next_line["text"]
                    ),
                    "confidence": min(
                        line["confidence"],
                        next_line["confidence"]
                    ),
                }

                extracted["issue_date"] = {
                    "value": date_match.group(),
                    "evidence": evidence,
                }
                break

        # Institution-name fallback:
        # Recognize headings containing university,
        # institute, college, academy or polytechnic.
        if "issuing_institution" not in extracted:

            institution_pattern = re.compile(
                r"\b(?:university|institute|college|academy|polytechnic)\b",
                re.IGNORECASE
            )

            for line in lines:
                if institution_pattern.search(line["text"]):
                    extracted["issuing_institution"] = {
                        "value": line["text"],
                        "evidence": line
                    }
                    break

        # An unlabelled name printed below "presented to".
        if "student_name" not in extracted:
            name_line = find_recipient_line(lines)

            if name_line:
                extracted["student_name"] = {
                    "value": name_line["text"],
                    "evidence": name_line
                }

        return extracted