package com.routemind.tracking;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Random;
import org.junit.jupiter.api.Test;

class KalmanGpsFilterTest {

    @Test
    void firstFixInitializesPosition() {
        KalmanGpsFilter f = new KalmanGpsFilter();
        assertTrue(f.update(new GeoPoint(29.6516, -82.3248), 0));
        assertEquals(29.6516, f.position().latitude(), 1e-9);
        assertEquals(0, f.speedMetresPerSecond(), 1e-9);
    }

    @Test
    void positionBeforeAnyFixThrows() {
        assertThrows(IllegalStateException.class, () -> new KalmanGpsFilter().position());
    }

    @Test
    void smoothingBeatsRawNoiseOnAStraightTrack() {
        // Vehicle drives north at ~11 m/s (1e-4 deg lat/s); fixes carry
        // Gaussian noise sigma 4.5e-5 deg (~5 m). Fixed seed: deterministic.
        Random rng = new Random(42);
        KalmanGpsFilter f = new KalmanGpsFilter();
        double rawSq = 0, filtSq = 0;
        int n = 200;
        for (int i = 0; i < n; i++) {
            double trueLat = 29.65 + i * 1e-4;
            double noisyLat = trueLat + rng.nextGaussian() * 4.5e-5;
            double noisyLng = -82.32 + rng.nextGaussian() * 4.5e-5;
            assertTrue(f.update(new GeoPoint(noisyLat, noisyLng), 1.0));
            rawSq += Math.pow(noisyLat - trueLat, 2);
            filtSq += Math.pow(f.position().latitude() - trueLat, 2);
        }
        double rawRmse = Math.sqrt(rawSq / n), filtRmse = Math.sqrt(filtSq / n);
        assertTrue(filtRmse < rawRmse,
                "filtered RMSE " + filtRmse + " should beat raw " + rawRmse);
        assertEquals(11.1, f.speedMetresPerSecond(), 3.0);
    }

    @Test
    void outlierJumpIsRejectedAndCounted() {
        KalmanGpsFilter f = new KalmanGpsFilter();
        f.update(new GeoPoint(29.65, -82.32), 0);
        f.update(new GeoPoint(29.6501, -82.32), 1.0);
        // ~11 km jump in one second: multipath/outlier, must not be applied.
        assertFalse(f.update(new GeoPoint(29.75, -82.32), 1.0));
        assertEquals(1, f.rejectedOutliers());
        assertEquals(29.6501, f.position().latitude(), 1e-3);
    }

    @Test
    void resetClearsState() {
        KalmanGpsFilter f = new KalmanGpsFilter();
        f.update(new GeoPoint(29.65, -82.32), 0);
        f.reset();
        assertFalse(f.isInitialized());
        assertEquals(0, f.rejectedOutliers());
    }
}
