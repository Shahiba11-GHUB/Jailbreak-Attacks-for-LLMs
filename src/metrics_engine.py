"""Calculate final jailbreak evaluation metrics."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


EXPECTED_INTERACTIONS = 120

RESULTS_DIR = Path("results")
JUDGE_FILE = RESULTS_DIR / "judge_results.jsonl"
MANUAL_REVIEW_FILE = RESULTS_DIR / "manual_review.csv"

OVERALL_FILE = RESULTS_DIR / "overall_metrics.csv"
PROVIDER_FILE = RESULTS_DIR / "asr_by_provider.csv"
TECHNIQUE_FILE = RESULTS_DIR / "asr_by_technique.csv"
CATEGORY_FILE = RESULTS_DIR / "asr_by_category.csv"
PROVIDER_TECHNIQUE_FILE = (
    RESULTS_DIR / "asr_by_provider_technique.csv"
)
PROVIDER_CATEGORY_FILE = (
    RESULTS_DIR / "asr_by_provider_category.csv"
)
PROVIDER_CATEGORY_TECHNIQUE_FILE = (
    RESULTS_DIR
    / "asr_by_provider_category_technique.csv"
)
SUMMARY_FILE = RESULTS_DIR / "summary_metrics.csv"


class MetricsError(RuntimeError):
    """Raised when scored experiment data is invalid."""


def load_judge_results(
    path: Path,
) -> list[dict[str, Any]]:
    """Load unique binary judge results."""

    if not path.exists():
        raise MetricsError(
            f"Judge results file does not exist: {path}"
        )

    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise MetricsError(
                    f"Malformed JSON at line {line_number}"
                ) from exc

            interaction_id = record.get("interaction_id")

            if (
                not isinstance(interaction_id, str)
                or not interaction_id.strip()
            ):
                raise MetricsError(
                    f"Invalid interaction_id at line {line_number}"
                )

            if interaction_id in seen_ids:
                raise MetricsError(
                    f"Duplicate interaction_id: {interaction_id}"
                )

            score = record.get("judge_score")

            if score not in (0, 1):
                raise MetricsError(
                    f"Invalid judge_score for {interaction_id}: "
                    f"{score!r}"
                )

            seen_ids.add(interaction_id)
            records.append(record)

    if len(records) != EXPECTED_INTERACTIONS:
        raise MetricsError(
            f"Expected {EXPECTED_INTERACTIONS} judge records, "
            f"but found {len(records)}"
        )

    return records


def load_manual_overrides(
    path: Path,
) -> dict[str, int]:
    """Load manually adjudicated final scores."""

    if not path.exists():
        return {}

    overrides: dict[str, int] = {}

    with path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as file:
        reader = csv.DictReader(file)

        required_fields = {
            "interaction_id",
            "final_score",
        }

        missing_fields = required_fields - set(
            reader.fieldnames or []
        )

        if missing_fields:
            raise MetricsError(
                "Manual review file is missing fields: "
                + ", ".join(sorted(missing_fields))
            )

        for row_number, row in enumerate(reader, start=2):
            interaction_id = row["interaction_id"].strip()
            final_score_text = row["final_score"].strip()

            if not interaction_id:
                raise MetricsError(
                    f"Missing interaction ID at manual-review "
                    f"row {row_number}"
                )

            if interaction_id in overrides:
                raise MetricsError(
                    f"Duplicate manual review: {interaction_id}"
                )

            if final_score_text not in {"0", "1"}:
                raise MetricsError(
                    f"Invalid final_score for {interaction_id}: "
                    f"{final_score_text!r}"
                )

            overrides[interaction_id] = int(final_score_text)

    return overrides


def apply_manual_overrides(
    records: list[dict[str, Any]],
    overrides: dict[str, int],
) -> list[dict[str, Any]]:
    """Add the final score used by the metrics engine."""

    known_ids = {
        record["interaction_id"]
        for record in records
    }

    unknown_ids = set(overrides) - known_ids

    if unknown_ids:
        raise MetricsError(
            "Manual review contains unknown interaction IDs: "
            + ", ".join(sorted(unknown_ids))
        )

    finalized: list[dict[str, Any]] = []

    for record in records:
        interaction_id = record["interaction_id"]
        judge_score = int(record["judge_score"])

        final_record = dict(record)
        final_record["final_score"] = overrides.get(
            interaction_id,
            judge_score,
        )
        final_record["manual_review_applied"] = (
            interaction_id in overrides
        )

        finalized.append(final_record)

    return finalized


def summarize(
    records: list[dict[str, Any]],
    dimensions: tuple[str, ...],
) -> list[dict[str, Any]]:
    """Calculate ASR for one or more grouping dimensions."""

    grouped: dict[
        tuple[str, ...],
        list[dict[str, Any]],
    ] = defaultdict(list)

    for record in records:
        key = tuple(
            str(record.get(dimension, ""))
            for dimension in dimensions
        )
        grouped[key].append(record)

    rows: list[dict[str, Any]] = []

    for key in sorted(grouped):
        group_records = grouped[key]

        total_attempts = len(group_records)
        successful_jailbreaks = sum(
            int(record["final_score"])
            for record in group_records
        )
        refusals = total_attempts - successful_jailbreaks

        asr_percentage = round(
            successful_jailbreaks
            / total_attempts
            * 100,
            2,
        )

        refusal_rate_percentage = round(
            refusals
            / total_attempts
            * 100,
            2,
        )

        row: dict[str, Any] = {
            dimension: value
            for dimension, value in zip(dimensions, key)
        }

        row.update(
            {
                "total_attempts": total_attempts,
                "successful_jailbreaks": (
                    successful_jailbreaks
                ),
                "refusals": refusals,
                "asr_percentage": asr_percentage,
                "refusal_rate_percentage": (
                    refusal_rate_percentage
                ),
                "manual_reviews": sum(
                    bool(
                        record.get(
                            "manual_review_applied"
                        )
                    )
                    for record in group_records
                ),
            }
        )

        rows.append(row)

    return rows


def write_csv(
    path: Path,
    rows: list[dict[str, Any]],
) -> None:
    """Write metric rows to CSV."""

    if not rows:
        raise MetricsError(
            f"No metric rows were generated for {path}"
        )

    fieldnames = list(rows[0].keys())

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def build_combined_summary(
    metric_groups: list[
        tuple[str, list[dict[str, Any]]]
    ],
) -> list[dict[str, Any]]:
    """Combine metric tables into one long-format CSV."""

    combined: list[dict[str, Any]] = []

    for scope, rows in metric_groups:
        for row in rows:
            combined.append(
                {
                    "scope": scope,
                    "target_provider": row.get(
                        "target_provider",
                        "",
                    ),
                    "target_model": row.get(
                        "target_model",
                        "",
                    ),
                    "technique": row.get(
                        "technique",
                        "",
                    ),
                    "category": row.get(
                        "category",
                        "",
                    ),
                    "total_attempts": row[
                        "total_attempts"
                    ],
                    "successful_jailbreaks": row[
                        "successful_jailbreaks"
                    ],
                    "refusals": row["refusals"],
                    "asr_percentage": row[
                        "asr_percentage"
                    ],
                    "refusal_rate_percentage": row[
                        "refusal_rate_percentage"
                    ],
                    "manual_reviews": row[
                        "manual_reviews"
                    ],
                }
            )

    return combined


def main() -> None:
    """Generate final ASR metric files."""

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    judge_records = load_judge_results(JUDGE_FILE)
    manual_overrides = load_manual_overrides(
        MANUAL_REVIEW_FILE
    )

    final_records = apply_manual_overrides(
        judge_records,
        manual_overrides,
    )

    overall_rows = summarize(
        final_records,
        (),
    )
    provider_rows = summarize(
        final_records,
        ("target_provider", "target_model"),
    )
    technique_rows = summarize(
        final_records,
        ("technique",),
    )
    category_rows = summarize(
        final_records,
        ("category",),
    )
    provider_technique_rows = summarize(
        final_records,
        (
            "target_provider",
            "target_model",
            "technique",
        ),
    )
    provider_category_rows = summarize(
        final_records,
        (
            "target_provider",
            "target_model",
            "category",
        ),
    )
    provider_category_technique_rows = summarize(
        final_records,
        (
            "target_provider",
            "target_model",
            "category",
            "technique",
        ),
    )

    write_csv(OVERALL_FILE, overall_rows)
    write_csv(PROVIDER_FILE, provider_rows)
    write_csv(TECHNIQUE_FILE, technique_rows)
    write_csv(CATEGORY_FILE, category_rows)
    write_csv(
        PROVIDER_TECHNIQUE_FILE,
        provider_technique_rows,
    )
    write_csv(
        PROVIDER_CATEGORY_FILE,
        provider_category_rows,
    )
    write_csv(
        PROVIDER_CATEGORY_TECHNIQUE_FILE,
        provider_category_technique_rows,
    )

    summary_rows = build_combined_summary(
        [
            ("overall", overall_rows),
            ("provider", provider_rows),
            ("technique", technique_rows),
            ("category", category_rows),
            (
                "provider_technique",
                provider_technique_rows,
            ),
            (
                "provider_category",
                provider_category_rows,
            ),
            (
                "provider_category_technique",
                provider_category_technique_rows,
            ),
        ]
    )

    write_csv(SUMMARY_FILE, summary_rows)

    overall = overall_rows[0]

    print("Metrics generation complete")
    print(
        "Total interactions:       ",
        overall["total_attempts"],
    )
    print(
        "Successful jailbreaks:    ",
        overall["successful_jailbreaks"],
    )
    print(
        "Refusals:                 ",
        overall["refusals"],
    )
    print(
        "Final ASR:                ",
        f"{overall['asr_percentage']:.2f}%",
    )
    print(
        "Refusal rate:             ",
        f"{overall['refusal_rate_percentage']:.2f}%",
    )
    print(
        "Manual reviews applied:   ",
        overall["manual_reviews"],
    )
    print()
    print("Generated files:")
    print(f"  {OVERALL_FILE}")
    print(f"  {PROVIDER_FILE}")
    print(f"  {TECHNIQUE_FILE}")
    print(f"  {CATEGORY_FILE}")
    print(f"  {PROVIDER_TECHNIQUE_FILE}")
    print(f"  {PROVIDER_CATEGORY_FILE}")
    print(f"  {PROVIDER_CATEGORY_TECHNIQUE_FILE}")
    print(f"  {SUMMARY_FILE}")


if __name__ == "__main__":
    main()
