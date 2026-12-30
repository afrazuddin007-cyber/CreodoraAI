
import re
from typing import Any


class AchievementExtractor:
    """Extract fields from awards and achievement certificates."""

    def extract(
        self,
        lines: list[dict[str, Any]]
    ) -> dict:

        extracted = {}

        for index, line in enumerate(lines):
            text = line["text"]

            # 1. Team name.
            match = re.search(
                r"\bTeam\s*:\s*(.+)",
                text,
                re.IGNORECASE
            )

            if match:
                extracted["team_name"] = {
                    "value": match.group(1).strip(),
                    "evidence": line
                }

            # 2. Position or rank.
            match = re.search(
                r"\bsecuring\s+"
                r"(First|Second|Third|\d+(?:st|nd|rd|th))"
                r"\s+Place\b",
                text,
                re.IGNORECASE
            )

            if match:
                position = match.group(1) + " Place"

                extracted["position_or_rank"] = {
                    "value": position,
                    "evidence": line
                }

                extracted["achievement_title"] = {
                    "value": position,
                    "evidence": line
                }

            # 3. Project title on the line following
            # the phrase "with the project".
            if re.search(
                r"\bwith\s+the\s+project\s*$",
                text,
                re.IGNORECASE
            ):
                if index + 1 < len(lines):
                    next_line = lines[index + 1]

                    if next_line["page"] == line["page"]:
                        project_title = next_line["text"].strip(
                            " \t\"'“”"
                        )

                        if project_title:
                            extracted["project_or_event"] = {
                                "value": project_title,
                                "evidence": next_line
                            }

            # 4. Event name.
            match = re.search(
                r"\bat\s+(.+)",
                text,
                re.IGNORECASE
            )

            if match:
                event_name = match.group(1).strip()

                if re.search(
                    r"\bhackathon\b|\bcompetition\b|\bcontest\b",
                    event_name,
                    re.IGNORECASE
                ):
                    extracted["event_name"] = {
                        "value": event_name,
                        "evidence": line
                    }

            # 5. Issuing organization / organizer.
            match = re.search(
                r"\b(?:organized|organised)\s+by\s+(.+)",
                text,
                re.IGNORECASE
            )

            if match:
                organizer = match.group(1).strip()

                extracted["issuing_institution"] = {
                    "value": organizer,
                    "evidence": line
                }

            # Event named after "participating in".
            match = re.search(
                r"\bparticipat(?:ing|ed)\s+in\s+(?:the\s+)?([^,.]+)",
                text,
                re.IGNORECASE
            )

            if match:
                extracted["event_name"] = {
                    "value": match.group(1).strip(),
                    "evidence": line
                }

            if re.search(
                r"\bcertificate\s+of\s+participation\b",
                text,
                re.IGNORECASE
            ):
                extracted["certificate_title"] = {
                    "value": "Certificate of Participation",
                    "evidence": line
                }

            # 6. Achievement certificate heading.
            if re.search(
                r"\bcertificate\s+of\s+achievement\b",
                text,
                re.IGNORECASE
            ):
                extracted["certificate_title"] = {
                    "value": "Certificate of Achievement",
                    "evidence": line
                }

        return extracted
