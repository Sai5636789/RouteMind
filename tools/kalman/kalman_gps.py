#!/usr/bin/env python3
"""Constant-velocity Kalman filter for smoothing noisy GPS fixes.

Python mirror of backend KalmanGpsFilter.java (same equations/defaults) for
offline analysis of recorded tracks: state [lat, lng, v_lat, v_lng] in
degrees and degrees/second, outlier gating on innovation distance.
Stdlib only. See docs/kalman-gps.md.
"""
import math

class KalmanGpsFilter:
    def __init__(self, process_noise=1e-10, measurement_noise=4.5e-5 ** 2,
                 gate_degrees=4.5e-3):
        if process_noise < 0 or measurement_noise <= 0 or gate_degrees <= 0:
            raise ValueError("noise/gate parameters must be positive")
        self.q, self.r, self.gate = process_noise, measurement_noise, gate_degrees
        self.x = [0.0] * 4
        self.p = [[0.0] * 4 for _ in range(4)]
        self.initialized = False
        self.rejected_outliers = 0

    def update(self, lat, lng, dt_seconds):
        """Feed one fix; returns False if rejected as an outlier."""
        if not self.initialized:
            self.x = [lat, lng, 0.0, 0.0]
            self.p = [[(self.r if i < 2 else 1e-8) if i == j else 0.0
                       for j in range(4)] for i in range(4)]
            self.initialized = True
            return True
        dt = max(0.0, dt_seconds)
        self._predict(dt)
        innov = (lat - self.x[0], lng - self.x[1])
        if math.hypot(*innov) > self.gate:
            self.rejected_outliers += 1
            return False
        p, r = self.p, self.r
        s00, s01, s10, s11 = p[0][0] + r, p[0][1], p[1][0], p[1][1] + r
        det = s00 * s11 - s01 * s10
        s_inv = ((s11 / det, -s01 / det), (-s10 / det, s00 / det))
        k = [[p[i][0] * s_inv[0][0] + p[i][1] * s_inv[1][0],
              p[i][0] * s_inv[0][1] + p[i][1] * s_inv[1][1]] for i in range(4)]
        for i in range(4):
            self.x[i] += k[i][0] * innov[0] + k[i][1] * innov[1]
        self.p = [[p[i][j] - k[i][0] * p[0][j] - k[i][1] * p[1][j]
                   for j in range(4)] for i in range(4)]
        return True

    def _predict(self, dt):
        self.x[0] += self.x[2] * dt
        self.x[1] += self.x[3] * dt
        f = [[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]]
        fp = [[sum(f[i][m] * self.p[m][j] for m in range(4)) for j in range(4)]
              for i in range(4)]
        self.p = [[sum(fp[i][m] * f[j][m] for m in range(4)) for j in range(4)]
                  for i in range(4)]
        q, dt2 = self.q, dt * dt
        for a, v in ((0, 2), (1, 3)):
            self.p[a][a] += q * dt2 * dt2 / 4
            self.p[a][v] += q * dt2 * dt / 2
            self.p[v][a] += q * dt2 * dt / 2
            self.p[v][v] += q * dt2

    @property
    def position(self):
        if not self.initialized:
            raise RuntimeError("no GPS fix applied yet")
        return self.x[0], self.x[1]

    @property
    def speed_mps(self):
        if not self.initialized:
            return 0.0
        v_lat = self.x[2] * 111_320.0
        v_lng = self.x[3] * 111_320.0 * math.cos(math.radians(self.x[0]))
        return math.hypot(v_lat, v_lng)

    def reset(self):
        self.initialized = False
        self.rejected_outliers = 0

if __name__ == "__main__":
    import random
    rng = random.Random(42)
    filt = KalmanGpsFilter()
    for i in range(10):
        true_lat = 29.65 + i * 1e-4
        filt.update(true_lat + rng.gauss(0, 4.5e-5), -82.32 + rng.gauss(0, 4.5e-5), 1.0)
        print(f"t={i}s true_lat={true_lat:.6f} filtered={filt.position[0]:.6f} "
              f"speed={filt.speed_mps:.1f} m/s")
