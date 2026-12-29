
import re
from typing import Any


class AcademicExtractor:
    """Extract fields specific to academic certificates."""

    LABELS = {
        "qualification_or_course": (
            r"\b(?:qualification|course\s+(?:name|title)|"
            r"programme\s+(?:name|title)|program\s+(?:name|title)|"
            r"speciali[sz]ation)\b\s*[:=-]?"
        ),
        "grade_or_marks": (
            r"\b(?:CGPA|GPA|percentage|aggregate|"
            r"total\s+marks|marks\s+obtained)\b\s*[:=-]?"
        ),
    }

    @staticmethod
    def find_next_line(
        lines: list[dict[str, Any]],
        source_line: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Find the closest line immediately below a source line."""

        source_box = source_line["box"]

        source_bottom = (
            source_box["top"] + source_box["height"]
        )

        max_gap = max(
            source_box["height"] * 3,
            100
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

            if vertical_gap > max_gap:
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

        # 1. Extract explicitly labelled academic fields.
        from app.services.extractors.common import find_label_values

        for field, label_pattern in self.LABELS.items():
            matches = find_label_values(
                lines,
                label_pattern
            )

            if matches:
                extracted[field] = matches[0]

        # 2. Extract student name following "certify that".
        for line in lines:
            if re.search(
                r"\bcertify\s+that\b",
                line["text"],
                re.IGNORECASE
            ):
                name_line = self.find_next_line(
                    lines,
                    line
                )

                if name_line:
                    extracted["student_name"] = {
                        "value": name_line["text"],
                        "evidence": name_line
                    }

                break

        # 3. Extract the qualification following
        # "requirements for the degree of".
        for line in lines:
            if re.search(
                r"requirements\s+for\s+the\s+degree\s+of\s*$",
                line["text"],
                re.IGNORECASE
            ):
                qualification_line = self.find_next_line(
                    lines,
                    line
                )

                if qualification_line:
                    extracted["qualification_or_course"] = {
                        "value": qualification_line["text"],
                        "evidence": qualification_line
                    }

                break

        # 4. Extract a numeric GPA from sentence-style text.
        gpa_pattern = re.compile(
            r"\b(?:cumulative\s+)?"
            r"(?:grade\s+point\s+average|CGPA|GPA)"
            r"\s*(?:of|:|=)?\s*"
            r"(\d+(?:\.\d+)?"
            r"(?:\s*/\s*\d+(?:\.\d+)?)?)",
            re.IGNORECASE
        )

        for line in lines:
            match = gpa_pattern.search(line["text"])

            if match:
                extracted["grade_or_marks"] = {
                    "value": match.group(1).strip(),
                    "evidence": line
                }
                break

        return extracted
