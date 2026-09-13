# Sri Lankan Accident-Severity POC

This repository contains Model 1 and its first interactive Streamlit proof of
concept. The current application uses deterministic mocked enrichment for
weather, light condition, and road area values.

## Run the POC

Activate the configured environment and start Streamlit from the project root:

```bash
conda activate accident-severity-poc
streamlit run app.py
```

The application accepts the frozen Model 1 incident inputs, applies mocked
enrichment, and displays the threshold-aware severity decision, class
probabilities, canonical model features, and enrichment provenance.

Lookup codes are retained for traceability only. The trained pipeline receives
canonical categorical values rather than ordinal lookup codes.
