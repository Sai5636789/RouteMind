# OSRM client configuration

RouteMind talks to a self-hosted OSRM instance for road routes (`/route`)
and travel-time matrices (`/table`) through `OsrmClient`. OSRM is optional:
disabled or unreachable routing answers 503 and the map falls back to
labelled straight lines — geometry and times are never invented.

Configuration keys and environment overrides are listed in
`config/osrm-client.example.yml` (bound by `RoutingProperties`, values in
`backend/src/main/resources/application.yml`). Notes:

- `profile` must match the profile the OSRM dataset was extracted with
  (`scripts/setup-osrm-data.sh` builds the driving profile by default);
  a mismatch makes OSRM answer `InvalidQuery`/no-route style errors, which
  the client surfaces as routing-unavailable.
- Coordinates cross the wire as `longitude,latitude` (OSRM order); the
  client converts from `GeoPoint(latitude, longitude)` explicitly.
- `max-waypoints` caps route/matrix request size before any HTTP call.
- Timeouts are deliberately short (2 s connect / 5 s read): a hung router
  must degrade to the straight-line fallback, not stall dispatch.

Check a running OSRM directly:

```sh
scripts/check-osrm.sh                 # defaults to http://localhost:5000
OSRM_BASE_URL=http://localhost:5000 scripts/check-osrm.sh
curl "http://localhost:5000/route/v1/driving/-82.3248,29.6516;-82.30,29.66?overview=false"
```

`check-osrm.sh` exits non-zero and says so when OSRM is unreachable; that is
the expected state before `docker compose --profile routing up` with data
prepared by `scripts/setup-osrm-data.sh`.
