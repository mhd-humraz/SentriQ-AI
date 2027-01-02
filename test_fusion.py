import unittest
from fusion import assess


class FusionTests(unittest.TestCase):
    def test_unknown(self):
        r = assess(dict(motion=None, hazards=None, per_m2=None))
        self.assertFalse(r["combined"])
        self.assertEqual(len(r["missing"]), 3)

    def test_repetition_and_deduplication(self):
        signal = dict(label="smoke", repeat=False)
        sample = dict(
            motion=dict(rapid=True, conflict=False, bottleneck=False),
            hazards=[signal, signal],
            per_m2=1,
        )
        self.assertFalse(assess(sample)["combined"])
        signal["repeat"] = True
        r = assess(sample)
        self.assertTrue(r["combined"])
        self.assertEqual(r["reasons"], ["Repeated smoke", "Rapid motion"])
        sample["motion"]["rapid"] = False
        self.assertFalse(assess(sample)["combined"])

    def test_episode_metrics(self):
        from evaluate_fusion import episodes

        def sample(at, alarm):
            return dict(at=at, observation=dict(
                motion=None, per_m2=None,
                hazards=[dict(label="smoke", repeat=alarm)]))

        samples = [sample(1, True), sample(2, True), sample(3, False), sample(4, True)]
        result = episodes([
            dict(duration=1800, onset=None, samples=samples),
            dict(duration=30, onset=12, samples=samples),
            dict(duration=30, onset=5, samples=[sample(7, True)]),
            dict(duration=30, onset=5, samples=[sample(0, False)]),
        ])["independent"]
        self.assertEqual(result["false_alarms_per_hour"], 4)
        self.assertEqual(result["median_lead_seconds"], 4.5)
        self.assertEqual(result["missed"], 1)
        with self.assertRaises(ValueError):
            episodes([dict(duration=10, onset=None, samples=samples[::-1])])
