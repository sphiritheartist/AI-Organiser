import unittest

from onboarding import guide_steps


class GuideTests(unittest.TestCase):
    def test_progress_uses_real_workspace_state(self):
        self.assertEqual(guide_steps([], False, False), [False, False, False])
        self.assertEqual(guide_steps([], True, False), [True, False, False])
        self.assertEqual(guide_steps([{}], False, False), [True, True, False])
        self.assertEqual(guide_steps([{}], False, True), [True, True, True])
