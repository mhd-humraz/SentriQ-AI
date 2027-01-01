import unittest
import cv2
import numpy as np
import crowd
from unittest.mock import patch


class VisionTests(unittest.TestCase):
    def setUp(self):
        self.image = np.random.default_rng(42).integers(
            0, 256, (180, 320, 3), dtype=np.uint8
        )

    def test_dark(self):
        with self.assertRaises(ValueError):
            crowd.inspect_frame(self.image * 0)

    def test_crossings(self):
        self.assertEqual(
            crowd.crossings([(4, 2), (7, 40)], [(7, 2), (4, 40)], 5), (1, 1)
        )

    def test_shift(self):
        gray = self.image[:, :, 0]
        result = crowd.motion(gray, np.roll(gray, 5, axis=1), 0.2)
        self.assertEqual(result["direction"], "right")
        self.assertGreater(result["speed"], 10)

    def test_boundary(self):
        with patch.object(
            crowd, "people", return_value=[(146, 70), (150, 70), (167, 90)]
        ):
            result = crowd.inspect_frame(self.image, self.image, area=10)
            self.assertEqual(result["per_m2"], 0.3)
            self.assertTrue(result["motion"]["bottleneck"])
            self.assertIsNone(
                crowd.inspect_frame(self.image, self.image, dt=6)["motion"]
            )

    def test_restricted(self):
        with patch.object(
            crowd, "people", side_effect=[[(100, 60)], [(99, 60)], [(130, 60)], []]
        ):
            self.assertTrue(
                crowd.inspect_frame(self.image, self.image)["repeated_presence"]
            )
            self.assertFalse(
                crowd.inspect_frame(self.image, self.image)["repeated_presence"]
            )
