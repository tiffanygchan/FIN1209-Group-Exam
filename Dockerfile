FROM ghcr.io/astral-sh/uv:0.13.12 AS uv
FROM scratch AS locked_wheels
FROM python:3.12-slim

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_NO_ENV_FILE=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src \
    QUANTSIGHT_DATA_DIR=/data

COPY pyproject.toml uv.lock ./
RUN --mount=type=bind,from=locked_wheels,target=/wheels \
    --mount=type=cache,target=/root/.cache/uv \
    uv export --locked --no-dev --no-emit-project --output-file=/tmp/requirements.txt > /dev/null \
    && uv venv \
    && if [ -n "$(ls -A /wheels)" ]; then \
        uv pip sync --offline --no-index --find-links=/wheels --require-hashes /tmp/requirements.txt; \
    else \
        uv pip sync --require-hashes /tmp/requirements.txt; \
    fi \
    && rm /tmp/requirements.txt

COPY src/quantsight/ ./src/quantsight/
COPY app.py ./
COPY .streamlit/config.toml ./.streamlit/config.toml
RUN mkdir /data \
    && useradd --create-home --uid 10001 quantsight

USER quantsight
EXPOSE 8501
HEALTHCHECK --interval=15s --timeout=5s --start-period=15s \
    CMD ["/app/.venv/bin/python", "-c", "from urllib.request import urlopen; assert urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3).read() == b'ok'"]
CMD ["/app/.venv/bin/python", "-m", "streamlit", "run", "app.py", "--server.headless=true", "--server.address=0.0.0.0", "--server.port=8501"]
