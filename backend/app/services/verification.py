import re
from typing import Any

# Characters OCR commonly confuses. Folding both sides lets "lyer" match
# "Iyer" as a CLOSE match (human review) while "Iyar" stays a mismatch.
CONFUSABLE = str.maketrans({
    "l": "i", "1": "i", "|": "i",
    "0": "o", "5": "s", "8": "b", "2": "z",
    "q": "g", "9": "g",
})

PUBLIC_ID_IN_TEXT = re.compile(
    r"\bCS[-\s]?([A-Z0-9]{5})[-\s]?([A-Z0-9]{5})\b", re.IGNORECASE
)

FIELD_LABELS = {
    "holder_name": "Holder name",
    "issuer_name": "Issuer",
    "certificate_number": "Certificate number",
    "event_name": "Event",
    "certificate_title": "Certificate title",
    "issue_date": "Issue date",
}


def squash(value: str) -> str:
    value = re.sub(r"[^\w\s]", " ", value.casefold())

    return re.sub(r"\s+", " ", value).strip()


def fold(value: str) -> str:
    folded = squash(value).translate(CONFUSABLE).replace(" ", "")

    # Letter pairs OCR often merges or splits: "rn" vs "m", "vv" vs "w".
    return folded.replace("rn", "m").replace("vv", "w")


def alnum(value: str) -> str:
    return re.sub(r"[^0-9a-z]", "", value.casefold())


def result(field, registered, found, outcome) -> dict[str, Any]:
    return {
        "field": field,
        "label": FIELD_LABELS[field],
        "registered": registered,
        "found": found,
        "result": outcome,
    }


def check_text(field, registered, extracted_value, ctx) -> dict | None:
    """match / close / mismatch / not_found for a free-text field."""

    if not registered or not squash(registered):
        return None

    reg = squash(registered)

    if f" {reg} " in f" {ctx['squashed']} ":
        return result(field, registered, registered, "match")

    folded = fold(registered)

    if len(folded) >= 4 and folded in ctx["folded"]:
        return result(field, registered, extracted_value, "close")

    if extracted_value:
        return result(field, registered, extracted_value, "mismatch")

    return result(field, registered, None, "not_found")


def check_number(registered, extracted_value, ctx) -> dict | None:
    if not registered or not alnum(registered):
        return None

    reg = alnum(registered)

    if reg in ctx["tokens"]:
        return result("certificate_number", registered, registered, "match")

    folded = reg.translate(CONFUSABLE)

    if folded in {t.translate(CONFUSABLE) for t in ctx["tokens"]}:
        return result(
            "certificate_number", registered, extracted_value, "close"
        )

    if extracted_value and alnum(extracted_value):
        return result(
            "certificate_number", registered, extracted_value, "mismatch"
        )

    return result("certificate_number", registered, None, "not_found")


def check_date(registered, extracted_iso) -> dict | None:
    if not registered:
        return None

    if not extracted_iso:
        return result("issue_date", registered, None, "not_found")

    outcome = "match" if registered == extracted_iso else "mismatch"

    return result("issue_date", registered, extracted_iso, outcome)


def build_context(raw_text: str, extracted: dict[str, Any]) -> dict:
    return {
        "raw": raw_text,
        "squashed": squash(raw_text),
        "folded": fold(raw_text),
        "tokens": {alnum(t) for t in raw_text.split() if alnum(t)},
        "extracted": extracted,
        "public_ids": {
            f"CS-{a.upper()}-{b.upper()}"
            for a, b in PUBLIC_ID_IN_TEXT.findall(raw_text)
        },
    }


def evaluate_record(record: dict, ctx: dict) -> dict | None:
    """Compare one registered record with the uploaded certificate."""

    ex = ctx["extracted"]

    checks = [
        check_text(
            "holder_name", record.get("holder_name"),
            ex.get("holder_name"), ctx
        ),
        check_text(
            "issuer_name", record.get("issuer_name"),
            ex.get("issuer_name"), ctx
        ),
        check_number(
            record.get("certificate_number"),
            ex.get("certificate_number"), ctx
        ),
        check_text(
            "event_name", record.get("event_name"),
            ex.get("event_name"), ctx
        ),
        check_text(
            "certificate_title", record.get("certificate_title"),
            ex.get("certificate_title"), ctx
        ),
        check_date(record.get("issue_date"), ex.get("issue_date")),
    ]

    comparisons = [item for item in checks if item]

    def found(field):
        return any(
            c["field"] == field and c["result"] in ("match", "close")
            for c in comparisons
        )

    strong = (
        record["public_id"] in ctx["public_ids"]
        or (bool(record.get("certificate_number"))
            and found("certificate_number"))
    )

    weak = found("issuer_name") and (
        found("holder_name") or found("event_name")
        or found("certificate_title")
    )

    if not (strong or weak):
        return None

    return {
        "record": record,
        "strong": strong,
        "comparisons": comparisons,
        "score": sum(
            1 for c in comparisons if c["result"] in ("match", "close")
        ),
    }


def decide(candidate: dict) -> tuple[str, list[str]]:
    """Turn a comparison into a status and human-readable reasons."""

    record = candidate["record"]
    comparisons = candidate["comparisons"]

    reasons = []

    for item in comparisons:
        if item["result"] == "mismatch":
            reasons.append(
                f"{item['label']}: registered '{item['registered']}', "
                f"certificate shows '{item['found']}'."
            )
        elif item["result"] == "close":
            reasons.append(
                f"{item['label']}: nearly identical to the registered "
                f"'{item['registered']}' (possible OCR misreading)."
            )
        elif item["result"] == "not_found" and item["field"] != "issue_date":
            reasons.append(
                f"{item['label']}: registered '{item['registered']}' "
                "could not be located on the certificate."
            )

    if record.get("status") == "revoked":
        return "revoked", [
            "The issuer has revoked this certificate."
        ] + reasons

    outcomes = {c["result"] for c in comparisons}
    unclear = bool(
        outcomes & {"close"}
        or any(
            c["result"] == "not_found" and c["field"] != "issue_date"
            for c in comparisons
        )
    )

    if "mismatch" in outcomes:
        if candidate["strong"]:
            return "mismatch", reasons

        reasons.append(
            "No certificate number or ID was matched, so an edited "
            "certificate cannot be told apart from a different recipient."
        )

        return "needs_review", reasons

    if unclear:
        return "needs_review", reasons

    if candidate["strong"]:
        reasons.append(
            "All registered details match. The file itself differs from "
            "the registered file, which is normal for a re-saved copy "
            "or screenshot."
        )
    else:
        reasons.append(
            "Issuer and details match a registered record, but no "
            "certificate number or ID was matched."
        )

    return "record_matched", reasons


def verify_against_records(
    records: list[dict],
    raw_text: str,
    extracted: dict[str, Any],
) -> dict[str, Any]:
    """Find the best registered record and decide the status."""

    ctx = build_context(raw_text, extracted)

    candidates = [
        c for c in (evaluate_record(r, ctx) for r in records) if c
    ]

    if not candidates:
        return {
            "status": "unverifiable",
            "record": None,
            "comparisons": [],
            "reasons": [
                "No registered record matches this certificate. "
                "This does not mean it is fake, only that nothing "
                "trusted is available to confirm it."
            ],
        }

    best = max(candidates, key=lambda c: (c["strong"], c["score"]))
    status, reasons = decide(best)

    return {
        "status": status,
        "record": best["record"],
        "comparisons": best["comparisons"],
        "reasons": reasons,
    }
