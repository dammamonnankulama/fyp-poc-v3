# Feature Availability and Mapping

Status: frozen for the Model 1 proof of concept.

This document defines how application inputs, RTA training fields, canonical
model features, lookup codes, and future API enrichment relate to one another.

## Important Code Rule

Lookup codes are stable identifiers for application payloads and reference
tables. They are not ordinal values and must not replace the categorical string
values in Model 1 without a new preprocessing decision. The current pipeline
trains on canonical categorical values and uses one-hot encoding.

Code `0` is reserved for missing or unavailable application input. It is not a
weather, light, or road-area category observed in the source data. The observed
lookup tables are stored separately in:

- `docs/weather_conditions.csv`
- `docs/light_conditions.csv`
- `docs/road_area_catalogue.csv`

## Model 1 Feature Contract

| Application field | Training-data field | Canonical feature | Type | POC availability | Future availability | Transformation | Missing policy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Violation Type / Accident Cause | `Cause_of_accident` | `violation_code` | Categorical | Direct dataset value mapped through `violation_catalogue.csv` | User, enforcement, or incident data | Exact source-label lookup; reject unmapped labels | Reject missing value or use explicit unknown only after scope decision |
| Driver Age | `Age_band_of_driver` | `age_band_of_driver` | Categorical | Direct dataset value | User or incident data | Trim and normalize source text | Impute as `Missing` in the training pipeline |
| Vehicle Class | `Type_of_vehicle` | `type_of_vehicle` | Categorical | Direct dataset value | User, registration, or incident data | Trim and normalize source text | Impute as `Missing` in the training pipeline |
| Weather | `Weather_conditions` | `weather_conditions` | Categorical | Mocked from `docs/weather_conditions.csv` for the POC; training values come from RTA | Weather API using location and timestamp | Lookup code to canonical source value | Code `0`, then model `Missing` handling |
| Light Condition | `Light_conditions` | `light_conditions` | Categorical | Mocked from `docs/light_conditions.csv` for the POC; training values come from RTA | Derived from time, daylight service, or incident data | Lookup code to canonical source value | Code `0`, then model `Missing` handling |
| Road Area | `Area_accident_occured` | `accident_area` | Categorical | Mocked or manually selected from `docs/road_area_catalogue.csv` for the POC; training values come from RTA | Reverse geocoding, map data, or incident data | Lookup code to canonical source value | Code `0`, then model `Missing` handling |
| Day of Week | `Day_of_week` | `day_of_week` | Categorical | Direct dataset value | Derived from incident timestamp | Trim and normalize source text | Impute as `Missing` in the training pipeline |
| Driving Experience | `Driving_experience` | `driving_experience` | Categorical | Direct dataset value | User or incident data | Trim and normalize source text | Impute as `Missing` in the training pipeline |
| Hour | `Time` | `hour` | Numeric | Derived from source `Time` | Derived from incident timestamp | Parse `%H:%M:%S` and extract hour | Median imputation in the training pipeline |
| Time of Day | `Time` | `time_of_day` | Categorical | Derived from source `Time` | Derived from incident timestamp | `Night` 00:00-05:59, `Morning` 06:00-11:59, `Afternoon` 12:00-17:59, `Evening` 18:00-23:59 | Impute as `Missing` in the training pipeline |
| Output | `Accident_severity` | `severity` | Target | Training only | Never an input | Map source target to `Slight`, `Serious`, or `Fatal` | Drop rows with missing target during training |

## POC Enrichment Tables

For the POC, weather, light, and road area are selected through mocked
application input. The mock should return both the lookup `code` and the
canonical model value. Example:

```json
{
  "weather_code": 2,
  "weather_conditions": "Raining",
  "light_code": 1,
  "light_conditions": "Daylight",
  "road_area_code": 3,
  "accident_area": "Residential areas",
  "source": "mocked"
}
```

The `source` field must remain visible in the application metadata so a POC
prediction cannot be mistaken for a prediction enriched by a real external
service.

## Dataset Findings

The lookup tables were built from `data/raw/RTA_Dataset.csv`:

- Weather has 9 observed categories and no missing values.
- Light condition has 4 observed categories and no missing values.
- Road area has 13 observed non-null labels and 1,134 missing values (4.54%).
- `Rural village areasOffice areas` occurs 812 times and is preserved as a
  source anomaly rather than silently rewritten. It should be reviewed before
  any production mapping.
- `Other` and `Unknown` are source categories, not legal offence or geographic
  codes.

## Future API Boundary

The main application should not make the model depend directly on a provider's
response shape. API adapters should convert external responses into this
contract:

```text
external response
    -> validated adapter output
    -> lookup code + canonical model value + source metadata
    -> Model 1 feature row
```

Every external enrichment should record its provider, retrieval timestamp,
location or request context where appropriate, and whether the value was
mocked, derived, or externally sourced.
