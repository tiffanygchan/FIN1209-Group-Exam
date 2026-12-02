import json
import math
import pickle
import sqlite3
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path

import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier
from streamlit.testing.v1 import AppTest

from quantsight.data import SCHEMA
from quantsight.sessions import sessions


APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def dashboard_cache(tmp_path, monkeypatch):
    from quantsight.dashboard import read_market

    monkeypatch.setenv("QUANTSIGHT_DATA_DIR", str(tmp_path))
    schedule = sessions(date(2016, 1, 4), date(2026, 12, 1))
    with sqlite3.connect(tmp_path / "alpaca-sip.sqlite") as connection:
        connection.executescript(SCHEMA)
        for ticker, base in (("AAPL", 160), ("NVDA", 95), ("SPY", 510)):
            bars = []
            for i, day in enumerate(schedule.index):
                close = base + i * 0.11 + math.sin(i / 11) * 6
                bars.append((ticker, day.isoformat(), close, close + 1, close - 1, close,
                             8_000_000 + i, "2026-12-02T15:29:12+00:00"))
            connection.executemany("INSERT INTO bars VALUES (?, ?, ?, ?, ?, ?, ?, ?)", bars)

    market = read_market(tmp_path / "alpaca-sip.sqlite", "AAPL")
    from quantsight.optimization import cached_research_frame
    training, _ = cached_research_frame(tmp_path / "alpaca-sip.sqlite", "AAPL")
    classifier = DummyClassifier(strategy="prior").fit(pd.DataFrame({"rsi_14": range(25)}), [0] * 12 + [1] * 13)
    model = {"estimator": classifier, "columns": ("rsi_14",), "calibrator": None,
             "calibration": "raw", "threshold": 0.55}
    artifacts = tmp_path / "optimization-aapl-v1"
    artifacts.mkdir()
    payload = pickle.dumps({"champion": (model,), "baseline": model})
    settings = {"specification": {"family": "logistic", "feature_set": "technical", "parameters": [1.0],
                                  "class_weight": "balanced"}, "calibration": "raw", "threshold": 0.55}
    (artifacts / "frozen-models.pkl").write_bytes(payload)
    (artifacts / "manifest.json").write_text(json.dumps({
        "ticker": "AAPL", "winner": "logistic", "snapshot_id": training.snapshot_id,
        "frozen_artifact_sha256": sha256(payload).hexdigest(), "frozen_at_utc": "2026-12-02 16:23:29+00:00",
        "champion": [settings], "baseline": {**settings, "threshold": .50},
    }))
    pd.DataFrame([{"method": "logistic", "accuracy": .50, "mean_balanced_accuracy": .50, "samples": 2}]).to_csv(
        artifacts / "validation-scores.csv", index=False)

    history = tmp_path / "phase3-aapl"
    history.mkdir()
    (history / "provenance.json").write_text(json.dumps({"ticker": "AAPL", "snapshot_id": market.snapshot.snapshot_id}))
    pd.DataFrame([
        {"target_date": "2026-11-30", "origin_date": "2026-11-27", "model": "forest_standard", "predicted_up": True,
         "actual_up": True, "probability_up": .58, "low_confidence": False, "correct": True},
        {"target_date": "2026-12-01", "origin_date": "2026-11-30", "model": "forest_standard", "predicted_up": True,
         "actual_up": False, "probability_up": .52, "low_confidence": True, "correct": False},
        {"target_date": "2026-12-02", "origin_date": "2026-12-01", "model": "forest_standard", "predicted_up": True,
         "actual_up": None, "probability_up": .53, "low_confidence": True, "correct": None},
    ]).assign(ticker="AAPL", snapshot_id=market.snapshot.snapshot_id).to_csv(history / "demo-predictions.csv", index=False)
    pd.DataFrame([
        {"model": "forest_standard", "accuracy": .50, "balanced_accuracy": .50, "samples": 2},
        {"model": "forest_regime", "accuracy": .50, "balanced_accuracy": .55, "samples": 2, "regime_delta": .05},
    ]).to_csv(history / "benchmark-scores.csv", index=False)
    pd.DataFrame([{"model": "forest_standard", "condition": "Bullish", "samples": 2, "accuracy": .5}]).to_csv(
        history / "benchmark-regimes.csv", index=False)


def test_overview_and_unavailable_ticker_keep_source_separate(dashboard_cache):
    app = AppTest.from_file(APP).run()
    assert not app.exception
    assert any(metric.label == "Latest close" for metric in app.metric)
    assert any("Alpaca SIP" in caption.value for caption in app.caption)
    assert any(metric.value == "Dec 1, 2026" for metric in app.metric)
    app.selectbox(key="ticker").select("MSFT").run()
    assert not app.exception and any("MSFT" in warning.value for warning in app.warning)
    assert not app.metric


def test_forecast_uses_frozen_model_and_labels_pending_session(dashboard_cache):
    app = AppTest.from_file(APP).run()
    app.radio(key="navigation").set_value("Predictive Analytics").run()
    assert not app.exception
    assert app.metric[0].value == "Not Up"
    assert app.metric[1].value == "52.0%"
    assert any("Low confidence" in warning.value for warning in app.warning)
    assert any("Dec 2, 2026" in caption.value for caption in app.caption)
    assert any("Influential inputs" in title.value for title in app.subheader)
    assert app.get("plotly_chart")


def test_backtest_grades_completed_targets_and_keeps_pending_rows(dashboard_cache):
    app = AppTest.from_file(APP).run()
    app.radio(key="navigation").set_value("Historical Backtesting").run()
    assert not app.exception
    results = app.dataframe[-1].value
    assert list(results["Result"]) == ["Correct", "Incorrect", "Pending"]
    assert list(results["Actual"].iloc[:2]) == ["Up", "Not Up"]
    assert any(metric.label == "Directional accuracy" and metric.value == "50.0%" for metric in app.metric)
    assert app.get("download_button")
    app.date_input(key="backtest_start").set_value(date(2026, 12, 3))
    app.button(key="run_backtest").click().run()
    assert any("Start date" in error.value for error in app.error)


def test_model_comparison_and_regimes_distinguish_evaluation_types(dashboard_cache):
    app = AppTest.from_file(APP).run()
    app.radio(key="navigation").set_value("Model Comparison").run()
    assert not app.exception and any("Random Forest" in str(table.value) for table in app.dataframe)
    assert app.get("plotly_chart")
    app.selectbox(key="evaluation").select("Optimization validation").run()
    assert any("Validation" in info.value for info in app.info)
    assert any("Logistic Regression" in str(table.value) for table in app.dataframe)
    app.selectbox(key="evaluation").select("Fresh independent evaluation").run()
    assert not app.dataframe and any("pending" in info.value.lower() for info in app.info)
    app.radio(key="navigation").set_value("Market Regime Analysis").run()
    assert not app.exception and "Bullish" in str(app.dataframe[0].value)
    assert any("5.00" in item.value for item in app.markdown)


def test_missing_cache_has_recovery_message(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTSIGHT_DATA_DIR", str(tmp_path))
    app = AppTest.from_file(APP).run()
    assert not app.exception and any("cache" in item.value.lower() for item in app.warning)
    assert not app.metric


def test_price_chart_uses_recent_share_scale_and_does_not_force_zero():
    from app import _prices

    values = pd.DataFrame({"split_neutral_close": [1360.0, 1400.0], "raw_close": [340.0, 350.0],
                           "sma_20": [1340.0, 1360.0], "ema_50": [1300.0, 1320.0]},
                          index=[date(2026, 11, 30), date(2026, 12, 1)])
    chart = _prices(values, averages=True)
    assert list(chart.data[0].y) == [340.0, 350.0]
    assert chart.layout.yaxis.range[0] > 300
    assert chart.layout.yaxis.range[1] > 350


def test_available_nvda_uses_its_own_prices_and_forecast(dashboard_cache):
    app = AppTest.from_file(APP, default_timeout=15).run()
    aapl_price = app.metric[0].value
    app.selectbox(key="ticker").select("NVDA").run()
    assert not app.exception and app.metric[0].value != aapl_price
    assert "NVDA · NVIDIA" in app.selectbox(key="ticker").options
    app.radio(key="navigation").set_value("Predictive Analytics").run()
    assert not app.exception and any("NVDA" in caption.value for caption in app.caption)
    assert app.metric[0].value in ("Up", "Not Up") and app.metric[1].value != "52.0%"
    app.selectbox(key="technical_indicator").select("Candlestick").run()
    chart = json.loads(app.get("plotly_chart")[-1].proto.spec)
    assert [series["type"] for series in chart["data"]] == ["candlestick", "bar"]
    assert chart["data"][0]["x"][-1] == "2026-12-01"


def test_exploratory_view_lists_all_available_and_missing_stocks(dashboard_cache):
    app = AppTest.from_file(APP, default_timeout=15).run()
    app.radio(key="navigation").set_value("Model Comparison").run()
    app.selectbox(key="evaluation").select("Exploratory multi-stock").run()
    assert not app.exception
    assert any("MSFT, AMZN, TSLA" in message.value for message in app.warning)
    assert set(app.dataframe[-1].value["Stock"]) == {"AAPL · Apple", "NVDA · NVIDIA"}
    assert app.dataframe[-1].value["Sessions"].eq(250).all()


def test_latest_completed_exchange_session_can_precede_data_publication():
    from quantsight.dashboard import latest_completed_session, published_through

    after_close = datetime(2026, 12, 2, 22, tzinfo=timezone.utc)
    assert latest_completed_session(after_close) == date(2026, 12, 2)
    assert published_through(after_close) == date(2026, 12, 1)
