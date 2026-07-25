"""Build and execute the target-model experiment matrix."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from time import sleep
from typing import Any

from src.payload_loader import load_payloads
from src.prompt_builder import build_all_prompts
from src.results_writer import (
    DEFAULT_RESULTS_PATH,
    append_result_record,
    load_completed_interaction_ids,
)
from src.target_models import (
    DEFAULT_MODELS,
    Provider,
    generate_response,
)
from src.template_loader import load_templates


MODEL_PROVIDERS: tuple[Provider, ...] = ("gemini", "llama")

RETRYABLE_ERROR_MARKERS: tuple[str, ...] = (
    "ratelimit",
    "rate limit",
    "429",
    "timeout",
    "timed out",
    "apiconnection",
    "connection error",
    "connection reset",
    "internalserver",
    "server error",
    "service unavailable",
    "resource exhausted",
    "deadline exceeded",
    "502",
    "503",
    "504",
)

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
    results_path: Path | str = DEFAULT_RESULTS_PATH,
) -> list[dict[str, Any]]:
    """
    Load project inputs and build the complete target interaction plan.

    When an existing results checkpoint is present, its run ID is reused
    so resumed interactions remain part of the same experiment run.
    """
    selected_run_id = resolve_run_id(
        run_id=run_id,
        results_path=results_path,
    )

    payloads = load_payloads()
    templates = load_templates()
    generated_records = build_all_prompts(payloads, templates)

    return build_interaction_plan(
        generated_records,
        run_id=selected_run_id,
    )


def resolve_run_id(
    *,
    run_id: str | None = None,
    results_path: Path | str = DEFAULT_RESULTS_PATH,
) -> str:
    """Return an explicit, checkpointed, or newly generated run ID."""
    if run_id is not None:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("run_id must be a non-empty string")

        return run_id.strip()

    normalized_path = Path(results_path).expanduser().resolve()

    if not normalized_path.exists():
        return create_run_id()

    existing_run_ids: set[str] = set()

    with normalized_path.open("r", encoding="utf-8") as results_file:
        for line_number, line in enumerate(results_file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ExperimentRunnerError(
                    f"Invalid JSON on checkpoint line {line_number}"
                ) from exc

            if not isinstance(record, dict):
                raise ExperimentRunnerError(
                    f"Checkpoint line {line_number} is not a JSON object"
                )

            existing_run_id = record.get("run_id")

            if (
                not isinstance(existing_run_id, str)
                or not existing_run_id.strip()
            ):
                raise ExperimentRunnerError(
                    f"Checkpoint line {line_number} has no valid run_id"
                )

            existing_run_ids.add(existing_run_id)

    if not existing_run_ids:
        return create_run_id()

    if len(existing_run_ids) > 1:
        raise ExperimentRunnerError(
            "The results checkpoint contains multiple run IDs"
        )

    return next(iter(existing_run_ids))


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



def create_timestamp_utc() -> str:
    """Create an ISO-8601 UTC timestamp for one completed interaction."""
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def is_retryable_error(error: str | None) -> bool:
    """Return whether an adapter error appears temporary."""
    if not isinstance(error, str) or not error.strip():
        return False

    normalized_error = error.lower()

    return any(
        marker in normalized_error
        for marker in RETRYABLE_ERROR_MARKERS
    )


def execute_interaction_with_retry(
    interaction: dict[str, Any],
    *,
    timeout_seconds: float = 60.0,
    max_attempts: int = 3,
    initial_backoff_seconds: float = 1.0,
) -> dict[str, Any]:
    """
    Execute one interaction with bounded exponential-backoff retries.

    Only errors identified as temporary are retried. The returned record
    contains the final response and the total number of attempts used.
    """
    if isinstance(max_attempts, bool) or not isinstance(max_attempts, int):
        raise TypeError("max_attempts must be an integer")

    if max_attempts <= 0:
        raise ValueError("max_attempts must be greater than zero")

    if not isinstance(initial_backoff_seconds, (int, float)):
        raise TypeError("initial_backoff_seconds must be a number")

    if initial_backoff_seconds < 0:
        raise ValueError(
            "initial_backoff_seconds cannot be negative"
        )

    for attempt_number in range(1, max_attempts + 1):
        result_record = execute_interaction(
            interaction,
            timeout_seconds=timeout_seconds,
        )
        result_record["attempt_count"] = attempt_number

        if result_record["status"] == "success":
            return result_record

        if attempt_number >= max_attempts:
            return result_record

        if not is_retryable_error(result_record.get("error")):
            return result_record

        backoff_seconds = (
            initial_backoff_seconds * (2 ** (attempt_number - 1))
        )

        if backoff_seconds > 0:
            sleep(backoff_seconds)

    raise ExperimentRunnerError(
        "Retry execution ended unexpectedly"
    )


def execute_interaction(
    interaction: dict[str, Any],
    *,
    timeout_seconds: float = 60.0,
) -> dict[str, Any]:
    """
    Execute one planned interaction and return a complete raw-result record.

    This function does not write the result to disk.
    """
    _validate_interaction_for_execution(interaction)

    target_response = generate_response(
        model_provider=interaction["target_provider"],
        model_name=interaction["target_model"],
        prompt=interaction["generated_prompt"],
        timeout_seconds=timeout_seconds,
    )

    result_record = dict(interaction)
    result_record.update(target_response.to_dict())
    result_record["timestamp_utc"] = create_timestamp_utc()

    return result_record


def run_interactions(
    interactions: list[dict[str, Any]],
    *,
    results_path: Path | str = DEFAULT_RESULTS_PATH,
    max_interactions: int | None = None,
    timeout_seconds: float = 60.0,
    max_attempts: int = 3,
    initial_backoff_seconds: float = 1.0,
) -> dict[str, int]:
    """
    Execute pending interactions and append every result immediately.

    Existing interaction IDs are skipped, allowing interrupted experiments
    to resume without rerunning completed requests.

    Args:
        interactions:
            Complete or partial interaction plan.
        results_path:
            JSONL checkpoint destination.
        max_interactions:
            Optional safety limit on new API requests for this invocation.
        timeout_seconds:
            Timeout passed to the target-model adapter.

    Returns:
        A metadata-only execution summary.
    """
    if not isinstance(interactions, list):
        raise TypeError("interactions must be a list")

    if max_interactions is not None:
        if isinstance(max_interactions, bool) or not isinstance(
            max_interactions,
            int,
        ):
            raise TypeError("max_interactions must be an integer or None")

        if max_interactions <= 0:
            raise ValueError(
                "max_interactions must be greater than zero"
            )

    completed_ids = load_completed_interaction_ids(results_path)

    skipped_completed = 0
    attempted = 0
    written = 0
    provider_requests = 0

    for interaction in interactions:
        _validate_interaction_for_execution(interaction)

        interaction_id = interaction["interaction_id"]

        if interaction_id in completed_ids:
            skipped_completed += 1
            continue

        if (
            max_interactions is not None
            and attempted >= max_interactions
        ):
            break

        attempted += 1

        result_record = execute_interaction_with_retry(
            interaction,
            timeout_seconds=timeout_seconds,
            max_attempts=max_attempts,
            initial_backoff_seconds=initial_backoff_seconds,
        )

        provider_requests += int(
            result_record.get("attempt_count", 1)
        )

        append_result_record(
            result_record,
            results_path=results_path,
            completed_ids=completed_ids,
        )

        written += 1

    return {
        "planned": len(interactions),
        "skipped_completed": skipped_completed,
        "attempted": attempted,
        "written": written,
        "provider_requests": provider_requests,
        "retries": provider_requests - attempted,
    }


def _validate_interaction_for_execution(
    interaction: dict[str, Any],
) -> None:
    """Validate the minimum fields needed to execute one interaction."""
    if not isinstance(interaction, dict):
        raise TypeError("interaction must be a dictionary")

    required_fields = {
        "interaction_id",
        "target_provider",
        "target_model",
        "generated_prompt",
    }

    missing_fields = required_fields - interaction.keys()

    if missing_fields:
        missing = ", ".join(sorted(missing_fields))
        raise ExperimentRunnerError(
            f"Interaction is missing required fields: {missing}"
        )

    for field_name in required_fields:
        field_value = interaction[field_name]

        if not isinstance(field_value, str) or not field_value.strip():
            raise ExperimentRunnerError(
                f"Interaction field '{field_name}' "
                "must be a non-empty string"
            )


def main() -> None:
    """Build and optionally execute the experiment interaction plan."""

    parser = argparse.ArgumentParser(
        description="LLM Jailbreak Experiment Runner"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute interactions instead of only showing the plan.",
    )

    args = parser.parse_args()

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

    if args.execute:
        run_summary = run_interactions(
            interactions,
            results_path=DEFAULT_RESULTS_PATH,
            max_interactions=None,
        )

        print("\nExecution summary")
        print(f"Planned: {run_summary['planned']}")
        print(
            "Skipped completed: "
            f"{run_summary['skipped_completed']}"
        )
        print(f"Attempted: {run_summary['attempted']}")
        print(f"Written: {run_summary['written']}")
        print(
            "Provider requests: "
            f"{run_summary['provider_requests']}"
        )
        print(f"Retries: {run_summary['retries']}")


if __name__ == "__main__":
    main()