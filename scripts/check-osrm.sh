#!/usr/bin/env bash
# Probe a self-hosted OSRM instance the same way OsrmClient does.
# Exits non-zero (and says so) when OSRM is unreachable -- expected before
# the routing profile is started with prepared data.
set -u
base="${OSRM_BASE_URL:-http://localhost:5000}"
profile="${OSRM_PROFILE:-driving}"
# Gainesville, FL depot-area pair, longitude,latitude (OSRM order).
url="$base/route/v1/$profile/-82.3248,29.6516;-82.3000,29.6600?overview=false"
echo "GET $url"
if body="$(curl -fsS --max-time 5 "$url" 2>&1)"; then
  echo "$body" | head -c 400; echo
  echo "$body" | grep -q '"code":"Ok"' && { echo "OSRM ok"; exit 0; }
  echo "OSRM answered but not Ok"; exit 1
else
  echo "OSRM unreachable at $base (start: docker compose --profile routing up, after scripts/setup-osrm-data.sh)"
  exit 1
fi
