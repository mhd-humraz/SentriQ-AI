import unittest
from intelligence import index, forecast, evaluate


class IntelligenceTests(unittest.TestCase):
    def test_missing(self):
        r = index(dict(motion=None, per_m2=None))
        self.assertIsNone(r["score"])
        self.assertEqual(r["coverage"], 0)
        r = index(dict(motion=None, per_m2=2))
        self.assertEqual(r["coverage"], 35)
        self.assertIsNone(r["score"])

    def test_weights(self):
        r = index(
            dict(
                per_m2=100,
                motion=dict(speed=100, bottleneck=True, growth=100, conflict=True),
            )
        )
        self.assertEqual(r["score"], 100)
        self.assertEqual(r["parts"]["density"], 35)
        r = index(
            dict(
                per_m2=0,
                motion=dict(speed=0, bottleneck=False, growth=-10, conflict=False),
            )
        )
        self.assertEqual(r["score"], 0)

    def test_forecast(self):
        pts = [dict(created=i * 5, score=10 + i * 0.5, model="test") for i in range(80)]
        end = pts[14]["created"]
        future = forecast(pts[:15], end)
        self.assertEqual([p["seconds"] for p in future], [60, 180, 300])
        self.assertEqual(future[0]["linear"], 23)
        self.assertEqual(future[0]["persistence"], 17)
        self.assertFalse(forecast(pts[:15], end + 9))
        self.assertFalse(forecast(pts[:14] + [dict(pts[14], score=None)], end))
        self.assertFalse(forecast(pts[:14] + [dict(pts[14], model="changed")], end))
        self.assertFalse(
            forecast(pts[:14] + [dict(pts[14], created=end + 20)], end + 20)
        )
        result = evaluate(pts)
        self.assertGreater(result[60]["n"], 0)
        self.assertEqual(result[60]["linear_mae"], 0)
        self.assertGreater(result[60]["persistence_mae"], 0)

    def test_comparison_unknown(self):
        from evaluate_fusion import compare

        result = compare(
            [
                dict(
                    positive=True,
                    observation=dict(motion=None, hazards=None, per_m2=None),
                )
            ]
        )
        self.assertEqual(result["threshold"]["unknown"], 1)
        self.assertEqual(result["correlated"]["unknown"], 1)
        self.assertIsNone(result["independent"]["recall"])
