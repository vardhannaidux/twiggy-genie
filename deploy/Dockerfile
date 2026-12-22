# Build from the repository root: docker build -f deploy/Dockerfile .
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PATH=/app/.venv/bin:$PATH
WORKDIR /app

# Dependencies change less often than code, so install them in their own cached layer.
COPY pyproject.toml uv.lock .python-version ./
COPY packages/shared/pyproject.toml packages/shared/
COPY services/commerce-api/pyproject.toml services/commerce-api/
COPY services/mcp-server/pyproject.toml services/mcp-server/
COPY services/genie-agent/pyproject.toml services/genie-agent/
RUN uv sync --frozen --no-dev --no-install-workspace

COPY packages packages
COPY services services
COPY deploy deploy
COPY dataset dataset
RUN uv sync --frozen --no-dev

RUN useradd --system app
USER app
EXPOSE 8000
CMD ["python", "-m", "deploy.serve"]
