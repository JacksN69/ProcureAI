FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PROCUREAI_DB=/data/procureai.duckdb PROCUREAI_REPORTS=/reports
WORKDIR /opt/procureai
RUN --mount=type=bind,target=/context --mount=type=tmpfs,target=/build \
    cp -r /context/src /context/pyproject.toml /build/ && \
    python -m pip install --no-cache-dir "/build[dashboard,ai]" && \
    python -m pip check && useradd --create-home --uid 10001 analyst
COPY app ./app
COPY .streamlit/config.toml .streamlit/config.toml
USER analyst
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3).read()"
CMD ["python","-m","streamlit","run","app/streamlit_app.py","--server.address=0.0.0.0","--server.port=8501"]
