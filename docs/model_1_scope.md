# Model 1 Scope

Status: frozen for the current proof of concept.

## Purpose

Model 1 predicts accident severity from information available for an accident
record. It is a three-class classification experiment, not a production safety
decision system and not a legal finding about a road user.

## Contract

| Item | Decision |
| --- | --- |
| Model identifier | `model_1` |
| Unit of prediction | One row in `RTA_Dataset.csv` |
| Target column | `severity` |
| Target classes | `Slight`, `Serious`, `Fatal` |
| Raw target source | `Accident_severity` |
| Input dataset | `data/raw/RTA_Dataset.csv` |
| Derived dataset | `data/processed/rta_cleaned.csv` |
| Split | Stratified 80/20 train/test split, `random_state=42` |
| Model comparison | Majority baseline, Logistic Regression, Random Forest, XGBoost |
| Primary comparison metrics | Macro F1, balanced accuracy, Serious recall, Fatal recall |

## Frozen Features

The feature set is fixed in `src/model_1_config.py` as `MODEL_1_FEATURES`:

| Canonical feature | Source field | Type |
| --- | --- | --- |
| `violation_code` | `Cause_of_accident` | Categorical |
| `age_band_of_driver` | `Age_band_of_driver` | Categorical |
| `type_of_vehicle` | `Type_of_vehicle` | Categorical |
| `weather_conditions` | `Weather_conditions` | Categorical |
| `light_conditions` | `Light_conditions` | Categorical |
| `accident_area` | `Area_accident_occured` | Categorical |
| `day_of_week` | `Day_of_week` | Categorical |
| `driving_experience` | `Driving_experience` | Categorical |
| `hour` | derived from `Time` | Numeric |
| `time_of_day` | derived from `Time` | Categorical |

## Explicit Exclusions

The following are outside Model 1 and must not be added without a new scope
decision:

- Any target-derived field, including `Accident_severity`, `Casualty_severity`,
  or the canonical `severity` target itself.
- Post-accident outcome fields such as casualty counts, casualty attributes,
  and the number of vehicles involved.
- Any feature not listed in `MODEL_1_FEATURES`.
- Any claim that a source cause category is a legally established violation.

Changing the target, class set, feature list, split policy, or comparison
metrics creates a new model scope and requires updating this document and the
shared configuration together.