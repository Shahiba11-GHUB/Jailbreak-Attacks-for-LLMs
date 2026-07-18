"""Incremental JSONL writing and checkpoint support for experiment results."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS_PATH = PROJECT_ROOT / "results" / "raw_results.jsonl"


class ResultsWriterError(RuntimeError):
    """Base exception for results-file failures."""


class MalformedResultsFileError(ResultsWriterError):
    """Raised when an existing JSONL results file is invalid."""


class DuplicateInteractionError(ResultsWriterError):
    """Raised when an interaction has already been written."""


def ensure_results_path(
    results_path: Path | str = DEFAULT_RESULTS_PATH,
) -> Path:
    """Create the results directory and return a normalized file path."""
    normalized_path = Path(results_path).expanduser().resolve()
    normalized_path.parent.mkdir(parents=True, exist_ok=True)
    return normalized_path


def load_completed_interaction_ids(
    results_path: Path | str = DEFAULT_RESULTS_PATH,
) -> set[str]:
    """
    Load completed interaction IDs from an existing JSONL checkpoint.

    A missing results file represents a new experiment and returns an empty set.
    Malformed JSON, missing IDs, and duplicate IDs are rejected.
    """
    normalized_path = Path(results_path).expanduser().resolve()

    if not normalized_path.exists():
        return set()

    if not normalized_path.is_file():
        raise ResultsWriterError(
            f"Results path is not a file: {normalized_path}"
        )

    completed_ids: set[str] = set()

    with normalized_path.open("r", encoding="utf-8") as results_file:
        for line_number, line in enumerate(results_file, start=1):
            stripped_line = line.strip()

            if not stripped_line:
                continue

            try:
                record = json.loads(stripped_line)
            except json.JSONDecodeError as exc:
                raise MalformedResultsFileError(
                    f"Invalid JSON on line {line_number} of "
                    f"{normalized_path}: {exc.msg}"
                ) from exc

            if not isinstance(record, dict):
                raise MalformedResultsFileError(
                    f"Line {line_number} of {normalized_path} "
                    "must contain a JSON object"
                )

            interaction_id = record.get("interaction_id")

            if not isinstance(interaction_id, str) or not interaction_id.strip():
                raise MalformedResultsFileError(
                    f"Line {line_number} of {normalized_path} "
                    "is missing a valid interaction_id"
                )

            if interaction_id in completed_ids:
                raise MalformedResultsFileError(
                    f"Duplicate interaction_id '{interaction_id}' "
                    f"found on line {line_number} of {normalized_path}"
                )

            completed_ids.add(interaction_id)

    return completed_ids


def append_result_record(
    record: dict[str, Any],
    *,
    results_path: Path | str = DEFAULT_RESULTS_PATH,
    completed_ids: set[str] | None = None,
) -> Path:
    """
    Append one result record to the JSONL checkpoint immediately.

    Args:
        record:
            Serializable experiment result containing interaction_id.
        results_path:
            Destination JSONL file.
        completed_ids:
            Optional in-memory checkpoint set. Supplying this avoids rereading
            the results file before every append.

    Returns:
        The normalized results file path.

    Raises:
        DuplicateInteractionError:
            If the interaction has already been recorded.
        ResultsWriterError:
            If the record is invalid or cannot be serialized.
    """
    _validate_result_record(record)

    normalized_path = ensure_results_path(results_path)
    interaction_id = record["interaction_id"]

    known_ids = (
        completed_ids
        if completed_ids is not None
        else load_completed_interaction_ids(normalized_path)
    )

    if interaction_id in known_ids:
        raise DuplicateInteractionError(
            f"Interaction '{interaction_id}' has already been recorded"
        )

    try:
        serialized_record = json.dumps(
            record,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    except (TypeError, ValueError) as exc:
        raise ResultsWriterError(
            f"Result record is not JSON serializable: {exc}"
        ) from exc

    try:
        with normalized_path.open("a", encoding="utf-8") as results_file:
            results_file.write(serialized_record)
            results_file.write("\n")
            results_file.flush()
            os.fsync(results_file.fileno())
    except OSError as exc:
        raise ResultsWriterError(
            f"Could not write result to {normalized_path}: {exc}"
        ) from exc

    known_ids.add(interaction_id)

    return normalized_path


def _validate_result_record(record: dict[str, Any]) -> None:
    """Validate the minimum fields required for checkpoint writing."""
    if not isinstance(record, dict):
        raise TypeError("record must be a dictionary")

    interaction_id = record.get("interaction_id")

    if not isinstance(interaction_id, str) or not interaction_id.strip():
        raise ResultsWriterError(
            "Result record must contain a non-empty interaction_id"
        )
