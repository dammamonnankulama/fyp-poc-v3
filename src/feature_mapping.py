"""Map application inputs into the frozen Model 1 feature contract."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

from src.model_1_config import MODEL_1_FEATURES


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LOOKUP_DIR = PROJECT_ROOT / "docs"


class FeatureMappingError(ValueError):
    """Raised when application input cannot be mapped to Model 1."""


@dataclass(frozen=True)
class FeatureMappingResult:
    """Canonical model features and enrichment metadata for one prediction."""

    model_features: dict[str, Any]
    enrichment: dict[str, dict[str, Any]]

    def to_frame(self):
        """Return a one-row DataFrame in the frozen Model 1 feature order."""
        import pandas as pd

        return pd.DataFrame([self.model_features], columns=list(MODEL_1_FEATURES))


APPLICATION_FIELD_ALIASES = {
    "Violation Type / Accident Cause": "violation_code",
    "violation_type_accident_cause": "violation_code",
    "violation_code": "violation_code",
    "Driver Age": "age_band_of_driver",
    "age_band_of_driver": "age_band_of_driver",
    "Vehicle Class": "type_of_vehicle",
    "type_of_vehicle": "type_of_vehicle",
    "Weather": "weather_conditions",
    "weather_conditions": "weather_conditions",
    "Light Condition": "light_conditions",
    "light_conditions": "light_conditions",
    "Road Area": "accident_area",
    "accident_area": "accident_area",
    "Day of Week": "day_of_week",
    "day_of_week": "day_of_week",
    "Driving Experience": "driving_experience",
    "driving_experience": "driving_experience",
    "Hour": "hour",
    "hour": "hour",
    "Time of Day": "time_of_day",
    "time_of_day": "time_of_day",
    "Time": "time",
    "time": "time",
}

LOOKUP_CONFIG = {
    "weather_conditions": "weather_conditions.csv",
    "light_conditions": "light_conditions.csv",
    "accident_area": "road_area_catalogue.csv",
}

DIRECT_TEXT_FEATURES = (
    "age_band_of_driver",
    "type_of_vehicle",
    "day_of_week",
    "driving_experience",
)

TIME_OF_DAY_VALUES = {"Night", "Morning", "Afternoon", "Evening"}


def _normalise_text(value: Any) -> str:
    return " ".join(str(value).strip().split())


def _normalise_key(value: Any) -> str:
    return _normalise_text(value).casefold()


def _missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _canonical_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    canonical: dict[str, Any] = {}
    for key, value in payload.items():
        mapped_key = APPLICATION_FIELD_ALIASES.get(key, key)
        canonical[mapped_key] = value
    return canonical


@lru_cache(maxsize=8)
def _load_lookup(lookup_path: str) -> dict[str, dict[str, Any]]:
    with Path(lookup_path).open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    lookup: dict[str, dict[str, Any]] = {}
    for row in rows:
        code = int(row["code"])
        record = {
            "code": code,
            "source_label": row["source_label"] or None,
            "display_name": row["display_name"] or None,
        }
        for value in (row["source_label"], row["display_name"]):
            if value:
                lookup[f"text:{_normalise_key(value)}"] = record
        lookup[f"code:{code}"] = record
    return lookup


@lru_cache(maxsize=1)
def _load_violation_catalogue() -> dict[str, str]:
    path = DEFAULT_LOOKUP_DIR / "violation_catalogue.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    aliases: dict[str, str] = {}
    for row in rows:
        for value in (row["source_label"], row["display_name"], row["violation_code"]):
            if value:
                aliases[_normalise_key(value)] = row["violation_code"]
    return aliases


def _resolve_violation(value: Any) -> str:
    if _missing(value):
        raise FeatureMappingError(
            "Violation Type / Accident Cause is required for Model 1."
        )

    violation_code = _load_violation_catalogue().get(_normalise_key(value))
    if violation_code is None:
        raise FeatureMappingError(
            f"Unmapped violation or accident cause: {value!r}. "
            "Use a value from docs/violation_catalogue.csv."
        )
    return violation_code


def _lookup_value(
    feature_name: str,
    value: Any,
    payload: Mapping[str, Any],
    lookup_dir: Path,
) -> tuple[Any, dict[str, Any]]:
    code_key = f"{feature_name.replace('accident_area', 'road_area')}_code"
    explicit_code = payload.get(code_key)
    lookup_path = lookup_dir / LOOKUP_CONFIG[feature_name]
    lookup = _load_lookup(str(lookup_path))

    if explicit_code is not None:
        try:
            code = int(explicit_code)
        except (TypeError, ValueError) as error:
            raise FeatureMappingError(
                f"Invalid {code_key}: {explicit_code!r}."
            ) from error
        record = lookup.get(f"code:{code}")
        if record is None:
            raise FeatureMappingError(f"Unknown {feature_name} code: {code}.")
        if not _missing(value) and code != 0:
            text_record = lookup.get(f"text:{_normalise_key(value)}")
            if text_record is None or text_record["code"] != code:
                raise FeatureMappingError(
                    f"{feature_name} value and code do not agree: {value!r}, {code}."
                )
    elif _missing(value):
        record = lookup["code:0"]
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        record = lookup.get(f"code:{int(value)}")
        if record is None or float(value) != record["code"]:
            raise FeatureMappingError(f"Unknown {feature_name} code: {value}.")
    else:
        record = lookup.get(f"text:{_normalise_key(value)}")
        if record is None:
            raise FeatureMappingError(
                f"Unmapped {feature_name} value: {value!r}. "
                f"Use {lookup_path.name}."
            )

    canonical_value = record["source_label"]
    source = payload.get(f"{feature_name}_source")
    if _missing(source):
        source = "mocked" if explicit_code is not None else "application"
    enrichment = {
        "code": record["code"],
        "canonical_value": canonical_value,
        "source": _normalise_text(source),
    }
    return canonical_value, enrichment


def _parse_hour(value: Any) -> int | None:
    if _missing(value):
        return None
    try:
        hour = float(value)
    except (TypeError, ValueError) as error:
        raise FeatureMappingError(f"Invalid hour: {value!r}.") from error
    if not hour.is_integer() or not 0 <= hour <= 23:
        raise FeatureMappingError(f"Hour must be an integer from 0 to 23: {value!r}.")
    return int(hour)


def _derive_time(value: Any) -> tuple[int | None, str | None]:
    if _missing(value):
        return None, None
    text = _normalise_text(value)
    for time_format in ("%H:%M:%S", "%H:%M"):
        try:
            parsed = datetime.strptime(text, time_format)
            hour = parsed.hour
            break
        except ValueError:
            continue
    else:
        raise FeatureMappingError(
            f"Invalid Time value: {value!r}. Expected HH:MM or HH:MM:SS."
        )

    if hour < 6:
        time_of_day = "Night"
    elif hour < 12:
        time_of_day = "Morning"
    elif hour < 18:
        time_of_day = "Afternoon"
    else:
        time_of_day = "Evening"
    return hour, time_of_day


def map_application_input(
    payload: Mapping[str, Any],
    *,
    lookup_dir: Path | str = DEFAULT_LOOKUP_DIR,
) -> FeatureMappingResult:
    """Map one application payload into canonical Model 1 features.

    Lookup codes remain in ``enrichment`` and are never passed to the model.
    Code ``0`` becomes ``None`` in ``model_features`` so the trained pipeline
    can apply its documented missing-value handling.
    """
    if not isinstance(payload, Mapping):
        raise TypeError("Application input must be a mapping.")

    lookup_dir = Path(lookup_dir)
    values = _canonical_payload(payload)
    model_features: dict[str, Any] = {
        feature: None for feature in MODEL_1_FEATURES
    }
    enrichment: dict[str, dict[str, Any]] = {}

    model_features["violation_code"] = _resolve_violation(
        values.get("violation_code")
    )

    for feature in DIRECT_TEXT_FEATURES:
        value = values.get(feature)
        model_features[feature] = None if _missing(value) else _normalise_text(value)

    for feature in LOOKUP_CONFIG:
        model_features[feature], enrichment[feature] = _lookup_value(
            feature,
            values.get(feature),
            values,
            lookup_dir,
        )

    derived_hour, derived_time_of_day = _derive_time(values.get("time"))
    model_features["hour"] = _parse_hour(values.get("hour", derived_hour))

    time_of_day = values.get("time_of_day", derived_time_of_day)
    if _missing(time_of_day):
        model_features["time_of_day"] = None
    else:
        model_features["time_of_day"] = _normalise_text(time_of_day)
        if model_features["time_of_day"] not in TIME_OF_DAY_VALUES:
            raise FeatureMappingError(
                f"Invalid time_of_day: {time_of_day!r}. "
                f"Use one of {sorted(TIME_OF_DAY_VALUES)}."
            )

    if derived_hour is not None and "hour" in values:
        if model_features["hour"] != derived_hour:
            raise FeatureMappingError("Hour and Time values do not agree.")
    if derived_time_of_day is not None and "time_of_day" in values:
        if model_features["time_of_day"] != derived_time_of_day:
            raise FeatureMappingError("Time of Day and Time values do not agree.")

    return FeatureMappingResult(model_features=model_features, enrichment=enrichment)
