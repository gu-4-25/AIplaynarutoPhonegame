import unittest

import numpy as np

from observe import Stable, measure


class TestObserver(unittest.TestCase):
    def test_scaled(self):
        regions = [[[0, 0, .5, 1], [0, 220, 255]], [[.5, 0, 1, 1], [0, 220, 255]]]
        for size in (16, 32):
            image = np.zeros((size, size, 3), dtype=np.uint8)
            image[:, :size // 2] = [5, 210, 245]
            self.assertEqual(measure(image, regions, 65), [True, False])

    def test_flicker(self):
        stable = Stable()
        events = [i for i, value in enumerate("1110010000") if stable.update(value)]
        self.assertEqual(events, [2, 8])
