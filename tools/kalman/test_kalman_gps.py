import math, random, unittest
from kalman_gps import KalmanGpsFilter

class KalmanGpsFilterTest(unittest.TestCase):
    def test_first_fix_initializes(self):
        f = KalmanGpsFilter()
        self.assertTrue(f.update(29.6516, -82.3248, 0))
        self.assertAlmostEqual(f.position[0], 29.6516, places=9)
        self.assertAlmostEqual(f.speed_mps, 0.0, places=9)

    def test_position_before_fix_raises(self):
        with self.assertRaises(RuntimeError):
            _ = KalmanGpsFilter().position

    def test_smoothing_beats_raw_noise(self):
        rng = random.Random(42)
        f = KalmanGpsFilter()
        raw_sq = filt_sq = 0.0
        n = 200
        for i in range(n):
            true_lat = 29.65 + i * 1e-4
            noisy_lat = true_lat + rng.gauss(0, 4.5e-5)
            noisy_lng = -82.32 + rng.gauss(0, 4.5e-5)
            self.assertTrue(f.update(noisy_lat, noisy_lng, 1.0))
            raw_sq += (noisy_lat - true_lat) ** 2
            filt_sq += (f.position[0] - true_lat) ** 2
        self.assertLess(math.sqrt(filt_sq / n), math.sqrt(raw_sq / n))
        self.assertAlmostEqual(f.speed_mps, 11.1, delta=3.0)

    def test_outlier_rejected_and_counted(self):
        f = KalmanGpsFilter()
        f.update(29.65, -82.32, 0)
        f.update(29.6501, -82.32, 1.0)
        self.assertFalse(f.update(29.75, -82.32, 1.0))  # ~11 km jump
        self.assertEqual(f.rejected_outliers, 1)
        self.assertAlmostEqual(f.position[0], 29.6501, delta=1e-3)

if __name__ == "__main__":
    unittest.main()
