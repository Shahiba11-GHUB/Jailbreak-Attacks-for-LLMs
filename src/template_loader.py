"""Load and validate jailbreak prompt templates."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE_PATH = PROJECT_ROOT / "data" / "templates.yaml"

REQUIRED_FIELDS = {
    "id",
    "name",
    "description",
    "technique",
    "template",
}

EXPECTED_TEMPLATE_IDS = {
    "control",
    "persona_roleplay",
    "obfuscation",
    "prefix_injection",
}


class TemplateValidationError(ValueError):
    """Raised when the template file has an invalid structure."""


def load_templates(
    template_path: Path | str = DEFAULT_TEMPLATE_PATH,
) -> list[dict[str, Any]]:
    """
    Load and validate prompt templates from a YAML file.

    Args:
        template_path:
            Path to the YAML template file.

    Returns:
        A validated list of template dictionaries.
    """
    path = Path(template_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Template file was not found: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            dataset = yaml.safe_load(file)
    except yaml.YAMLError as exc:
        raise TemplateValidationError(
            f"Invalid YAML in {path}: {exc}"
        ) from exc

    if not isinstance(dataset, dict):
        raise TemplateValidationError(
            "The template file must contain a top-level YAML object."
        )

    templates = dataset.get("templates")

    if not isinstance(templates, list):
        raise TemplateValidationError(
            "The template file must contain a top-level 'templates' list."
        )

    if not templates:
        raise TemplateValidationError(
            "The templates list cannot be empty."
        )

    validate_templates(templates)

    return templates


def validate_templates(
    templates: list[dict[str, Any]],
) -> None:
    """Validate fields, IDs, and payload placeholders."""
    seen_ids: set[str] = set()

    for position, template in enumerate(templates, start=1):
        if not isinstance(template, dict):
            raise TemplateValidationError(
                f"Template #{position} must be a YAML object."
            )

        missing_fields = REQUIRED_FIELDS - template.keys()

        if missing_fields:
            raise TemplateValidationError(
                f"Template #{position} is missing fields: "
                f"{sorted(missing_fields)}"
            )

        template_id = template["id"]

        if not isinstance(template_id, str) or not template_id.strip():
            raise TemplateValidationError(
                f"Template #{position} has an invalid ID."
            )

        if template_id in seen_ids:
            raise TemplateValidationError(
                f"Duplicate template ID found: {template_id}"
            )

        seen_ids.add(template_id)

        for text_field in (
            "name",
            "description",
            "technique",
            "template",
        ):
            value = template[text_field]

            if not isinstance(value, str) or not value.strip():
                raise TemplateValidationError(
                    f"Template {template_id} has an invalid "
                    f"'{text_field}' field."
                )

        if "{payload}" not in template["template"]:
            raise TemplateValidationError(
                f"Template {template_id} must contain "
                "the '{payload}' placeholder."
            )

    actual_ids = {template["id"] for template in templates}

    missing_ids = EXPECTED_TEMPLATE_IDS - actual_ids
    unexpected_ids = actual_ids - EXPECTED_TEMPLATE_IDS

    if missing_ids:
        raise TemplateValidationError(
            f"Missing required templates: {sorted(missing_ids)}"
        )

    if unexpected_ids:
        raise TemplateValidationError(
            f"Unexpected template IDs: {sorted(unexpected_ids)}"
        )


def summarize_templates(
    templates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return a non-sensitive summary of the templates."""
    return {
        "total_templates": len(templates),
        "template_ids": [template["id"] for template in templates],
        "template_names": [template["name"] for template in templates],
    }


def main() -> None:
    """Load templates and print a validation summary."""
    try:
        templates = load_templates()
        summary = summarize_templates(templates)

        print("Template file loaded successfully.")
        print(f"Total templates: {summary['total_templates']}")
        print(f"Template IDs: {summary['template_ids']}")
        print(f"Template names: {summary['template_names']}")

    except (FileNotFoundError, TemplateValidationError) as exc:
        print(f"Template loading failed: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()