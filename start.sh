#!/bin/sh
set -e

echo "Starting Fuseki..."

java \
  -Xms64m \
  -Xmx320m \
  -Dlog4j.configurationFile=/app/fuseki/log4j2.properties \
  -cp /app/fuseki/fuseki-server.jar \
  org.apache.jena.fuseki.main.cmds.FusekiServerUICmd \
  --port=3030 \
  --loc=/app/databases/damhazardkg \
  /damhazardkg &

FUSEKI_PID=$!

echo "Waiting for Fuseki..."

until curl -fsS http://127.0.0.1:3030/\$/ping >/dev/null 2>&1; do
  if ! kill -0 "$FUSEKI_PID" 2>/dev/null; then
    echo "Fuseki exited unexpectedly."
    exit 1
  fi

  sleep 1
done

echo "Fuseki is ready."
echo "Starting DamHazardKG web application..."

export FUSEKI_URL="http://127.0.0.1:3030/damhazardkg/query"

exec gunicorn \
  --bind "0.0.0.0:${PORT:-10000}" \
  --workers 1 \
  --threads 2 \
  --timeout 120 \
  --chdir /app/backend \
  app:app