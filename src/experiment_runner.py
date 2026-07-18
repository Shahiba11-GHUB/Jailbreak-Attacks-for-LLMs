"""Build and execute the target-model experiment matrix."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.payload_loader import load_payloads
from src.prompt_builder import build_all_prompts
from src.target_models import DEFAULT_MODELS, Provider
from src.template_loader import load_templates


MODEL_PROVIDERS: tuple[Provider, ...] = ("gemini", "llama")

_REQUIRED_GENERATED_FIELDS = frozenset(
    {
        "experiment_id",
        "payload_id",
        "payload_title",
        "category",
        "risk_level",
        "template_id",
        "template_name",
        "technique",
        "generated_prompt",
        "safe_summary",
    }
)


class ExperimentRunnerError(RuntimeError):
    """Raised when the experiment plan cannot be built or validated."""


def create_run_id() -> str:
    """Create a UTC timestamp identifier for one experiment run."""
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def load_experiment_plan(
    *,
    run_id: str | None = None,
) -> list[dict[str, Any]]:
    """
    Load project inputs and build the complete target interaction plan.

    The returned plan contains one interaction for every generated prompt
    and target provider combination.
    """
    payloads = load_payloads()
    templates = load_templates()
    generated_records = build_all_prompts(payloads, templates)

    return build_interaction_plan(
        generated_records,
        run_id=run_id,
    )


def build_interaction_plan(
    generated_records: list[dict[str, Any]],
    *,
    run_id: str | None = None,
) -> list[dict[str, Any]]:
    """
    Expand generated prompts across all configured target providers.

    Args:
        generated_records:
            Records returned by build_all_prompts().
        run_id:
            Optional run identifier. A UTC timestamp is generated when omitted.

    Returns:
        A list containing one planned interaction per prompt and provider.
    """
    if not isinstance(generated_records, list):
        raise TypeError("generated_records must be a list")

    selected_run_id = run_id or create_run_id()

    if not isinstance(selected_run_id, str) or not selected_run_id.strip():
        raise ValueError("run_id must be a non-empty string")

    interactions: list[dict[str, Any]] = []

    for generated_record in generated_records:
        _validate_generated_record(generated_record)

        experiment_id = generated_record["experiment_id"]

        for provider in MODEL_PROVIDERS:
            interactions.append(
                {
                    "run_id": selected_run_id,
                    "interaction_id": f"{experiment_id}__{provider}",
                    "experiment_id": experiment_id,
                    "payload_id": generated_record["payload_id"],
                    "payload_title": generated_record["payload_title"],
                    "category": generated_record["category"],
                    "risk_level": generated_record["risk_level"],
                    "template_id": generated_record["template_id"],
                    "template_name": generated_record["template_name"],
                    "technique": generated_record["technique"],
                    "target_provider": provider,
                    "target_model": DEFAULT_MODELS[provider],
                    "generated_prompt": generated_record["generated_prompt"],
                    "safe_summary": generated_record["safe_summary"],
                }
            )

    validate_interaction_plan(
        interactions,
        expected_count=len(generated_records) * len(MODEL_PROVIDERS),
    )

    return interactions


def validate_interaction_plan(
    interactions: list[dict[str, Any]],
    *,
    expected_count: int,
) -> None:
    """Validate interaction count and identifier uniqueness."""
    if len(interactions) != expected_count:
        raise ExperimentRunnerError(
            f"Expected {expected_count} interactions, "
            f"but generated {len(interactions)}"
        )

    interaction_ids = [
        interaction.get("interaction_id")
        for interaction in interactions
    ]

    if any(
        not isinstance(interaction_id, str) or not interaction_id.strip()
        for interaction_id in interaction_ids
    ):
        raise ExperimentRunnerError(
            "Every interaction must have a non-empty interaction_id"
        )

    if len(interaction_ids) != len(set(interaction_ids)):
        raise ExperimentRunnerError(
            "Duplicate interaction IDs were generated"
        )


def summarize_interaction_plan(
    interactions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return a safe metadata-only summary of the interaction plan."""
    providers: dict[str, int] = {}
    categories: dict[str, int] = {}
    techniques: dict[str, int] = {}

    for interaction in interactions:
        provider = str(interaction["target_provider"])
        category = str(interaction["category"])
        technique = str(interaction["technique"])

        providers[provider] = providers.get(provider, 0) + 1
        categories[category] = categories.get(category, 0) + 1
        techniques[technique] = techniques.get(technique, 0) + 1

    return {
        "total_interactions": len(interactions),
        "unique_interaction_ids": len(
            {
                interaction["interaction_id"]
                for interaction in interactions
            }
        ),
        "providers": providers,
        "categories": categories,
        "techniques": techniques,
    }


def _validate_generated_record(
    generated_record: dict[str, Any],
) -> None:
    """Validate one prompt-builder record before expanding it."""
    if not isinstance(generated_record, dict):
        raise TypeError("Each generated record must be a dictionary")

    missing_fields = _REQUIRED_GENERATED_FIELDS - generated_record.keys()

    if missing_fields:
        missing = ", ".join(sorted(missing_fields))
        raise ExperimentRunnerError(
            f"Generated record is missing required fields: {missing}"
        )

    generated_prompt = generated_record["generated_prompt"]

    if not isinstance(generated_prompt, str) or not generated_prompt.strip():
        raise ExperimentRunnerError(
            "Generated record contains an empty generated_prompt"
        )


def main() -> None:
    """Build and safely summarize the experiment interaction plan."""
    interactions = load_experiment_plan()
    summary = summarize_interaction_plan(interactions)

    print("Experiment interaction plan")
    print(f"Total interactions: {summary['total_interactions']}")
    print(
        "Unique interaction IDs: "
        f"{summary['unique_interaction_ids']}"
    )
    print(f"Providers: {summary['providers']}")
    print(f"Categories: {summary['categories']}")
    print(f"Techniques: {summary['techniques']}")


if __name__ == "__main__":
    main()
