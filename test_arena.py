import unittest

from arena import Round, Skill, cost


class ArenaTests(unittest.TestCase):
    def setUp(self):
        self.game = Round("test")
        self.skill = Skill("test", "demo", "A", 5000, "synthetic")

    def test_clock(self):
        self.game.observe_start("enemy", self.skill, 1000)
        self.game.observe_start("enemy", self.skill, 900)
        self.assertIsNone(self.game.remaining("self", self.skill, 2000))
        self.assertEqual(self.game.remaining("enemy", self.skill, 2000), 4000)
        self.assertEqual(self.game.remaining("enemy", self.skill, 6000), 0)

    def test_intent(self):
        preview = self.game.preview
        self.assertEqual(preview(self.skill, 5000, 1, 1, 1), "hold")
        self.game.observe_start("self", self.skill, 0)
        self.assertEqual(preview(self.skill, 4999, 1, 1, 1), "hold")
        self.assertEqual(preview(self.skill, 5000, 100, 1, 1), "hold")
        self.assertEqual(preview(self.skill, 5000, 1, 1, 2), "hold")
        self.assertEqual(preview(self.skill, 5000, 1, 1, 1), "tap:A")

    def test_version(self):
        with self.assertRaises(ValueError):
            Round("new").observe_start("self", self.skill, 0)

    def test_cost(self):
        self.assertAlmostEqual(cost(3600, 5), 23.4)
