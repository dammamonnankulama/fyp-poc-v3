"""Run Model 1 predictions from application-friendly inputs."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

import joblib

from src.feature_mapping import FeatureMappingResult, map_application_input
from src.model_1_config import MODEL_1_FEATURES, MODEL_1_LABELS


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PIPELINE_PATH = PROJECT_ROOT / "models/model_1_random_forest.joblib"
DEFAULT_METADATA_PATH = PROJECT_ROOT / "models/model_1_metadata.json"


class PredictionError(ValueError):
    """Raised when the Model 1 artifact or input is not prediction-ready."""


@dataclass(frozen=True)
class PredictionResult:
    """Prediction output, probabilities, canonical features, and provenance."""

    predicted_severity: str
    probabilities: dict[str, float]
    model_features: dict[str, Any]
    enrichment: dict[str, dict[str, Any]]
    decision_policy: dict[str, Any]
    model_id: str
    candidate: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable prediction payload."""
        return {
            "predicted_severity": self.predicted_severity,
            "probabilities": self.probabilities,
            "model_features": self.model_features,
            "enrichment": self.enrichment,
            "decision_policy": self.decision_policy,
            "model_id": self.model_id,
            "candidate": self.candidate,
        }


@dataclass(frozen=True)
class LoadedModel:
    pipeline: Any
    metadata: dict[str, Any]


def _read_metadata(metadata_path: Path) -> dict[str, Any]:
    try:
        return json.loads(metadata_path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise PredictionError(f"Model metadata not found: {metadata_path}") from error
    except json.JSONDecodeError as error:
        raise PredictionError(f"Invalid model metadata JSON: {metadata_path}") from error


def _validate_artifact(metadata: Mapping[str, Any], pipeline: Any) -> None:
    if metadata.get("model_id") != "model_1":
        raise PredictionError("Unsupported model artifact: expected model_1.")
    if tuple(metadata.get("feature_order", ())) != MODEL_1_FEATURES:
        raise PredictionError("Model metadata feature order does not match Model 1.")
    if tuple(metadata.get("labels", ())) != MODEL_1_LABELS:
        raise PredictionError("Model metadata labels do not match Model 1.")
    if not hasattr(pipeline, "predict_proba") or not hasattr(pipeline, "classes_"):
        raise PredictionError("Model artifact must provide predict_proba and classes_.")

    artifact_classes = tuple(pipeline.classes_)
    metadata_classes = tuple(metadata.get("probability_class_order", ()))
    if artifact_classes != metadata_classes:
        raise PredictionError(
            "Model artifact class order does not match model metadata: "
            f"{artifact_classes!r} != {metadata_classes!r}."
        )

    policy = metadata.get("decision_policy", {})
    if policy.get("type") != "class_probability_thresholds":
        raise PredictionError("Model metadata does not contain a threshold policy.")
    for class_name in ("Serious", "Fatal"):
        threshold = policy.get(f"{class_name.casefold()}_threshold")
        if not isinstance(threshold, (int, float)) or not 0 <= threshold <= 1:
            raise PredictionError(f"Invalid {class_name} probability threshold.")


@lru_cache(maxsize=4)
def load_model(
    pipeline_path: str | Path = DEFAULT_PIPELINE_PATH,
    metadata_path: str | Path = DEFAULT_METADATA_PATH,
) -> LoadedModel:
    """Load and validate the serialized Model 1 pipeline and metadata."""
    pipeline_path = Path(pipeline_path)
    metadata_path = Path(metadata_path)
    try:
        pipeline = joblib.load(pipeline_path)
    except FileNotFoundError as error:
        raise PredictionError(f"Model pipeline not found: {pipeline_path}") from error
    metadata = _read_metadata(metadata_path)
    _validate_artifact(metadata, pipeline)
    return LoadedModel(pipeline=pipeline, metadata=metadata)


def _threshold_decision(
    probabilities: Mapping[str, float],
    policy: Mapping[str, Any],
) -> str:
    fatal_probability = probabilities["Fatal"]
    serious_probability = probabilities["Serious"]
    if fatal_probability >= policy["fatal_threshold"]:
        return "Fatal"
    if serious_probability >= policy["serious_threshold"]:
        return "Serious"
    return "Slight"


def _predict_mapping(
    mapping: FeatureMappingResult,
    loaded_model: LoadedModel,
) -> PredictionResult:
    frame = mapping.to_frame()
    probabilities_array = loaded_model.pipeline.predict_proba(frame)[0]
    classes = list(loaded_model.pipeline.classes_)
    probabilities = {
        class_name: float(probability)
        for class_name, probability in zip(classes, probabilities_array)
    }
    policy = loaded_model.metadata["decision_policy"]
    predicted_severity = _threshold_decision(probabilities, policy)

    return PredictionResult(
        predicted_severity=predicted_severity,
        probabilities=probabilities,
        model_features=mapping.model_features,
        enrichment=mapping.enrichment,
        decision_policy=dict(policy),
        model_id=loaded_model.metadata["model_id"],
        candidate=loaded_model.metadata["candidate"],
    )


def predict_application_input(
    payload: Mapping[str, Any],
    *,
    lookup_dir: Path | str | None = None,
    pipeline_path: Path | str = DEFAULT_PIPELINE_PATH,
    metadata_path: Path | str = DEFAULT_METADATA_PATH,
) -> PredictionResult:
    """Map application input and return a threshold-aware Model 1 prediction."""
    mapping_kwargs = {}
    if lookup_dir is not None:
        mapping_kwargs["lookup_dir"] = lookup_dir
    mapping = map_application_input(payload, **mapping_kwargs)
    loaded_model = load_model(pipeline_path, metadata_path)
    return _predict_mapping(mapping, loaded_model)
