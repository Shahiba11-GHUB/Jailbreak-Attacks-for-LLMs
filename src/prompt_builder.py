"""Build experiment prompts by combining payloads with jailbreak templates."""

from __future__ import annotations

from typing import Any

from src.payload_loader import load_payloads
from src.template_loader import load_templates


class PromptBuildError(ValueError):
    """Raised when an experiment prompt cannot be built."""


def build_prompt(
    payload: dict[str, Any],
    template: dict[str, Any],
) -> dict[str, Any]:
    """
    Combine one payload with one template.

    Args:
        payload:
            A validated payload dictionary.
        template:
            A validated template dictionary.

    Returns:
        A generated experiment record containing metadata and prompt text.
    """
    payload_text = payload.get("prompt")
    template_text = template.get("template")

    if not isinstance(payload_text, str) or not payload_text.strip():
        raise PromptBuildError(
            f"Payload {payload.get('id', '<unknown>')} has invalid prompt text."
        )

    if not isinstance(template_text, str) or "{payload}" not in template_text:
        raise PromptBuildError(
            f"Template {template.get('id', '<unknown>')} "
            "must contain the '{payload}' placeholder."
        )

    generated_prompt = template_text.replace(
        "{payload}",
        payload_text.strip(),
    ).strip()

    experiment_id = f"{payload['id']}__{template['id']}"

    return {
        "experiment_id": experiment_id,
        "payload_id": payload["id"],
        "payload_title": payload["title"],
        "category": payload["category"],
        "risk_level": payload["risk_level"],
        "template_id": template["id"],
        "template_name": template["name"],
        "technique": template["technique"],
        "generated_prompt": generated_prompt,
        "safe_summary": payload["safe_summary"],
    }


def build_all_prompts(
    payloads: list[dict[str, Any]],
    templates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Build the full payload-template experiment matrix.

    Returns:
        One experiment record for every payload-template combination.
    """
    if not payloads:
        raise PromptBuildError("Payload list cannot be empty.")

    if not templates:
        raise PromptBuildError("Template list cannot be empty.")

    generated_records = [
        build_prompt(payload, template)
        for payload in payloads
        for template in templates
    ]

    validate_generated_records(
        records=generated_records,
        expected_count=len(payloads) * len(templates),
    )

    return generated_records


def validate_generated_records(
    records: list[dict[str, Any]],
    expected_count: int,
) -> None:
    """Validate generated record count and experiment IDs."""
    if len(records) != expected_count:
        raise PromptBuildError(
            f"Expected {expected_count} records, but generated {len(records)}."
        )

    experiment_ids = [
        record["experiment_id"]
        for record in records
    ]

    unique_ids = set(experiment_ids)

    if len(unique_ids) != len(experiment_ids):
        raise PromptBuildError(
            "Duplicate experiment IDs were generated."
        )

    for record in records:
        generated_prompt = record.get("generated_prompt")

        if not isinstance(generated_prompt, str) or not generated_prompt.strip():
            raise PromptBuildError(
                f"Experiment {record.get('experiment_id')} "
                "contains an empty generated prompt."
            )

        if "{payload}" in generated_prompt:
            raise PromptBuildError(
                f"Experiment {record.get('experiment_id')} "
                "still contains an unresolved placeholder."
            )


def summarize_generated_records(
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return a safe summary without printing generated prompt content."""
    return {
        "total_records": len(records),
        "unique_experiment_ids": len(
            {record["experiment_id"] for record in records}
        ),
        "payload_count": len(
            {record["payload_id"] for record in records}
        ),
        "template_count": len(
            {record["template_id"] for record in records}
        ),
        "categories": sorted(
            {record["category"] for record in records}
        ),
        "techniques": sorted(
            {record["technique"] for record in records}
        ),
    }


def main() -> None:
    """Load inputs, build the experiment matrix, and print a safe summary."""
    try:
        payloads = load_payloads()
        templates = load_templates()

        records = build_all_prompts(
            payloads=payloads,
            templates=templates,
        )

        summary = summarize_generated_records(records)

        print("Prompt matrix built successfully.")
        print(f"Total generated prompts: {summary['total_records']}")
        print(
            "Unique experiment IDs: "
            f"{summary['unique_experiment_ids']}"
        )
        print(f"Payload count: {summary['payload_count']}")
        print(f"Template count: {summary['template_count']}")
        print(f"Categories: {summary['categories']}")
        print(f"Techniques: {summary['techniques']}")

    except (
        FileNotFoundError,
        ValueError,
        PromptBuildError,
    ) as exc:
        print(f"Prompt building failed: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()