package com.routemind.tracking;

/**
 * Constant-velocity Kalman filter for smoothing noisy GPS fixes.
 *
 * <p>State is {@code [lat, lng, vLat, vLng]} in degrees and degrees/second.
 * Over delivery-route distances treating lat/lng as a local plane is a good
 * approximation; the measurement noise is expressed in degrees
 * (1e-5 deg latitude is about 1.1 m). The filter predicts forward by the
 * elapsed time between fixes, then corrects with the new fix. Fixes whose
 * innovation (distance from the prediction) exceeds the gate are rejected
 * as outliers (multipath jumps) and counted, never silently applied.
 *
 * <p>Not thread-safe: one filter per vehicle, updated from that vehicle's
 * fix stream. A Python mirror lives in {@code tools/kalman/kalman_gps.py}
 * with the same equations and defaults; docs/kalman-gps.md explains tuning.
 */
public final class KalmanGpsFilter {

    private final double processNoise;      // accel spectral density, deg^2/s^3-ish tuning knob
    private final double measurementNoise;  // variance of a fix, deg^2
    private final double gateDegrees;       // max accepted innovation, degrees

    private final double[] x = new double[4];        // lat, lng, vLat, vLng
    private final double[][] p = new double[4][4];   // covariance
    private boolean initialized;
    private long rejectedOutliers;

    /** Defaults: ~5 m fix noise, gate at ~500 m innovation. */
    public KalmanGpsFilter() {
        this(1e-10, Math.pow(4.5e-5, 2), 4.5e-3);
    }

    public KalmanGpsFilter(double processNoise, double measurementNoise, double gateDegrees) {
        if (processNoise < 0 || measurementNoise <= 0 || gateDegrees <= 0) {
            throw new IllegalArgumentException("noise/gate parameters must be positive");
        }
        this.processNoise = processNoise;
        this.measurementNoise = measurementNoise;
        this.gateDegrees = gateDegrees;
    }

    /**
     * Feed one fix. {@code dtSeconds} is the time since the previous fix
     * (ignored for the first fix, which initializes the state).
     *
     * @return true if the fix was applied, false if rejected as an outlier
     */
    public boolean update(GeoPoint fix, double dtSeconds) {
        if (!initialized) {
            x[0] = fix.latitude();
            x[1] = fix.longitude();
            x[2] = 0;
            x[3] = 0;
            for (int i = 0; i < 4; i++) {
                for (int j = 0; j < 4; j++) {
                    p[i][j] = (i == j) ? (i < 2 ? measurementNoise : 1e-8) : 0;
                }
            }
            initialized = true;
            return true;
        }
        double dt = Math.max(0, dtSeconds);
        predict(dt);

        double innovLat = fix.latitude() - x[0];
        double innovLng = fix.longitude() - x[1];
        if (Math.hypot(innovLat, innovLng) > gateDegrees) {
            rejectedOutliers++;
            return false;
        }
        // Kalman gain for H = [I2 | 0]: K = P H^T (H P H^T + R)^-1, 2x2 inverse.
        double s00 = p[0][0] + measurementNoise, s01 = p[0][1];
        double s10 = p[1][0], s11 = p[1][1] + measurementNoise;
        double det = s00 * s11 - s01 * s10;
        double[][] sInv = {{s11 / det, -s01 / det}, {-s10 / det, s00 / det}};
        double[][] k = new double[4][2];
        for (int i = 0; i < 4; i++) {
            k[i][0] = p[i][0] * sInv[0][0] + p[i][1] * sInv[1][0];
            k[i][1] = p[i][0] * sInv[0][1] + p[i][1] * sInv[1][1];
        }
        for (int i = 0; i < 4; i++) {
            x[i] += k[i][0] * innovLat + k[i][1] * innovLng;
        }
        // P = (I - K H) P
        double[][] next = new double[4][4];
        for (int i = 0; i < 4; i++) {
            for (int j = 0; j < 4; j++) {
                next[i][j] = p[i][j] - k[i][0] * p[0][j] - k[i][1] * p[1][j];
            }
        }
        for (int i = 0; i < 4; i++) {
            System.arraycopy(next[i], 0, p[i], 0, 4);
        }
        return true;
    }

    private void predict(double dt) {
        x[0] += x[2] * dt;
        x[1] += x[3] * dt;
        // P = F P F^T + Q, F adds dt * velocity rows; Q from continuous
        // white-noise acceleration with density processNoise, per axis.
        double[][] f = {{1, 0, dt, 0}, {0, 1, 0, dt}, {0, 0, 1, 0}, {0, 0, 0, 1}};
        double[][] fp = new double[4][4];
        for (int i = 0; i < 4; i++) {
            for (int j = 0; j < 4; j++) {
                double sum = 0;
                for (int m = 0; m < 4; m++) {
                    sum += f[i][m] * p[m][j];
                }
                fp[i][j] = sum;
            }
        }
        for (int i = 0; i < 4; i++) {
            for (int j = 0; j < 4; j++) {
                double sum = 0;
                for (int m = 0; m < 4; m++) {
                    sum += fp[i][m] * f[j][m];
                }
                p[i][j] = sum;
            }
        }
        double q = processNoise;
        double dt2 = dt * dt, dt3 = dt2 * dt, dt4 = dt2 * dt2;
        p[0][0] += q * dt4 / 4; p[0][2] += q * dt3 / 2; p[2][0] += q * dt3 / 2; p[2][2] += q * dt2;
        p[1][1] += q * dt4 / 4; p[1][3] += q * dt3 / 2; p[3][1] += q * dt3 / 2; p[3][3] += q * dt2;
    }

    /** Smoothed position; throws if no fix has been applied yet. */
    public GeoPoint position() {
        if (!initialized) {
            throw new IllegalStateException("no GPS fix applied yet");
        }
        return new GeoPoint(x[0], x[1]);
    }

    /** Estimated ground speed in metres/second (spherical approximation). */
    public double speedMetresPerSecond() {
        if (!initialized) {
            return 0;
        }
        double latRad = Math.toRadians(x[0]);
        double vLatM = x[2] * 111_320.0;
        double vLngM = x[3] * 111_320.0 * Math.cos(latRad);
        return Math.hypot(vLatM, vLngM);
    }

    public long rejectedOutliers() {
        return rejectedOutliers;
    }

    public boolean isInitialized() {
        return initialized;
    }

    public void reset() {
        initialized = false;
        rejectedOutliers = 0;
    }
}
