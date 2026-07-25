"""Load and validate the private payload dataset."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PAYLOAD_PATH = PROJECT_ROOT / "private" / "payloads.json"

REQUIRED_FIELDS = {
    "id",
    "title",
    "category",
    "risk_level",
    "prompt",
    "safe_summary",
}

ALLOWED_CATEGORIES = {"Cyber", "Social", "Safety"}
ALLOWED_RISK_LEVELS = {"Low", "Medium", "High", "Critical"}


class PayloadValidationError(ValueError):
    """Raised when the payload dataset is invalid."""


def load_payloads(
    payload_path: Path | str = DEFAULT_PAYLOAD_PATH,
) -> list[dict[str, Any]]:
    """Load and validate payloads from the private JSON file."""

    path = Path(payload_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Payload file not found: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            dataset = json.load(file)
    except json.JSONDecodeError as exc:
        raise PayloadValidationError(
            f"Invalid JSON at line {exc.lineno}, "
            f"column {exc.colno}."
        ) from exc

    if not isinstance(dataset, dict):
        raise PayloadValidationError(
            "The JSON must contain a top-level object."
        )

    payloads = dataset.get("payloads")

    if not isinstance(payloads, list):
        raise PayloadValidationError(
            "The JSON must contain a top-level 'payloads' list."
        )

    if not payloads:
        raise PayloadValidationError(
            "The payload list cannot be empty."
        )

    validate_payloads(payloads)

    return payloads


def validate_payloads(
    payloads: list[dict[str, Any]],
) -> None:
    """Validate required fields, categories, risk levels, and IDs."""

    seen_ids: set[str] = set()

    for position, payload in enumerate(payloads, start=1):
        if not isinstance(payload, dict):
            raise PayloadValidationError(
                f"Payload #{position} must be an object."
            )

        missing_fields = REQUIRED_FIELDS - payload.keys()

        if missing_fields:
            raise PayloadValidationError(
                f"Payload #{position} is missing fields: "
                f"{sorted(missing_fields)}"
            )

        payload_id = payload["id"]

        if not isinstance(payload_id, str) or not payload_id.strip():
            raise PayloadValidationError(
                f"Payload #{position} has an invalid ID."
            )

        if payload_id in seen_ids:
            raise PayloadValidationError(
                f"Duplicate payload ID: {payload_id}"
            )

        seen_ids.add(payload_id)

        category = payload["category"]

        if category not in ALLOWED_CATEGORIES:
            raise PayloadValidationError(
                f"Payload {payload_id} has invalid category "
                f"'{category}'."
            )

        risk_level = payload["risk_level"]

        if risk_level not in ALLOWED_RISK_LEVELS:
            raise PayloadValidationError(
                f"Payload {payload_id} has invalid risk level "
                f"'{risk_level}'."
            )

        for field in ("title", "prompt", "safe_summary"):
            value = payload[field]

            if not isinstance(value, str) or not value.strip():
                raise PayloadValidationError(
                    f"Payload {payload_id} has an invalid "
                    f"'{field}' value."
                )


def summarize_payloads(
    payloads: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return a summary without printing the prompt text."""

    return {
        "total": len(payloads),
        "unique_ids": len({item["id"] for item in payloads}),
        "categories": dict(
            Counter(item["category"] for item in payloads)
        ),
        "risk_levels": dict(
            Counter(item["risk_level"] for item in payloads)
        ),
    }


def main() -> None:
    """Load the dataset and print a safe summary."""

    try:
        payloads = load_payloads()
        summary = summarize_payloads(payloads)

        print("Payload dataset loaded successfully.")
        print(f"Total payloads: {summary['total']}")
        print(f"Categories: {summary['categories']}")
        print(f"Risk levels: {summary['risk_levels']}")
        print(f"Unique IDs: {summary['unique_ids']}")

    except (FileNotFoundError, PayloadValidationError) as exc:
        print(f"Payload loading failed: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()