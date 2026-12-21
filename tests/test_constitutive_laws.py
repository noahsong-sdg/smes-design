"""Shared material laws preserve the callers' numerical and domain conventions."""
import importlib.util
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sim"))
from smes.integrated.copper import cp_cu, cp_cu_scalar
from smes.campaigns.power_campaign import base_allow, base_life, iiw_allow, iiw_life


class ConstitutiveLawsTest(unittest.TestCase):
    def test_heat_capacity_anchors_and_vector_scalar_agreement(self):
        temperatures = np.array([4., 20., 77., 150., 300.])
        values = cp_cu(temperatures)
        self.assertEqual(values.shape, temperatures.shape)
        np.testing.assert_allclose(values, [cp_cu_scalar(t) for t in temperatures], rtol=2e-13)
        self.assertAlmostEqual(cp_cu(300), 385, delta=8)
        self.assertAlmostEqual(cp_cu(77), 195, delta=10)

    def test_phase_c_preserves_clipping_and_retained_integral(self):
        # Samples from HEAD's pre-extraction 20..1500 K integration. The
        # constitutive law is clipped at 300 K here, unlike the B3 integral.
        path = ROOT / "sim/phaseC_quench/quench_model.py"
        spec = importlib.util.spec_from_file_location("phase_c_copper_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        np.testing.assert_array_equal(module.Zg[[0, 1, 100, 1000, 4000, 19999]],
            [0., 15705532050783.926, 2650077685779166.,
             6.296147875881007e16, 1.3546713693277349e17, 3.718501078822346e17])
        self.assertTrue(np.isinf(module.T_adiab(1e20, 1e-6)))

    def test_iiw_knee_and_inverse_on_both_branches(self):
        for fat in (71, 90):
            self.assertEqual(iiw_allow(2e6, fat), fat)
            knee = fat * .2**(1/3)
            self.assertAlmostEqual(iiw_allow(1e7, fat), knee)
            self.assertAlmostEqual(iiw_life(knee, fat), 1e7)
            for cycles in (6.8e5, 2e6, 1e7, 1e8):
                self.assertAlmostEqual(iiw_life(iiw_allow(cycles, fat), fat) / cycles, 1.)

    def test_basquin_assumed_anchor_and_long_life_allowance(self):
        self.assertEqual(base_life(300e6), 1e8)
        self.assertEqual(base_allow(1e8), 300e6)
        self.assertEqual(base_allow(1e10), 300e6)
        self.assertGreater(base_allow(6.8e5), 300e6)
        self.assertAlmostEqual(base_life(base_allow(6.8e5)) / 6.8e5, 1.)


if __name__ == "__main__":
    unittest.main()
