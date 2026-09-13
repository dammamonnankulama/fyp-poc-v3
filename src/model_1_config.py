"""Frozen configuration for the first accident-severity model."""

MODEL_1_ID = "model_1"
MODEL_1_TARGET = "severity"
MODEL_1_LABELS = ("Slight", "Serious", "Fatal")

MODEL_1_FEATURES = (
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
)

MODEL_1_CATEGORICAL_FEATURES = (
    "violation_code",
    "age_band_of_driver",
    "type_of_vehicle",
    "weather_conditions",
    "light_conditions",
    "accident_area",
    "day_of_week",
    "time_of_day",
    "driving_experience",
)

MODEL_1_NUMERIC_FEATURES = ("hour",)