import json

import pytest

from src.mock_enrichment import MockEnrichmentError, mock_enrich_application_input
from src.prediction import predict_application_input


BASE_INPUT = {
    "Violation Type / Accident Cause": "Overtaking",
    "Driver Age": "18-30",
    "Vehicle Class": "Car",
    "Day of Week": "Monday",
    "Driving Experience": "5-10yr",
    "Time": "13:30:00",
}


def test_mock_enrichment_returns_codes_values_and_source():
    result = mock_enrich_application_input(
        BASE_INPUT,
        weather_code=2,
        light_code=1,
        road_area_code=3,
    )

    assert result.application_input["Weather"] == "Raining"
    assert result.application_input["weather_conditions_code"] == 2
    assert result.application_input["Light Condition"] == "Daylight"
    assert result.application_input["Road Area"] == "Residential areas"
    assert result.enrichment["weather_conditions"]["source"] == "mocked"
    assert result.enrichment["weather_conditions"]["provider"] == "mock_enrichment"
    json.dumps(result.to_dict())


def test_code_zero_is_passed_as_missing_with_mock_provenance():
    result = mock_enrich_application_input(
        BASE_INPUT,
        weather_code=0,
        light_code=0,
        road_area_code=0,
    )

    assert result.application_input["Weather"] is None
    assert result.application_input["weather_conditions_code"] == 0
    assert result.enrichment["accident_area"]["canonical_value"] is None
    assert result.enrichment["light_conditions"]["source"] == "mocked"


def test_mock_enrichment_output_can_be_predicted():
    enriched = mock_enrich_application_input(
        BASE_INPUT,
        weather_code=2,
        light_code=1,
        road_area_code=3,
    )
    prediction = predict_application_input(enriched.application_input)

    assert prediction.predicted_severity in {"Slight", "Serious", "Fatal"}
    assert prediction.enrichment["weather_conditions"]["source"] == "mocked"
    assert sum(prediction.probabilities.values()) == pytest.approx(1.0)


def test_rejects_unknown_mock_code():
    with pytest.raises(MockEnrichmentError, match="Unknown mocked weather_conditions"):
        mock_enrich_application_input(BASE_INPUT, weather_code=99)
