"""Deterministic mocked enrichment for the Model 1 proof of concept."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

from src.feature_mapping import DEFAULT_LOOKUP_DIR


class MockEnrichmentError(ValueError):
    """Raised when a mocked lookup code is not available."""


@dataclass(frozen=True)
class MockEnrichmentResult:
    """Application payload after mocked enrichment and its provenance."""

    application_input: dict[str, Any]
    enrichment: dict[str, dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable enrichment payload."""
        return {
            "application_input": self.application_input,
            "enrichment": self.enrichment,
        }


LOOKUP_CONFIG = {
    "weather_conditions": (
        "weather_conditions.csv",
        "Weather",
        "weather_conditions_code",
    ),
    "light_conditions": (
        "light_conditions.csv",
        "Light Condition",
        "light_conditions_code",
    ),
    "accident_area": (
        "road_area_catalogue.csv",
        "Road Area",
        "road_area_code",
    ),
}


@lru_cache(maxsize=8)
def _load_lookup(lookup_path: str) -> dict[int, dict[str, Any]]:
    with Path(lookup_path).open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    return {
        int(row["code"]): {
            "code": int(row["code"]),
            "canonical_value": row["source_label"] or None,
            "display_name": row["display_name"] or None,
        }
        for row in rows
    }


def _resolve_code(
    feature_name: str,
    code: int,
    lookup_dir: Path,
) -> dict[str, Any]:
    lookup_filename, _, _ = LOOKUP_CONFIG[feature_name]
    lookup_path = lookup_dir / lookup_filename
    try:
        record = _load_lookup(str(lookup_path))[code]
    except (KeyError, ValueError) as error:
        raise MockEnrichmentError(
            f"Unknown mocked {feature_name} code: {code}."
        ) from error
    return record


def mock_enrich_application_input(
    payload: Mapping[str, Any],
    *,
    weather_code: int = 1,
    light_code: int = 1,
    road_area_code: int = 3,
    lookup_dir: Path | str = DEFAULT_LOOKUP_DIR,
) -> MockEnrichmentResult:
    """Add deterministic mocked weather, light, and road-area values.

    The returned payload can be passed directly to ``predict_application_input``.
    Lookup codes remain in the payload for traceability and are also returned in
    the explicit enrichment metadata. Code ``0`` produces a missing model value.
    """
    if not isinstance(payload, Mapping):
        raise TypeError("Application input must be a mapping.")

    lookup_dir = Path(lookup_dir)
    selected_codes = {
        "weather_conditions": weather_code,
        "light_conditions": light_code,
        "accident_area": road_area_code,
    }
    enriched_payload = dict(payload)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    enrichment: dict[str, dict[str, Any]] = {}

    for feature_name, code in selected_codes.items():
        if isinstance(code, bool) or not isinstance(code, int):
            raise MockEnrichmentError(
                f"Mocked {feature_name} code must be an integer: {code!r}."
            )

        record = _resolve_code(feature_name, code, lookup_dir)
        _, application_field, code_field = LOOKUP_CONFIG[feature_name]
        enriched_payload[application_field] = record["canonical_value"]
        enriched_payload[code_field] = code
        enriched_payload[f"{feature_name}_source"] = "mocked"
        enrichment[feature_name] = {
            "code": code,
            "canonical_value": record["canonical_value"],
            "display_name": record["display_name"],
            "source": "mocked",
            "provider": "mock_enrichment",
            "retrieved_at": retrieved_at,
        }

    return MockEnrichmentResult(
        application_input=enriched_payload,
        enrichment=enrichment,
    )
