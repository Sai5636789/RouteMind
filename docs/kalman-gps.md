# Kalman GPS smoothing

Raw GPS fixes jitter by metres and occasionally jump by kilometres
(multipath). `KalmanGpsFilter` smooths a vehicle's fix stream with a
constant-velocity Kalman filter so the fleet map and route-progress math see
a stable position and a usable speed estimate.

- Java: `backend/src/main/java/com/routemind/tracking/KalmanGpsFilter.java`
  (JUnit: `KalmanGpsFilterTest`) — one instance per vehicle, not thread-safe.
- Python mirror for offline track analysis: `tools/kalman/kalman_gps.py`
  (`python3 -m unittest` in that directory; stdlib only, same equations
  and defaults as the Java version).

## Model

State `[lat, lng, v_lat, v_lng]` (degrees, degrees/second), treating lat/lng
as a local plane — accurate over delivery-route distances. Each update
predicts forward by the elapsed `dt`, then corrects with the new fix.
Defaults assume ~5 m fix noise (sigma 4.5e-5 deg latitude) and reject fixes
whose innovation exceeds ~500 m as outliers; rejections are counted
(`rejectedOutliers()`), never silently applied. Speed is reported in m/s
with the usual 111,320 m/deg latitude scale and cosine longitude correction.

Tuning: raise `processNoise` if the filter lags in turns/stop-start traffic;
raise `measurementNoise` for noisier receivers; widen the gate only if real
fixes legitimately arrive after long gaps (prediction uncertainty already
grows with `dt`, so prefer feeding real elapsed times).

## Verification

Both test suites drive a synthetic straight track (11 m/s north, seeded
Gaussian noise, 200 fixes at 1 Hz) and assert filtered RMSE beats raw RMSE
and estimated speed lands near truth, plus outlier rejection and
initialization behaviour. Synthetic-track results validate the math, not any
real receiver or vehicle — no hardware GPS was used.
