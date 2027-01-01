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
