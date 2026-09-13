from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_streamlit_app_submits_default_assessment():
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=90)

    app.run(timeout=90)
    assert not app.exception
    assert len(app.selectbox) == 8

    app.button[0].click().run(timeout=90)

    assert not app.exception
    assert not app.error
    assert any(
        severity in markdown.value
        for markdown in app.markdown
        for severity in ("Slight", "Serious", "Fatal")
    )


def test_streamlit_app_flags_impaired_driving_in_rain_and_darkness():
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=90)

    app.run(timeout=90)
    app.selectbox[0].select("Drunk driving")
    app.selectbox[5].select("Rainy")
    app.selectbox[6].select("Darkness with lights lit")
    app.button[0].click().run(timeout=90)

    assert not app.exception
    assert any("Context review flag" in warning.value for warning in app.warning)
    assert any("Serious signal is near the decision threshold" in info.value for info in app.info)