# Naming Convention

The project uses the following names consistently across notebooks, source
code, reports, and reference data.

## General Rules

- Use lowercase `snake_case` for Python variables, functions, canonical data
  columns, report fields, and file names.
- Use `UPPER_SNAKE_CASE` for constants, including frozen Model 1 configuration
  values.
- Use `PascalCase` only for Python classes.
- Keep raw dataset field names unchanged at the ingestion boundary because they
  are part of the source-data contract.
- Use human-readable labels only at display or reporting boundaries. Do not use
  display labels as identifiers.

## Model Names

Model identifiers use stable `snake_case` values, such as `model_1` and
`random_forest`. Human-readable names such as `Random Forest` are presentation
values stored in the `model` report column.

The shared Model 1 constants live in `src/model_1_config.py`. This prevents the
feature list, target, and class labels from drifting between the preprocessing
and model-comparison notebooks.

## Data Names

Canonical fields are lowercase `snake_case`. For example, the raw field
`Cause_of_accident` is represented by the canonical `violation_code` after it
has been mapped through `docs/violation_catalogue.csv`; the raw field
`Area_accident_occured` is represented by `accident_area`.

The violation catalogue preserves the exact source label in `source_label` and
uses the stable canonical identifier in `violation_code`.

## Files and Notebooks

- Numbered notebooks use `NN_purpose.ipynb`, for example
  `01_data_preprocessing.ipynb`.
- CSV files use lowercase `snake_case`, for example
  `model_comparison.csv` and `violation_catalogue.csv`.
- Documentation uses lowercase `snake_case` Markdown names.