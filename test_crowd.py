import unittest
import cv2
import numpy as np
import crowd
import detectors
from unittest.mock import patch


class VisionTests(unittest.TestCase):
    def setUp(self):
        fake = patch.object(detectors, "available", return_value=False)
        fake.start()
        self.addCleanup(fake.stop)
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

    def test_hazard_matching(self):
        from detectors import review

        fire = dict(label="fire", score=0.9, box=[0, 0, 40, 40])
        self.assertTrue(review([fire], [fire])[0]["repeat"])
        self.assertFalse(review([fire], [dict(fire, label="smoke")])[0]["repeat"])
        upright = dict(
            label="person", score=0.8, box=[10, 0, 30, 50], posture="upright"
        )
        down = dict(upright, box=[5, 30, 60, 50], posture="horizontal")
        self.assertEqual(review([down], [upright])[0]["label"], "possible fall")
        self.assertFalse(review([down], [down]))

    def test_dense_empty_guard(self):
        with patch("detectors.available", return_value=True), patch(
            "detectors.detect", return_value=[]
        ), patch.object(crowd, "density") as network:
            result = crowd.inspect_frame(self.image, dense=True)
            self.assertEqual(result["count"], 0)
            network.assert_not_called()

    def test_models_missing(self):
        with patch("detectors.available", return_value=False):
            with self.assertRaises(ValueError):
                crowd.inspect_frame(self.image, hazards=True)

    def test_calibration_is_optional(self):
        boxes = [dict(box=[i, 0, i + 10, 40]) for i in (10, 60, 100)]
        with patch("detectors.available", return_value=True), patch(
            "detectors.detect", return_value=boxes
        ), patch.object(crowd, "density", return_value=np.ones((4, 5), np.float32)):
            self.assertEqual(crowd.inspect_frame(self.image, dense=True)["count"], 20)
            self.assertEqual(
                crowd.inspect_frame(self.image, dense=True, profile=True)["count"], 29
            )
