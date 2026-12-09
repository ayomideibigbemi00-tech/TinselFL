#!/bin/sh
# Start the Tinsel API. On the first boot of an empty volume, load Tinsel
# Independent's Mathematics (JSS1 to SS3) once. Later boots keep the data.
set -eu

mode=$(printf "%s" "${TINSEL_AUTH_MODE:-clerk}" | tr "[:upper:]" "[:lower:]" | tr -d "[:space:]")

case "$mode" in
  development)
    echo "Refusing to start: TINSEL_AUTH_MODE=development lets anyone sign in" \
         "as anyone. Hosted servers must use clerk." >&2
    exit 1
    ;;
esac

if [ ! -f data/institutions/tinsel_independent.db ]; then
  python -m tinsel_edu.seed \
    --institution tinsel_independent \
    --curriculum "${TINSEL_SEED_CURRICULUM:-curricula/nerdc/sss3-mathematics}"
fi

exec python -m uvicorn tinsel_api.main:app \
  --app-dir apps/api \
  --host 0.0.0.0 \
  --port "${PORT:-8000}" \
  --proxy-headers \
  --forwarded-allow-ips "*"
