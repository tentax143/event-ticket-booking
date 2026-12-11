#!/bin/sh
# Container start (PLAN 6.3, DEP): bring the schema up to date, make sure the admin account exists,
# then serve the API. set -e stops the container at the first failing step, so the API never runs on
# an old schema, and a deploy's health check fails instead.
set -eu

alembic upgrade head

# Safe on every start: it creates the admin once, never resets the password, and exits 1 (stopping
# the container) if ADMIN_EMAIL belongs to a normal user (ROLE-03).
python -m app.cli create-admin

# Host nginx is the only client (the port is published on 127.0.0.1 only), so its X-Forwarded-*
# headers are trusted: redirects then keep the https scheme the browser used.
exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 \
    --proxy-headers --forwarded-allow-ips '*'
