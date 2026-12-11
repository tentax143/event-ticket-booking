# Production image of the API. On start, docker-entrypoint.sh migrates the database, makes sure the
# admin account exists, then serves the API on port 8000. Settings come from the environment
# (deploy/docker-compose.prod.yml passes them in); the image holds no secrets.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Runtime dependencies only (no dev extras), read from pyproject.toml. This layer is rebuilt only
# when the dependencies change, not on every code change.
COPY pyproject.toml ./
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))" > /tmp/requirements.txt \
    && pip install -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
COPY docker-entrypoint.sh ./

# Run as an unprivileged user; the code stays owned by root, so the process cannot change it.
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER app

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"]

# Run through sh, so the script needs no executable bit (Git on Windows does not keep one).
ENTRYPOINT ["sh", "/app/docker-entrypoint.sh"]
