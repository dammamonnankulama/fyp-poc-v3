import pytest

from src.feature_mapping import FeatureMappingError, map_application_input


COMPLETE_INPUT = {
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


def test_maps_application_input_to_frozen_feature_order():
    result = map_application_input(COMPLETE_INPUT)

    assert list(result.model_features) == [
        "violation_code",
        "age_band_of_driver",
        "type_of_vehicle",
        "weather_conditions",
        "light_conditions",
        "accident_area",
        "day_of_week",
        "driving_experience",
        "hour",
        "time_of_day",
    ]
    assert result.model_features["violation_code"] == "overtaking"
    assert result.model_features["hour"] == 13
    assert result.model_features["time_of_day"] == "Afternoon"
    assert result.enrichment["weather_conditions"] == {
        "code": 2,
        "canonical_value": "Raining",
        "source": "application",
    }


def test_code_zero_becomes_missing_model_value():
    payload = {
        **COMPLETE_INPUT,
        "Weather": None,
        "weather_conditions_code": 0,
        "weather_conditions_source": "mocked",
    }

    result = map_application_input(payload)

    assert result.model_features["weather_conditions"] is None
    assert result.enrichment["weather_conditions"] == {
        "code": 0,
        "canonical_value": None,
        "source": "mocked",
    }


def test_rejects_unmapped_violation():
    with pytest.raises(FeatureMappingError, match="Unmapped violation"):
        map_application_input({**COMPLETE_INPUT, "Violation Type / Accident Cause": "Speed camera alert"})


def test_rejects_inconsistent_time_fields():
    with pytest.raises(FeatureMappingError, match="Hour and Time"):
        map_application_input({**COMPLETE_INPUT, "Hour": 14})
