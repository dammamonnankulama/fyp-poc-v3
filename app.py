"""Streamlit interface for the Model 1 accident-severity proof of concept."""

from __future__ import annotations

import csv
from datetime import time
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from src.feature_mapping import FeatureMappingError
from src.mock_enrichment import MockEnrichmentError, mock_enrich_application_input
from src.prediction import PredictionError, PredictionResult, predict_application_input


PROJECT_ROOT = Path(__file__).resolve().parent
LOOKUP_DIR = PROJECT_ROOT / "docs"
PROCESSED_DATASET = PROJECT_ROOT / "data/processed/rta_cleaned.csv"


st.set_page_config(
    page_title="RTA Severity Desk",
    page_icon="▦",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_lookup(filename: str) -> list[dict[str, Any]]:
    with (LOOKUP_DIR / filename).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


@st.cache_data
def load_feature_values() -> dict[str, list[str]]:
    frame = pd.read_csv(PROCESSED_DATASET)
    return {
        column: sorted(frame[column].dropna().astype(str).unique().tolist())
        for column in (
            "age_band_of_driver",
            "type_of_vehicle",
            "day_of_week",
            "driving_experience",
        )
    }


def lookup_options(filename: str) -> tuple[dict[str, int], list[str]]:
    rows = load_lookup(filename)
    options = {row["display_name"] or "Unavailable": int(row["code"]) for row in rows}
    labels = list(options)
    return options, labels


def render_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');

        :root {
            --ink: #18252a;
            --muted: #64747a;
            --line: #d8e2df;
            --paper: #f5f8f5;
            --panel: #ffffff;
            --teal: #0d6b67;
            --teal-soft: #e0f0ed;
            --amber: #bd6d16;
            --red: #b9413d;
            --shadow: 0 16px 36px rgba(23, 47, 50, 0.08);
        }

        html, body, [class*="css"] {
            font-family: 'Manrope', sans-serif;
            color: var(--ink);
        }

        .stApp {
            background:
                radial-gradient(circle at 86% 4%, rgba(179, 218, 205, 0.34), transparent 28rem),
                linear-gradient(135deg, #f6f8f5 0%, #eef5f2 56%, #f9f8f2 100%);
        }

        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stSidebar"] { background: #173b3d; }
        [data-testid="stSidebar"] * { color: #e9f2ee; }
        [data-testid="stSidebar"] [data-testid="stMetricValue"] { color: #ffffff; }
        [data-testid="stSidebar"] hr { border-color: rgba(233, 242, 238, 0.18); }

        .block-container { max-width: 1380px; padding-top: 3.5rem; }
        h1, h2, h3 { letter-spacing: 0; }
        h1 { font-family: Georgia, serif; font-size: clamp(2.4rem, 5vw, 4.5rem); line-height: 0.98; }
        h2 { font-family: Georgia, serif; }
        .eyebrow {
            color: var(--teal);
            font-family: 'DM Mono', monospace;
            font-size: 0.72rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.5rem;
        }
        .lead { color: var(--muted); font-size: 1rem; max-width: 42rem; line-height: 1.7; }
        .section-label {
            color: var(--teal);
            font-family: 'DM Mono', monospace;
            font-size: 0.72rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin: 1.4rem 0 0.5rem;
        }
        .result-band {
            border: 1px solid var(--line);
            border-radius: 8px;
            box-shadow: var(--shadow);
            padding: 1.4rem 1.6rem 1.6rem;
            background: var(--panel);
            margin-bottom: 1rem;
        }
        .result-band.slight { border-top: 5px solid var(--teal); }
        .result-band.serious { border-top: 5px solid var(--amber); }
        .result-band.fatal { border-top: 5px solid var(--red); }
        .result-kicker {
            color: var(--muted);
            font-family: 'DM Mono', monospace;
            font-size: 0.7rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .result-value { font-family: Georgia, serif; font-size: 3.3rem; line-height: 1.1; margin: 0.25rem 0 0; }
        .result-note { color: var(--muted); margin: 0.45rem 0 0; }
        .source-pill {
            background: var(--teal-soft);
            border-radius: 999px;
            color: var(--teal);
            display: inline-block;
            font-family: 'DM Mono', monospace;
            font-size: 0.68rem;
            margin-top: 0.65rem;
            padding: 0.32rem 0.6rem;
            text-transform: uppercase;
        }
        div[data-testid="stForm"] {
            background: rgba(255, 255, 255, 0.82);
            border: 1px solid var(--line);
            border-radius: 8px;
            box-shadow: var(--shadow);
            padding: 1rem 1.2rem 0.7rem;
        }
        div[data-testid="stForm"] label,
        div[data-testid="stForm"] label p,
        div[data-testid="stForm"] [data-testid="stWidgetLabel"] p {
            color: var(--ink) !important;
        }
        div[data-testid="stForm"] h3,
        .result-value,
        div[data-testid="stProgress"] p,
        div[data-testid="stExpander"] p strong {
            color: var(--ink) !important;
        }
        div[data-testid="stFormSubmitButton"] button {
            background: var(--teal);
            border: 0;
            color: white;
            font-weight: 700;
            min-height: 2.8rem;
        }
        div[data-testid="stFormSubmitButton"] button:hover { background: #095451; color: white; }
        [data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.76);
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 0.8rem 1rem;
        }
        .empty-state {
            border: 1px dashed #a9c3bc;
            border-radius: 8px;
            color: var(--muted);
            padding: 3.5rem 2rem;
            text-align: center;
            background: rgba(255, 255, 255, 0.48);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown('<div class="eyebrow">Model 01 / POC</div>', unsafe_allow_html=True)
        st.markdown("## RTA Severity Desk")
        st.markdown(
            "A working interface for the Sri Lankan accident-severity model. "
            "The current enrichment layer is deterministic and mocked."
        )
        st.divider()
        st.markdown('<div class="section-label">Decision policy</div>', unsafe_allow_html=True)
        st.metric("Fatal threshold", "2%")
        st.metric("Serious threshold", "15%")
        st.caption("Fatal is checked first, then Serious, then Slight.")
        st.divider()
        st.markdown('<div class="section-label">Contract status</div>', unsafe_allow_html=True)
        st.markdown("**10 frozen features**")
        st.markdown("**3 mocked enrichments**")
        st.markdown("**1 calibrated Random Forest**")
        st.caption("Lookup codes remain identifiers; canonical text values are passed to the model.")


def render_probability_chart(prediction: PredictionResult) -> None:
    st.markdown('<div class="section-label">Model signal</div>', unsafe_allow_html=True)
    for label in ("Fatal", "Serious", "Slight"):
        probability = prediction.probabilities[label]
        left, right = st.columns([4, 1])
        with left:
            st.progress(probability, text=label)
        with right:
            st.markdown(f"**{probability:.1%}**")


def build_context_review_flags(
    violation_category: str,
    weather_value: str | None,
    light_value: str | None,
) -> list[str]:
    """Return transparent review flags separate from the learned severity decision."""
    flags = []
    if (
        violation_category == "impaired_driving"
        and weather_value in {"Raining", "Raining and Windy"}
        and light_value
        and light_value.startswith("Darkness")
    ):
        flags.append(
            "Impaired-driving cause combined with rain and darkness; review this context carefully."
        )
    return flags


def render_prediction(
    enriched: Any,
    prediction: PredictionResult,
    context_review_flags: list[str] | None = None,
) -> None:
    severity = prediction.predicted_severity.casefold()
    st.markdown('<div class="section-label">Assessment result</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="result-band {severity}">
            <div class="result-kicker">Threshold-aware severity decision</div>
            <div class="result-value">{prediction.predicted_severity}</div>
            <p class="result-note">Model 1 / {prediction.candidate.replace('_', ' ')}</p>
            <span class="source-pill">Enrichment source: mocked</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    for flag in context_review_flags or []:
        st.warning(
            f"Context review flag: {flag} This flag is separate from the model severity and is not a legal finding."
        )
    serious_probability = prediction.probabilities["Serious"]
    serious_threshold = prediction.decision_policy["serious_threshold"]
    if prediction.predicted_severity == "Slight" and serious_probability >= serious_threshold - 0.03:
        st.info(
            f"The Serious signal is near the decision threshold: {serious_probability:.1%} "
            f"versus {serious_threshold:.1%}."
        )
    render_probability_chart(prediction)

    with st.expander("Inspect enrichment and model payload", expanded=False):
        st.markdown("**Enrichment provenance**")
        provenance_rows = []
        for feature_name, item in enriched.enrichment.items():
            provenance_rows.append(
                {
                    "feature": feature_name,
                    "code": item["code"],
                    "canonical value": item["canonical_value"] or "Missing",
                    "display name": item["display_name"] or "Unavailable",
                    "source": item["source"],
                    "provider": item["provider"],
                }
            )
        st.dataframe(pd.DataFrame(provenance_rows), hide_index=True, width="stretch")
        st.markdown("**Canonical model features**")
        st.json(prediction.model_features)
        st.caption(
            "The codes above are retained for traceability. They are not passed to the trained model as numeric inputs."
        )


def run_assessment() -> None:
    feature_values = load_feature_values()
    weather_options, weather_labels = lookup_options("weather_conditions.csv")
    light_options, light_labels = lookup_options("light_conditions.csv")
    area_options, area_labels = lookup_options("road_area_catalogue.csv")
    violation_rows = load_lookup("violation_catalogue.csv")
    violation_options = {row["display_name"]: row for row in violation_rows}
    violation_labels = list(violation_options)

    st.markdown('<div class="eyebrow">Incident assessment / live POC</div>', unsafe_allow_html=True)
    st.title("Read the risk before the report is closed.")
    st.markdown(
        '<p class="lead">Enter the incident context, let the mock enrichment layer fill the environmental fields, and inspect the calibrated severity signal with its provenance intact.</p>',
        unsafe_allow_html=True,
    )

    form_column, result_column = st.columns([1.05, 0.95], gap="large")
    with form_column:
        st.markdown('<div class="section-label">Incident context</div>', unsafe_allow_html=True)
        with st.form("incident_assessment"):
            st.markdown("### Core inputs")
            violation_label = st.selectbox("Violation or accident cause", violation_labels, index=8)
            age_band = st.selectbox("Driver age band", feature_values["age_band_of_driver"], index=1)
            vehicle_class = st.selectbox("Vehicle class", feature_values["type_of_vehicle"], index=0)
            day_of_week = st.selectbox("Day of week", feature_values["day_of_week"], index=1)
            driving_experience = st.selectbox(
                "Driving experience",
                feature_values["driving_experience"],
                index=3,
            )
            incident_time = st.time_input("Incident time", value=time(13, 30), step=300)

            st.markdown('<div class="section-label">Mock enrichment</div>', unsafe_allow_html=True)
            weather_label = st.selectbox("Weather scenario", weather_labels, index=0)
            light_label = st.selectbox("Light condition", light_labels, index=0)
            area_label = st.selectbox("Road area", area_labels, index=2)
            submitted = st.form_submit_button("Run severity assessment", width="stretch")

        if submitted:
            base_payload = {
                "Violation Type / Accident Cause": violation_label,
                "Driver Age": age_band,
                "Vehicle Class": vehicle_class,
                "Day of Week": day_of_week,
                "Driving Experience": driving_experience,
                "Time": incident_time.strftime("%H:%M"),
            }
            try:
                enriched = mock_enrich_application_input(
                    base_payload,
                    weather_code=weather_options[weather_label],
                    light_code=light_options[light_label],
                    road_area_code=area_options[area_label],
                )
                prediction = predict_application_input(enriched.application_input)
            except (FeatureMappingError, MockEnrichmentError, PredictionError) as error:
                st.session_state.pop("assessment", None)
                st.error(str(error))
            else:
                context_review_flags = build_context_review_flags(
                    violation_options[violation_label]["category"],
                    enriched.application_input.get("Weather"),
                    enriched.application_input.get("Light Condition"),
                )
                st.session_state["assessment"] = (
                    enriched,
                    prediction,
                    context_review_flags,
                )

    with result_column:
        assessment = st.session_state.get("assessment")
        if assessment is None:
            st.markdown('<div class="section-label">Awaiting assessment</div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="empty-state"><strong>No incident assessed yet.</strong><br><br>The result, probability signal, and enrichment trail will appear here after submission.</div>',
                unsafe_allow_html=True,
            )
        else:
            render_prediction(*assessment)


render_styles()
render_sidebar()
run_assessment()
