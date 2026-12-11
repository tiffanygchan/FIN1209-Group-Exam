"""QuantSight AI Streamlit dashboard."""

from datetime import date, datetime, timedelta, timezone
import os
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from quantsight.backtest import BENCHMARK_END, BENCHMARK_START, DEMO_END, DEMO_START, BacktestEngine
from quantsight.cohort import fixed_predictions, matched_scores
from quantsight.dashboard import (
    FEATURE_LABELS, MODEL_LABELS, TICKERS, DashboardUnavailable, Estimate, Market,
    estimate, latest_completed_session, models_for_ticker, published_through, read_market, saved_demo, version,
)
from quantsight.metrics import compare_candidates, score_by_regime, summarize
from quantsight.models import BASELINE_NAMES, MODEL_NAMES, InsufficientHistory
from quantsight.provider import HISTORY_START, STOCK_NAMES
from quantsight.sessions import NEW_YORK, completed_sessions, sessions


VIEWS = ("Overview", "Predictive Analytics", "Historical Backtesting", "Model Comparison",
         "Market Regime Analysis", "Methodology and Limitations")
TEAL, BLUE, AMBER, ROSE = "#45dec2", "#85aefb", "#f4c777", "#fb91a6"
DISPLAY_SCORES = {"accuracy": "Directional accuracy", "balanced_accuracy": "Balanced accuracy",
                  "precision": "Precision", "recall": "Recall", "f1": "F1-score"}

STYLE = """
<style>
.block-container {max-width: 1320px; padding: 2.4rem 2.75rem 3.4rem;}
[data-testid="stSidebar"] {border-right: 1px solid #233550;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top: 1.05rem;}
.qs-brand {font-weight: 750; letter-spacing: -.03em; color: #e9f0fc; font-size: 1.32rem; margin-bottom: 1.5rem;}
.qs-brand span, .qs-header h1 span {color: #45dec2;}
.qs-header {overflow: hidden; position: relative; padding: 1.8rem 2.1rem 1.6rem;
  margin-bottom: .35rem; border-radius: 1rem; border: 1px solid #2a4660;
  background: radial-gradient(ellipse at 92% 10%, #174447 0%, transparent 58%),
    linear-gradient(110deg, #101d33, #142941);}
.qs-header::after {content: ''; position: absolute; inset: 0 0 0 55%; pointer-events: none;
  opacity: .2; background: repeating-linear-gradient(120deg, transparent 0 27px, #479e99 28px, transparent 29px 54px);
  mask-image: linear-gradient(90deg, transparent, black);}
.qs-header h1 {color:#f0f6ff; margin: 0; padding:0; font-size: clamp(2rem,4.2vw,3.25rem);
  line-height:1.15; letter-spacing:-.055em;}
.qs-header p {color:#bed4e9; margin:.4rem 0 0; font-size:1.04rem;}
[data-testid="stMetric"] {background: #111f34; border: 1px solid #273c57; border-radius: .78rem;
  padding: .85rem 1rem; min-height: 118px;}
[data-testid="stMetricLabel"] p {color:#b7cbe2; font-weight: 550;}
[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums; font-size: clamp(1.45rem, 2.3vw, 2rem);}
.stCaption p {color: #a9bfdc;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-color: #2a3e58; border-radius: .8rem;}
@media (max-width: 640px) {
  .block-container {padding: 1.7rem 1rem 2rem;}
  .qs-header {padding: 1.2rem 1.1rem;}
  [data-testid="stMetric"] {min-height: 75px;}
}
</style>
"""


@st.cache_data(show_spinner=False)
def _market(path: Path, ticker: str, cache_version: tuple[int, int] | None) -> Market:
    return read_market(path, ticker)


@st.cache_data(show_spinner=False)
def _estimate(path: Path, directory: Path, ticker: str, cache_version: tuple, model_version: tuple) -> Estimate:
    return estimate(_market(path, ticker, cache_version), directory, path,
                    _models(path, directory, ticker, cache_version, model_version))


@st.cache_resource(show_spinner=False)
def _models(path: Path, directory: Path, ticker: str, cache_version: tuple, model_version: tuple) -> tuple[dict, dict]:
    return models_for_ticker(directory, path, ticker)


def _model_version(directory: Path) -> tuple:
    return version(directory / "manifest.json"), version(directory / "frozen-models.pkl")


@st.cache_data(show_spinner=False)
def _csv(path: Path, cache_version: tuple[int, int] | None) -> pd.DataFrame:
    return pd.read_csv(path)


def _records(path: Path) -> pd.DataFrame:
    try:
        return _csv(path, version(path))
    except (OSError, ValueError):
        return pd.DataFrame()


def _day(day: date) -> str:
    return f"{day:%b} {day.day}, {day.year}"


def _percent(value: float | None) -> str:
    return "—" if pd.isna(value) else f"{value:.1%}"


def _move(value) -> str:
    if pd.isna(value):
        return "Pending"
    return "Up" if value else "Not Up"


def _condition(row: pd.Series) -> tuple[str, str]:
    trend = "Warming up" if pd.isna(row.trend) else str(row.trend)
    if pd.isna(row.high_volatility):
        return trend, "Warming up"
    return trend, "High volatility" if row.high_volatility else "Normal volatility"


def _figure(title: str, height: int = 310) -> go.Figure:
    figure = go.Figure()
    figure.update_layout(
        height=height, font={"color": "#cbdaed", "size": 12}, paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", margin={"l": 54, "r": 18, "t": 34, "b": 42},
        yaxis={"title": title, "gridcolor": "#233652", "zerolinecolor": "#496078"},
        xaxis={"showgrid": False, "tickformat": "%b %d", "nticks": 7},
        hovermode="x unified", hoverlabel={"bgcolor": "#142741", "font_color": "#edf5ff"},
        legend={"orientation": "h", "y": 1.16, "x": 0},
    )
    return figure


def _series(figure: go.Figure, rows: pd.DataFrame, values: pd.Series, label: str, color: str,
            *, main: bool = False) -> None:
    figure.add_scatter(x=rows.index, y=values, mode="lines", name=label,
                       line={"color": color, "width": 2.45 if main else 1.6},
                       fill="tozeroy" if main else None, fillcolor="rgba(69, 222, 194, 0.07)")


def _chart(figure: go.Figure, alt: str, key: str) -> None:
    st.plotly_chart(figure, theme=None, width="stretch", key=key, alt=alt,
                    config={"displaylogo": False, "scrollZoom": False, "displayModeBar": False})


def _prices(rows: pd.DataFrame, averages: bool) -> go.Figure:
    figure = _figure("USD per share")
    adjusted = rows.split_neutral_close.dropna()
    factor = rows.loc[adjusted.index[-1], "raw_close"] / adjusted.iloc[-1] if not adjusted.empty else 1.0
    close = rows.split_neutral_close * factor
    _series(figure, rows, close, "Close", TEAL, main=True)
    if averages:
        _series(figure, rows, rows.sma_20 * factor, "20-session SMA", BLUE)
        _series(figure, rows, rows.ema_50 * factor, "50-session EMA", AMBER)
    plotted = pd.concat([pd.Series(trace.y) for trace in figure.data]).dropna()
    if not plotted.empty:
        lower, upper = plotted.min(), plotted.max()
        padding = max((upper - lower) * 0.09, upper * 0.01)
        figure.update_yaxes(range=[lower - padding, upper + padding])
    figure.update_yaxes(tickprefix="$")
    return figure


def _candles(market: Market, count: int) -> go.Figure:
    ticker = market.snapshot.ticker
    bars = [bar for bar in market.snapshot.rows.bars if bar.symbol == ticker][-count:]
    days = [bar.session.isoformat() for bar in bars]
    colors = [TEAL if bar.close >= bar.open else ROSE for bar in bars]
    chart = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=.06, row_heights=[.74, .26])
    chart.add_trace(go.Candlestick(x=days, open=[bar.open for bar in bars], high=[bar.high for bar in bars],
                                   low=[bar.low for bar in bars], close=[bar.close for bar in bars],
                                   increasing_line_color=TEAL, decreasing_line_color=ROSE, name="Daily OHLC"),
                    row=1, col=1)
    chart.add_trace(go.Bar(x=days, y=[bar.volume for bar in bars], name="Shares traded", marker_color=colors),
                    row=2, col=1)
    chart.update_layout(height=450, showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)", font_color="#cbdaed", xaxis_rangeslider_visible=False,
                        margin={"l": 62, "r": 18, "t": 14, "b": 40})
    chart.update_xaxes(showgrid=False, tickformat="%b %d", nticks=7)
    chart.update_yaxes(gridcolor="#233652", title_text="USD", tickprefix="$", row=1, col=1)
    chart.update_yaxes(gridcolor="#233652", title_text="Shares", row=2, col=1)
    return chart


def _overview(market: Market) -> None:
    frame, snapshot = market.features, market.snapshot
    latest = frame.iloc[-1]
    trend, volatility = _condition(latest)
    delta = None if pd.isna(latest.return_1d) else f"{latest.return_1d:+.2%} vs prior session"
    columns = st.columns(4)
    columns[0].metric("Latest close", f"${latest.raw_close:,.2f}", delta=delta)
    columns[1].metric("Data through", _day(latest.name))
    columns[2].metric("Market trend", trend)
    columns[3].metric("Volatility condition", volatility)

    price, context = st.columns([2.35, 1])
    with price:
        st.subheader(f"{snapshot.ticker} closing price")
        st.caption("Last 126 available sessions · split-adjusted to latest share units")
        _chart(_prices(frame.tail(126), True), f"Historical {snapshot.ticker} closes and moving averages", "overview_close")
    with context:
        with st.container(border=True):
            st.subheader("Reading the market")
            st.markdown(f"**Trend · {trend}**  \n**Risk condition · {volatility}**")
            st.caption("Trend uses SPY’s distance from its 50-session moving average and the slope of that average.")
            st.caption("High volatility means the current 20-session reading exceeds the 80th percentile of its prior year.")
            if pd.notna(latest.rsi_14):
                st.markdown(f"**{snapshot.ticker} RSI** · {latest.rsi_14:.1f} out of 100")
            if pd.notna(latest.relative_volume):
                st.markdown(f"**{snapshot.ticker} volume** · {1 + latest.relative_volume:.2f}× its 20-session average")


def _prediction(market: Market, directory: Path, cache: Path, now: datetime) -> None:
    st.header("Predictive Analytics")
    ticker = market.snapshot.ticker
    try:
        result = _estimate(cache, directory, ticker, version(cache), _model_version(directory))
    except DashboardUnavailable as error:
        st.warning(str(error))
    else:
        trend, volatility = _condition(market.features.iloc[-1])
        st.markdown(f"**{ticker} forecast target** · {_day(result.target)} &nbsp; | &nbsp; **SPY** · {trend} · {volatility}")
        st.caption(f"Target session · {_day(result.target)}   |   Inputs through {_day(result.origin)}")
        if now >= result.opens_at:
            st.info("Historical reconstruction from the latest cached close. The target’s pre-open window has passed.")
        else:
            st.info("Next-session estimate from the latest published inputs.")
        columns = st.columns([1, 1, 1.7])
        columns[0].metric("Estimated direction", _move(result.predicted_up))
        columns[1].metric("Estimated P(Up)", _percent(result.probability_up))
        columns[2].metric("Prediction model", result.label)
        st.caption(f"An Up call requires P(Up) above {_percent(result.threshold)}. Prices shown below are historical closes.")
        if result.low_confidence:
            st.warning("Low confidence · The estimated probability is within five percentage points of the decision cutoff.")
        st.subheader("Influential inputs")
        if result.influences:
            st.dataframe(pd.DataFrame([
                {"Input": FEATURE_LABELS.get(effect.feature, effect.feature),
                 "Effect on estimated P(Up)": f"{effect.effect_on_probability * 100:+.2f} pp"}
                for effect in result.influences
            ]), hide_index=True, width="stretch")
            st.caption("Each effect compares the estimate with one input replaced by its training median. This measures model sensitivity.")
        elif result.influence_note:
            st.caption(result.influence_note)

    st.subheader("Price and technical indicators")
    left, right = st.columns([1.55, 1])
    indicator = left.selectbox("Chart", ("Price and averages", "Candlestick", "RSI", "MACD", "Volume and volatility"),
                               key="technical_indicator")
    window = right.selectbox("History", ("1 month", "3 months", "6 months", "1 year"), index=2)
    count = {"1 month": 21, "3 months": 63, "6 months": 126, "1 year": 252}[window]
    rows = market.features.tail(count)
    if indicator == "Price and averages":
        figure = _prices(rows, True)
        st.caption("Prices and moving averages use the latest share units in the cache.")
    elif indicator == "Candlestick":
        figure = _candles(market, count)
        st.caption("Daily open, high, low, and close with share volume. Raw prices can jump at stock splits.")
    elif indicator == "RSI":
        figure = _figure("RSI")
        _series(figure, rows, rows.rsi_14, "14-session RSI", TEAL)
        for level in (30, 70):
            figure.add_hline(y=level, line_dash="dot", line_color="#7089a5")
        figure.update_yaxes(range=[0, 100])
        st.caption("RSI measures the strength of recent moves on a 0–100 scale.")
    elif indicator == "MACD":
        figure = _figure("Percent of close")
        _series(figure, rows, rows.macd * 100, "MACD", TEAL)
        _series(figure, rows, rows.macd_signal * 100, "Signal", AMBER)
        figure.add_bar(x=rows.index, y=rows.macd_histogram * 100, name="Histogram", marker_color="#426a91")
        st.caption("MACD tracks the gap between short and long exponential averages. Values are scaled to the closing price.")
    else:
        figure = _figure("Volume vs average (×)")
        figure.add_bar(x=rows.index, y=rows.relative_volume + 1, name="Relative volume", marker_color=BLUE)
        figure.add_scatter(x=rows.index, y=rows.volatility_20 * 100, name="Annualized volatility",
                           line={"color": TEAL, "width": 2}, yaxis="y2")
        figure.update_layout(yaxis2={"title": "Volatility %", "overlaying": "y", "side": "right",
                                     "showgrid": False}, margin={"l": 54, "r": 64, "t": 34, "b": 42})
        st.caption("Volume is shown relative to its 20-session average. Volatility uses annualized daily price changes.")
    _chart(figure, f"Historical {indicator.lower()} for {market.snapshot.ticker}", "technical_chart")


def _use_demo() -> None:
    st.session_state.update(backtest_start=DEMO_START, backtest_end=DEMO_END, backtest_window=(DEMO_START, DEMO_END))


def _engine(market: Market) -> BacktestEngine:
    signature = (market.snapshot.ticker, market.snapshot.snapshot_id)
    if st.session_state.get("replay_signature") != signature:
        original = market.features.assign(features_ready=market.features.technical_ready & market.features.regime_ready)
        st.session_state.replay_engine = BacktestEngine(original, ticker=market.snapshot.ticker,
                                                        snapshot_id=market.snapshot.snapshot_id)
        st.session_state.replay_signature = signature
        st.session_state.replay_results = {}
        st.session_state.benchmark_rows = None
    return st.session_state.replay_engine


def _replay(market: Market, directory: Path, start: date, end: date) -> pd.DataFrame:
    cached = saved_demo(directory, market.snapshot, start, end)
    if cached is not None:
        return cached
    engine = _engine(market)
    results = st.session_state.replay_results
    if (start, end) not in results:
        with st.spinner("Running chronological backtest from local market data…"):
            results[(start, end)] = engine.replay(start, end)
    return results[(start, end)]


def _outcome_chart(correct: int, incorrect: int) -> go.Figure:
    chart = _figure("Sessions", height=220)
    labels, counts = ["Correct", "Incorrect"], [correct, incorrect]
    chart.add_bar(x=labels, y=counts, text=counts, textposition="outside", cliponaxis=False,
                  marker_color=[TEAL, ROSE], hovertemplate="%{x}: %{y}<extra></extra>")
    chart.update_layout(margin={"l": 46, "r": 12, "t": 22, "b": 36}, bargap=.52)
    chart.update_yaxes(range=[0, max(counts) * 1.2])
    return chart


def _backtest(market: Market, directory: Path, optimization: Path, cache: Path) -> None:
    st.header("Historical Backtesting")
    ticker = market.snapshot.ticker
    active = st.session_state.setdefault("backtest_window", (DEMO_START, DEMO_END))
    inputs = st.columns([1, 1, 1.6])
    latest = max(DEMO_END, market.features.index[-1], date.today()) + timedelta(days=7)
    start = inputs[0].date_input("Start date", value=active[0], min_value=HISTORY_START, max_value=latest,
                                 key="backtest_start")
    end = inputs[1].date_input("End date", value=active[1], min_value=HISTORY_START, max_value=latest,
                               key="backtest_end")
    fixed_options = ("champion", "phase3_forest")
    choices = MODEL_NAMES + BASELINE_NAMES + fixed_options
    model = inputs[2].selectbox("Replay model", choices, index=2 if ticker == "AAPL" else choices.index("champion"),
                                format_func=MODEL_LABELS.get, key=f"backtest_model_{ticker}")
    fixed = model in fixed_options
    if fixed:
        st.caption("Exploratory fixed-settings replay · weights use this stock’s pre-benchmark outcomes. "
                   "Targets begin November 3, 2025.")
    else:
        st.caption("Phase 3 walk-forward replay · monthly refits use outcomes known before each fit.")
    first, second, _ = st.columns([1.0, 1.6, 2.0])
    if first.button("Run backtest", key="run_backtest", type="primary", width="stretch"):
        if start > end:
            st.error("Start date must be on or before end date.")
            return
        active = (start, end)
        st.session_state.backtest_window = active
    second.button("Nov 2–Dec 2, 2026 demo", key="demo_preset", on_click=_use_demo, width="stretch")

    start, end = active
    st.subheader(f"{_day(start)} – {_day(end)}")
    try:
        if fixed:
            if end < BENCHMARK_START:
                st.info("The fixed model supports replay targets beginning November 3, 2025. Choose a walk-forward model for earlier dates.")
                return
            _, fitted = _models(cache, optimization, ticker, version(cache), _model_version(optimization))
            rows = fixed_predictions(market.features, ticker, fitted, start, end)
        else:
            rows = _replay(market, directory, start, end)
    except (InsufficientHistory, ValueError) as error:
        st.warning(str(error))
        return
    rows = rows.loc[rows.model.eq(model)].sort_values("target_date")
    eligible_start = max(start, BENCHMARK_START) if fixed else start
    eligible = len(completed_sessions(sessions(eligible_start, end), market.snapshot.as_of))
    metric = summarize(rows, eligible_sessions=eligible)
    graded = rows.loc[rows.actual_up.notna()]
    if graded.empty:
        st.info("No completed outcomes with eligible forecasts are available for the selected dates.")
        if rows.empty:
            return
    else:
        correct = int(graded.correct.sum())
        st.caption(f"{metric.samples} of {eligible} completed sessions scored · {correct} correct · "
                   f"{metric.samples - correct} incorrect · graded through {_day(graded.target_date.max())}")
        if rows.actual_up.isna().any():
            st.info("Pending targets have no cached outcome and are excluded from the scores.")
        values = (metric.accuracy, metric.balanced_accuracy, metric.precision, metric.recall, metric.f1)
        for column, title, value in zip(st.columns(5), DISPLAY_SCORES.values(), values, strict=True):
            column.metric(title, _percent(value))
        histogram, matrix_panel = st.columns(2)
        with histogram:
            st.subheader("Prediction outcomes")
            _chart(_outcome_chart(correct, metric.samples - correct), "Counts of correct and incorrect predictions", "outcome_chart")
        with matrix_panel:
            st.subheader("Confusion matrix")
            matrix = pd.DataFrame(metric.confusion_matrix, index=["Actual Not Up", "Actual Up"],
                                  columns=["Predicted Not Up", "Predicted Up"])
            st.dataframe(matrix, width="stretch")
        with st.expander("What the metrics mean"):
            st.markdown("""- **Directional accuracy** · The fraction of all scored forecasts that matched the actual direction.
- **Balanced accuracy** · The average success rate for actual Up sessions and actual Not Up sessions. Each class counts equally.
- **Precision** · Of the sessions forecast Up, the fraction that actually rose.
- **Recall** · Of the sessions that actually rose, the fraction forecast Up.
- **F1-score** · A single measure that combines Up precision and recall, giving less credit when either is low.""")

    st.subheader("Actual versus predicted")
    records = pd.DataFrame({"Target session": rows.target_date, "Prediction": rows.predicted_up.map(_move),
                            "Actual": rows.actual_up.map(_move),
                            "Result": rows.correct.map(lambda value: "Pending" if pd.isna(value)
                                                       else "Correct" if value else "Incorrect"),
                            "P(Up)": rows.probability_up.map(_percent)})
    st.dataframe(records, hide_index=True, width="stretch", height=390)
    st.download_button("Download backtest CSV", rows.to_csv(index=False),
                       file_name=f"quantsight-{market.snapshot.ticker}-{model}-{start}-{end}.csv",
                       mime="text/csv", on_click="ignore", key="download_backtest")


def _display_scores(scores: pd.DataFrame, key: str, columns: dict[str, str]) -> pd.DataFrame:
    result = pd.DataFrame({"Model": scores[key].map(lambda value: MODEL_LABELS.get(value, value))})
    for field, label in columns.items():
        if field in scores:
            result[label] = scores[field] if field == "samples" else scores[field].map(_percent)
    return result


def _score_bars(scores: pd.DataFrame, labels: pd.Series, balance: str) -> go.Figure:
    chart = _figure("", height=min(500, 128 + len(scores) * 40))
    for field, title, color in (("accuracy", "Directional accuracy", TEAL),
                                (balance, "Balanced accuracy", BLUE)):
        if field in scores:
            chart.add_bar(x=scores[field], y=labels, name=title, orientation="h", marker_color=color,
                          hovertemplate="%{y} · %{x:.1%}<extra>%{fullData.name}</extra>")
    chart.update_layout(barmode="group", hovermode="closest", margin={"l": 18, "r": 12, "t": 40, "b": 36})
    chart.update_xaxes(range=[0, 1], tickformat=".0%", showgrid=True, gridcolor="#233652")
    chart.update_yaxes(automargin=True, categoryorder="array", categoryarray=labels.to_list()[::-1], showgrid=False)
    return chart


def _comparison_chart(scores: pd.DataFrame, key: str, balance: str = "balanced_accuracy") -> None:
    names = scores[key].map(lambda value: MODEL_LABELS.get(value, value))
    _chart(_score_bars(scores, names, balance), "Directional and balanced accuracy by candidate", "comparison_bar")


def _legacy_records(market: Market, directory: Path, tag: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    if market.snapshot.ticker == "AAPL":
        scores, regimes = (_records(directory / f"{tag}-{kind}.csv") for kind in ("scores", "regimes"))
        if not scores.empty and not regimes.empty:
            return scores, regimes
    engine = _engine(market)
    start, end = (BENCHMARK_START, BENCHMARK_END) if tag == "benchmark" else (DEMO_START, DEMO_END)
    if tag == "benchmark":
        if st.session_state.benchmark_rows is None:
            with st.spinner("Evaluating this ticker’s historical models from the local cache…"):
                st.session_state.benchmark_rows = engine.benchmark()
        rows = st.session_state.benchmark_rows
    else:
        rows = _replay(market, directory, start, end)
    completed = len(completed_sessions(sessions(start, end), market.snapshot.as_of))
    return compare_candidates(rows, eligible_sessions=completed), score_by_regime(rows)


@st.cache_data(show_spinner=False)
def _cohort_scores(cache: Path, directory: Path, cache_version: tuple, model_version: tuple,
                   start: date, end: date) -> tuple[pd.DataFrame, tuple[str, ...], int]:
    observations, as_of_dates, missing = {}, [], []
    for ticker in TICKERS:
        try:
            market = _market(cache, ticker, cache_version)
            _, fitted = _models(cache, directory, ticker, cache_version, model_version)
        except DashboardUnavailable:
            missing.append(ticker)
            continue
        rows = fixed_predictions(market.features, ticker, fitted, start, end)
        if not rows.actual_up.notna().any():
            missing.append(ticker)
            continue
        observations[ticker] = rows
        as_of_dates.append(market.snapshot.as_of)
    complete = len(completed_sessions(sessions(start, end), max(as_of_dates))) if as_of_dates else 0
    return matched_scores(observations, eligible_sessions=complete), tuple(missing), complete


def _exploratory(cache: Path, optimization: Path) -> None:
    st.info("Exploratory multi-stock comparison · the settings are shared and each stock has its own fitted weights. "
            "These historical outcomes do not count as fresh independent evaluation.")
    period = st.selectbox("Shared target window", ("Historical benchmark dates", "Demonstration dates"), key="cohort_period")
    start, end = (BENCHMARK_START, BENCHMARK_END) if period == "Historical benchmark dates" else (DEMO_START, DEMO_END)
    with st.spinner("Aligning stock histories and scoring fixed models…"):
        table, missing, eligible = _cohort_scores(cache, optimization, version(cache), _model_version(optimization), start, end)
    if missing:
        st.warning(f"Partial cohort · missing history or eligible forecasts for {', '.join(missing)}.")
    if table.empty:
        return
    st.caption(f"{_day(start)} – {_day(end)} · {table.samples.iloc[0]} matched targets out of {eligible} published sessions "
               f"· {table.ticker.nunique()} of {len(TICKERS)} stocks")
    champion = table.loc[table.model.eq("champion")]
    _chart(_score_bars(champion, champion.ticker, "balanced_accuracy"),
           "Fixed Logistic Regression accuracy on shared dates by ticker", "cohort_bar")
    display = _display_scores(table, "model", {"samples": "Sessions", "coverage": "Coverage", **DISPLAY_SCORES})
    display.insert(0, "Stock", table.ticker.map(lambda symbol: f"{symbol} · {STOCK_NAMES[symbol]}"))
    st.dataframe(display, hide_index=True, width="stretch")


def _comparison(market: Market, history: Path, optimization: Path, cache: Path) -> None:
    st.header("Model Comparison")
    period = st.selectbox("Evaluation record", ("Historical benchmark", "Demonstration replay",
                                                "Optimization validation", "Exploratory multi-stock",
                                                "Fresh independent evaluation"),
                          key="evaluation")
    if period == "Exploratory multi-stock":
        _exploratory(cache, optimization)
        return
    if period == "Fresh independent evaluation":
        if market.snapshot.ticker == "AAPL":
            st.info("Fresh independent results are pending. The optimized AAPL model is frozen for a prospective evaluation.")
        else:
            st.info(f"Fresh independent results are pending for {market.snapshot.ticker}. "
                    "A prospective run requires a recorded model freeze and pre-open forecasts.")
        st.markdown("The protocol records forecasts before the open and scores the next 60 scheduled sessions in order.")
        return
    if period == "Optimization validation":
        st.info("Validation only · matched expanding folds used during optimization. Independent performance remains unmeasured.")
        if market.snapshot.ticker != "AAPL":
            st.warning(f"There is no saved optimization validation run for {market.snapshot.ticker}. "
                       "Choose Exploratory multi-stock to see the fixed-settings comparison.")
            return
        st.caption("AAPL · pre-benchmark outcomes only · the original Forest recipe used the same validation dates.")
        scores = _records(optimization / "validation-scores.csv")
        if not scores.empty:
            columns = {"samples": "Sessions", "accuracy": "Directional accuracy",
                       "mean_balanced_accuracy": "Mean balanced accuracy", "f1": "F1-score",
                       "predicted_up_rate": "Up calls", "not_up_recall": "Not Up recall"}
            _comparison_chart(scores, "method", balance="mean_balanced_accuracy")
            st.dataframe(_display_scores(scores, "method", columns), hide_index=True, width="stretch")
            return
    else:
        tag, start, end = ("benchmark", BENCHMARK_START, BENCHMARK_END) if period == "Historical benchmark" else (
            "demo", DEMO_START, DEMO_END)
        if tag == "benchmark":
            st.info("Phase 3 historical benchmark · the original models were frozen before these outcomes were scored.")
        else:
            st.info("Phase 3 demonstration replay · monthly refits used information available at each forecast time.")
        st.caption(f"Requested target dates · {_day(start)} – {_day(end)}")
        try:
            scores, _ = _legacy_records(market, history, tag)
        except (DashboardUnavailable, InsufficientHistory) as error:
            st.warning(str(error))
            return
        if not scores.empty:
            _comparison_chart(scores, "model")
            st.dataframe(_display_scores(scores, "model", {"samples": "Sessions", **DISPLAY_SCORES}),
                         hide_index=True, width="stretch")
            return
    st.warning("The saved evaluation file is unavailable in this workspace.")


def _regimes(market: Market, directory: Path) -> None:
    st.header("Market Regime Analysis")
    trend, volatility = _condition(market.features.iloc[-1])
    current = st.columns(2)
    current[0].metric("Latest SPY trend", trend)
    current[1].metric("Latest SPY volatility", volatility)
    st.caption("Trend and volatility are separate classifications. A bullish, bearish, or sideways session can have high volatility.")
    period = st.selectbox("Regime breakdown", ("Historical benchmark", "Demonstration replay"))
    tag = "benchmark" if period == "Historical benchmark" else "demo"
    try:
        comparison, scores = _legacy_records(market, directory, tag)
    except (DashboardUnavailable, InsufficientHistory) as error:
        st.warning(str(error))
        return
    if scores.empty:
        st.warning("Saved regime scores are unavailable for this evaluation.")
        return
    models = list(scores.model.unique())
    model = st.selectbox("Breakdown model", models, index=models.index("forest_standard") if "forest_standard" in models else 0,
                         format_func=MODEL_LABELS.get)
    selected = scores.loc[scores.model.eq(model)].rename(columns={"condition": "Condition"})
    table = selected.loc[:, ["Condition", "samples", "accuracy"]].rename(columns={"samples": "Sessions", "accuracy": "Accuracy"})
    table["Accuracy"] = table["Accuracy"].map(_percent)
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption("The volatility categories overlap the trend categories. Counts describe scored outcomes.")
    st.subheader("Did regime features help?")
    if "regime_delta" not in comparison:
        st.caption("A paired comparison is unavailable for this period.")
        return
    for name, label in (("logistic_regime", "Logistic Regression"), ("forest_regime", "Random Forest")):
        values = comparison.loc[comparison.model.eq(name), "regime_delta"].dropna()
        if not values.empty:
            value = values.iloc[0] * 100
            interpretation = "higher" if value > 0 else "lower" if value < 0 else "unchanged"
            st.markdown(f"**{label}** · **{value:+.2f} percentage points**, {interpretation} balanced accuracy with regime inputs.")
    st.caption("Each paired comparison uses identical dates. The effect can vary by estimator and period.")


def _methodology() -> None:
    st.header("Methodology and Limitations")
    st.markdown("""
**What is being predicted?** Up means the next trading session closes higher in equivalent share units. Flat and lower closes count as Not Up. The model estimates the probability of Up using daily prices, volume, and technical indicators.

**How does the model learn?** Logistic Regression combines indicator values to estimate a probability. Random Forest averages many decision trees. The optimized model also uses the stock’s strength relative to SPY and changes in trading volume.

**What is chronological validation?** Training examples come before validation examples. Feature, model, and probability settings are selected using earlier completed outcomes. The original historical benchmark freezes its model before scoring the holdout. The optimized model has a separate prospective evaluation pending.

**How does walk-forward backtesting work?** The replay refits at monthly checkpoints and then grades the forecast against the next completed close. Indicators use the current and earlier published bars. Training labels precede each fit cutoff, and a missing target never becomes a correct or incorrect result.

**What are the limitations?** AAPL, MSFT, NVDA, AMZN, and TSLA use their own cached bars and SPY as a shared market proxy. Exploratory comparisons use common historical dates. The optimized model has no fresh independent score yet. A short date range or a rare regime can have very few examples. Forecast probabilities are estimates and regime effects vary. Cached bars reflect the available provider snapshot. No future price levels are estimated.
""")
    st.info("QuantSight AI is for academic purposes.")


def main() -> None:
    st.set_page_config(page_title="QuantSight AI", layout="wide", initial_sidebar_state="auto")
    st.markdown(STYLE, unsafe_allow_html=True)
    root = Path(__file__).resolve().parent
    data = Path(os.environ.get("QUANTSIGHT_DATA_DIR", root / ".quantsight"))
    cache, history, optimization = data / "alpaca-sip.sqlite", data / "phase3-aapl", data / "optimization-aapl-v1"
    with st.sidebar:
        st.markdown('<div class="qs-brand">QuantSight <span>AI</span></div>', unsafe_allow_html=True)
        ticker = st.selectbox("Stock ticker", TICKERS, format_func=lambda sym: f"{sym} · {STOCK_NAMES[sym]}", key="ticker")
        view = st.radio("View", VIEWS, key="navigation")
        st.caption("Local market history · U.S. trading sessions")
        with st.expander("Refresh local data"):
            st.code('cd "$HOME/Desktop/FIN1209-Group-Exam" && ./setup_alpaca.sh', language="zsh")
            st.caption("Enter your Alpaca credentials at the Terminal’s hidden prompts, then reload this page.")

    st.markdown('<div class="qs-header"><h1>QuantSight <span>AI</span></h1>'
                '<p>See beyond the numbers.</p></div>', unsafe_allow_html=True)
    st.caption("Educational project, not financial advice.")
    if view == "Methodology and Limitations":
        _methodology()
        return

    try:
        market = _market(cache, ticker, version(cache))
    except DashboardUnavailable as error:
        st.warning(str(error))
        return

    now = datetime.now(timezone.utc)
    latest = market.snapshot.latest_available_dates[ticker]
    latest_market = market.snapshot.latest_available_dates["SPY"]
    published = published_through(now)
    closed = latest_completed_session(now)
    status = "Cached · up to date" if published and min(latest, latest_market) >= published else "Cached · stale"
    st.caption(f"{ticker} · {STOCK_NAMES[ticker]}  |  {market.snapshot.rows.source} {market.snapshot.rows.feed.upper()}  |  "
               f"{status}  |  Market data through {_day(latest)} · New York session date")
    if published and min(latest, latest_market) < published:
        st.caption(f"Latest published exchange session · {_day(published)}. Use the local refresh command to catch up.")
    if closed and closed != published:
        st.caption(f"Latest completed exchange session · {_day(closed)}. Daily bars are awaiting the publication cutoff.")
    if latest_market < latest:
        st.warning(f"SPY history ends {_day(latest_market)}. A newer stock session may lack regime inputs.")
    if view == "Overview":
        _overview(market)
    elif view == "Predictive Analytics":
        _prediction(market, optimization, cache, now)
    elif view == "Historical Backtesting":
        _backtest(market, history, optimization, cache)
    elif view == "Model Comparison":
        _comparison(market, history, optimization, cache)
    else:
        _regimes(market, history)


if __name__ == "__main__":
    main()
