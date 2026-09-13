from src.prediction import predict_application_input


SAMPLE_INPUT = {
    "Violation Type / Accident Cause": "Overtaking",
    "Driver Age": "18-30",
    "Vehicle Class": "Car",
    "Weather": "Raining",
    "Light Condition": "Daylight",
    "Road Area": "Residential areas",
    "Day of Week": "Monday",
    "Driving Experience": "5-10yr",
    "Time": "13:30:00",
}


def test_prediction_returns_probabilities_and_threshold_aware_decision():
    result = predict_application_input(SAMPLE_INPUT)

    assert result.model_id == "model_1"
    assert result.candidate == "tuned_random_forest_calibrated_isotonic"
    assert set(result.probabilities) == {"Fatal", "Serious", "Slight"}
    assert abs(sum(result.probabilities.values()) - 1.0) < 1e-9
    assert result.predicted_severity in {"Slight", "Serious", "Fatal"}
    assert result.decision_policy["fatal_threshold"] == 0.02
    assert result.model_features["hour"] == 13
    assert result.enrichment["weather_conditions"]["code"] == 2


def test_prediction_result_is_json_serializable():
    result = predict_application_input(SAMPLE_INPUT)
    payload = result.to_dict()

    assert payload["predicted_severity"] == result.predicted_severity
    assert payload["probabilities"] == result.probabilities
    assert payload["enrichment"] == result.enrichment
