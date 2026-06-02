# Engine #1 - Cosmos Factory API image.
FROM python:3.11-slim AS base
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# Install deps first for layer caching.
COPY pyproject.toml README.md ./
COPY libs ./libs
COPY factory ./factory
COPY brain ./brain
COPY seam ./seam
COPY security ./security
COPY eval ./eval
RUN pip install -U pip && pip install -e ".[infra]"

EXPOSE 8001
ENV NORTHSTAR_MODE=mock
HEALTHCHECK --interval=15s --timeout=5s --retries=5 \
  CMD python -c "import httpx,sys; sys.exit(0 if httpx.get('http://localhost:8001/healthz').status_code==200 else 1)"
CMD ["uvicorn", "factory.api.main:app", "--host", "0.0.0.0", "--port", "8001"]
