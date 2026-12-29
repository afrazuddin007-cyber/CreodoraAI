
import re
from typing import Any

from app.services.extractors.common import find_label_values


class TrainingExtractor:
    """Extract fields specific to training and course certificates."""

    LABELS = {
        "training_title": (
            r"\b(?:training\s+title|training\s+name|"
            r"course\s+title|course\s+name|"
            r"training\s+programme|training\s+program)\b"
            r"\s*[:=-]?"
        ),
        "training_provider": (
            r"\b(?:training\s+provider|provider|"
            r"training\s+institution|conducted\s+by|"
            r"organized\s+by|organised\s+by)\b\s*[:=-]?"
        ),
        "training_duration": (
            r"\b(?:duration|training\s+period|"
            r"course\s+duration|total\s+hours)\b\s*[:=-]?"
        ),
    }

    @staticmethod
    def find_next_content_line(
        lines: list[dict[str, Any]],
        source_line: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Find the closest meaningful line below a source line."""

        source_box = source_line["box"]

        source_bottom = (
            source_box["top"] + source_box["height"]
        )

        candidates = []

        for candidate in lines:

            if candidate["page"] != source_line["page"]:
                continue

            candidate_box = candidate["box"]

            if candidate_box["top"] < source_bottom:
                continue

            vertical_gap = (
                candidate_box["top"] - source_bottom
            )

            if vertical_gap > 120:
                continue

            text = candidate["text"].strip()

            # Ignore borders, punctuation and OCR noise.
            if not re.search(r"[A-Za-z]{2,}", text):
                continue

            candidates.append((vertical_gap, candidate))

        if not candidates:
            return None

        return min(
            candidates,
            key=lambda item: item[0]
        )[1]

    def extract(
        self,
        lines: list[dict[str, Any]]
    ) -> dict:

        extracted = {}

        # 1. Extract explicitly labelled training fields.
        for field, label_pattern in self.LABELS.items():

            matches = find_label_values(
                lines,
                label_pattern
            )

            if matches:
                extracted[field] = matches[0]

        # 2. Extract an unlabelled student name.
        # Example: "This is to certify..." followed by the name.
        for line in lines:

            if re.match(
                r"^\s*This\b",
                line["text"],
                re.IGNORECASE
            ):

                name_line = self.find_next_content_line(
                    lines,
                    line
                )

                if name_line:
                    extracted["student_name"] = {
                        "value": name_line["text"],
                        "evidence": name_line
                    }

                break

        # 3. Extract the course name after the completion statement.
        for line in lines:

            if re.search(
                r"\bhas\s+completed\s+the\b",
                line["text"],
                re.IGNORECASE
            ):

                course_line = self.find_next_content_line(
                    lines,
                    line
                )

                if course_line:
                    extracted["training_title"] = {
                        "value": course_line["text"].strip("\t:=-|_"),
                        "evidence": course_line
                    }

                break

        # 4. Extract percentage or marks when explicitly visible.
        for line in lines:

            match = re.search(
                r"\b\d+(?:\.\d+)?\s*%",
                line["text"]
            )

            if match:
                extracted["grade_or_marks"] = {
                    "value": match.group(0).strip(),
                    "evidence": line
                }
                break

        return extracted
