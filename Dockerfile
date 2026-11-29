FROM ghcr.io/astral-sh/uv:0.9.5 AS uv
FROM python:3.13-slim-bookworm
COPY --from=uv /uv /uvx /usr/local/bin/
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
COPY app ./app
COPY db ./db
COPY scripts ./scripts
RUN useradd --uid 10001 --user-group --create-home --shell /usr/sbin/nologin cvrg
ENV PATH="/app/.venv/bin:$PATH" PORT=10000
USER cvrg
EXPOSE 10000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','10000')+'/health',timeout=3)"
CMD ["sh", "-c", "exec uvicorn app.main:app --no-access-log --host 0.0.0.0 --port \"${PORT:-10000}\""]
