"""Fixed designs preserve the original lever variants without shared mutation."""
from dataclasses import replace
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from smes.paths import PROJECT_ROOT
from smes.integrated import model as M
from smes.integrated.parameters import DEFAULTS
from smes.integrated.levers.L01_weldfree import weldfree as W
from smes.integrated.levers.L03_tapestructure import lever as L
from smes.integrated.levers.L04_highfield import highfield as H
from smes.integrated.levers.L05_costcurves import costcurves as C
from smes.integrated.levers.L06_cooling import cooling as T
from smes.integrated.levers.L11_combined_orbital import combined as K

FIXTURES = json.loads((PROJECT_ROOT / 'tests/fixtures/lever-variants-premigration.json').read_text())


def evaluate(name, row):
    case, x = row['case'], row['x']
    if name == 'L01':
        return W.evaluate(x, 'orbital_dc', 'ring_rt', kf=case['kf'])
    if name == 'L03':
        return L.evaluate(x, 'orbital_dc', tape_modulus=case['modulus'])
    if name == 'L04':
        return H.evaluate(x, 'navy_pulse', 'membrane', ic=case['ic'])
    if name == 'L05':
        tape, cryo, pcs, efficiency, contingency, bop = case['values']
        settings = C.smes_settings(tape, cryo, pcs, contingency, bop)
        return C.evaluate_smes(x, settings, efficiency)
    if name == 'L06':
        return T.evaluate_T(x, 'ai_smoothing', case['temperature'])
    return K.evaluate(x, 'ring_rt', settings=replace(DEFAULTS, **case['space']))


class LeverVariantTests(unittest.TestCase):
    def assert_result_equal(self, got, expected):
        if isinstance(expected, dict):
            self.assertEqual(set(got), set(expected))
            for name, value in expected.items():
                with self.subTest(field=name):
                    self.assert_result_equal(got[name], value)
        elif isinstance(expected, list):
            self.assertEqual(len(got), len(expected))
            for actual, value in zip(got, expected):
                self.assert_result_equal(actual, value)
        elif isinstance(expected, (float, int)) and not isinstance(expected, bool):
            self.assertAlmostEqual(got, expected, delta=max(1e-9, abs(expected)*1e-11))
        else:
            self.assertEqual(got, expected)

    def test_base_and_modified_variants_match_pre_migration(self):
        with patch('scipy.optimize.differential_evolution', side_effect=AssertionError('optimizer prohibited')):
            for name, rows in FIXTURES.items():
                for row in rows:
                    with self.subTest(study=name, case=row['case']):
                        self.assert_result_equal(evaluate(name, row), row['result'])

    def test_a_b_a_is_independent_and_shared_laws_unchanged(self):
        before = (M.kim, M.cryo_wpw, M.t_hot, dict(M.KIM), W.base_sf.__defaults__,
                  {name: getattr(M, name) for name in K.CONST})
        for name, (base, variant) in FIXTURES.items():
            a = evaluate(name, base)
            evaluate(name, variant)
            self.assert_result_equal(evaluate(name, base), a)
        self.assertEqual(before, (M.kim, M.cryo_wpw, M.t_hot, dict(M.KIM), W.base_sf.__defaults__,
                                 {name: getattr(M, name) for name in K.CONST}))

    def test_optimizer_receives_explicit_law_identity(self):
        class StopAtOptimizer(Exception):
            pass
        with patch.object(H, 'differential_evolution', side_effect=StopAtOptimizer) as optimizer:
            with self.assertRaises(StopAtOptimizer):
                H.run(('mirai', 'membrane', 14.05, 8.0))
        self.assertEqual(optimizer.call_args.kwargs['args'], (8.0, 'membrane', 14.05, 'mirai'))
        self.assertEqual(optimizer.call_args.kwargs['seed'], 1)
        self.assertFalse(optimizer.call_args.kwargs['polish'])

    def test_cooling_uses_the_selected_recorded_fit_without_fitting_at_import(self):
        import importlib
        with patch.object(T, 'fit_kim', side_effect=AssertionError('fitting prohibited')):
            self.assert_result_equal(evaluate('L06', FIXTURES['L06'][1]), FIXTURES['L06'][1]['result'])

    def test_recorded_mc_case_without_slip_passes_explicit_parameters(self):
        from smes.integrated.levers.L11_combined_orbital import fe_update_mc as replay
        case = {'base': {'case': {}, 'x': FIXTURES['L11'][0]['x']}}
        rows = [{'sc_t': 20., **FIXTURES['L11'][0]['case']['space']}]
        original = W.base_sf
        with patch.object(replay, 'DES', case), patch.object(replay, 'ROWS', rows), \
             patch.object(K, 'smes_mass', return_value=(10., True)) as evaluate_mass:
            name, result = replay.job('base')
        self.assertEqual(name, 'base')
        self.assertEqual(result, {'p10': 2., 'p50': 2., 'p90': 2.})
        self.assertIsNone(evaluate_mass.call_args.kwargs['joint'])
        self.assertIs(W.base_sf, original)

    def test_confirmation_budget_and_seed_are_forwarded_without_shared_mutation(self):
        from smes.integrated.levers.L04_highfield import confirm
        before = (H.X0, H.MAXITER, H.POPSIZE)
        task = ('mirai', 'membrane', 12.05, 8.0, 12.0)
        with patch.object(H, 'run', return_value='selected') as optimizer:
            self.assertEqual(confirm.go(task), 'selected')
        self.assertEqual(optimizer.call_args.kwargs,
                         {'seed_design': confirm.SEED, 'maxiter': 150, 'popsize': 15})
        self.assertEqual(before, (H.X0, H.MAXITER, H.POPSIZE))
