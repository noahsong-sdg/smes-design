"""Evaluation parity and isolation: no optimization campaign is run here."""
import importlib
import contextlib
import io
import tempfile
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'integrated/architectures'),
                str(ROOT / 'integrated/economics'), str(ROOT / 'integrated')]
from smes.integrated.economics import global_sensitivity as G
from smes.integrated.parameters import DEFAULTS, replace


class StudyParametersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = json.loads((ROOT / 'tests/fixtures/explicit-study-baseline.json').read_text())

    def evaluate(self, settings):
        b = self.baseline
        return G.A.finish(G.A.evaluate_solenoid(b['x'], b['d'], 'REBCO20', nf=8,
                         stray=False, settings=settings), settings=settings)

    def test_pre_migration_fixed_design_parity(self):
        result = self.evaluate(G.parameters(self.baseline['p']))
        # Every saved scalar/array/constraint, not just the headline TCO.
        def compare(a, b):
            if isinstance(a, dict):
                self.assertEqual(set(a), set(b))
                for k in a:
                    compare(a[k], b[k])
            elif isinstance(a, (list, tuple)):
                np.testing.assert_allclose(a, b, rtol=1e-14, atol=1e-14)
            elif isinstance(a, (float, int)):
                self.assertAlmostEqual(a, b, delta=max(abs(a)*1e-14, 1e-14))
            else:
                self.assertEqual(a, b)
        compare(result, self.baseline['result'])

    def test_a_b_a_and_globals_unchanged(self):
        a = G.parameters(self.baseline['p'])
        before = (dict(G.P), dict(G.AS.SC), dict(G.M.T_DETECT), G.M.PCS_BASIS,
                  G.A.LOAD_FRAC, G.A.SIGMA_Z_ALLOW, G.C.hot_spot.__defaults__)
        first = self.evaluate(a)
        other = self.evaluate(replace(a, PCS_BASIS='whole', tape_usd_m=100,
                                      ELEC=.25, t_det_cowound=.8))
        self.assertNotEqual(first['tco_musd'], other['tco_musd'])
        self.assertEqual(first, self.evaluate(a))
        after = (dict(G.P), dict(G.AS.SC), dict(G.M.T_DETECT), G.M.PCS_BASIS,
                 G.A.LOAD_FRAC, G.A.SIGMA_Z_ALLOW, G.C.hot_spot.__defaults__)
        self.assertEqual(before, after)

    def test_finance_and_converter_boundaries(self):
        zero = replace(DEFAULTS, DISC=0, YEARS=20)
        self.assertEqual(G.M.annuity(settings=zero), 20)
        self.assertEqual(G.M.pv_replacements(10, settings=zero), 1)
        self.assertEqual(G.M.salvage(10, settings=zero), 0)
        self.assertEqual(G.M.salvage(40, settings=replace(zero, SALVAGE=False)), 0)
        self.assertEqual(G.M.annuity(settings=replace(zero, YEARS=0)), 0)
        split = G.M.pcs_usd(1e6, 2e6, settings=zero)
        cheap = G.M.pcs_usd(1e6, 2e6, settings=replace(zero, storage_stage_factor=.5))
        self.assertAlmostEqual(split-cheap, .5*.3*250*2000)
        self.assertEqual(G.M.pcs_usd(1e6, 2e6, settings=replace(zero, PCS_BASIS='whole')), 500000)

    def test_sample_is_explicit_against_stale_environment(self):
        p = {**self.baseline['p'], 'tape_usd_m': 12}
        with patch.dict('os.environ', {'SMES_TAPE': '999', 'SMES_MF_TAPE': '1'}):
            first = G.parameters(p)
        self.assertEqual(first.tape_usd_m, 12)
        self.assertEqual(first, G.parameters(p))

    def test_explicit_base_has_no_ambient_environment_dependency(self):
        base = replace(DEFAULTS, tape_usd_m=7, YEARS=40, DISC=.03)
        with patch.dict('os.environ', {'SMES_TAPE': '999', 'SMES_YEARS': '99'}):
            first = G.parameters(self.baseline['p'], base=base)
        with patch.dict('os.environ', {'SMES_TAPE': '1', 'SMES_YEARS': '1'}):
            second = G.parameters(self.baseline['p'], base=base)
        self.assertEqual(first, second)
        self.assertEqual((first.tape_usd_m, first.YEARS, first.DISC), (7, 40, .03))

    def test_optimizer_budget_and_full_result_without_monkeypatch(self):
        p = self.baseline['p']; design = self.baseline['x']
        vector = [design[name] for name, _, _ in G.V]
        kwargs = {}
        def fake(objective, bounds, **options):
            kwargs.update(options)
            return type('Result', (), {'x': vector})()
        raw = dict(parts={'conductor': 1., 'winding': 2., 'copper': 3., 'structure': 4., 'cryostat': 5.},
                   constraints={'power': 1.}, tco_musd=42, s_min=.5, cost_musd={})
        with patch.object(G, 'differential_evolution', fake), patch.object(G.AS, 'smes_app', return_value=({}, 0, 0)), \
             patch.object(G.A, 'evaluate_solenoid', return_value=raw), patch.object(G.A, 'finish', side_effect=lambda r, **kw:r):
            result = G.one((0, p, 'custom', 17), duty={'E_range_MJ': 1, 'P_peak_MW': 1, '_e': [], 'thru_GWh_yr': 1}, return_evaluation=True)
        self.assertIs(result, raw)
        self.assertEqual(kwargs, dict(seed=1, maxiter=17, popsize=8, tol=1e-6, polish=False))

    def test_main_propagates_nondefault_context_to_every_technology(self):
        AS = G.AS
        selected = replace(DEFAULTS, YEARS=40, DISC=.03, ME=2, MP=1.4, ELEC=.25)
        seen = []
        def context(settings):
            self.assertEqual((settings.YEARS, settings.DISC, settings.ME, settings.MP, settings.ELEC),
                             (40, .03, 2, 1.4, .25))
            seen.append(settings.PCS_BASIS)
        def duty(floor, rack, *, settings):
            context(settings)
            return dict(E_range_MJ=1, P_peak_MW=1, thru_GWh_yr=1, _e=[],
                        waste_MW=1, waste_musd_20yr=1)
        def smes(args, *, settings):
            context(settings)
            return dict(tco_musd=1, wallplug_kW=1, feasible=True)
        def technology(*args, settings, **kwargs):
            context(settings)
            return dict(tco_musd=1)
        class Pool:
            def __init__(self, *args): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def map(self, function, jobs): return list(map(function, jobs))
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()), \
             patch.object(AS, 'Pool', Pool), patch.object(AS, 'make_duty', duty), \
             patch.object(AS, 'smes_opt', smes), patch.object(AS, 'supercap', technology), \
             patch.object(AS, 'lfp', technology), patch.object(AS, 'lfp_shared_marginal', technology), \
             patch.object(AS, 'downtime', technology):
            AS.main(output_dir=out, settings=selected)
            report = json.loads((Path(out) / 'ai_smoothing.json').read_text())
        self.assertEqual(report['assumptions']['YEARS'], 40)
        self.assertEqual(report['assumptions']['burn_usd_per_h'], 300)
        self.assertIn('whole', seen)
        self.assertIn('dcbus', seen)

    def test_scenario_imports_do_not_execute_optimizers_or_write(self):
        names = ['series', 'decomp', 'ablate', 'floors', 'wbs', 'voi', 'ridethrough', 'alternatives', 'sc_wear', 'converter_smes',
                 'converter_fair', 'horizon', 'favorable', 'crossover', 'hybrid', 'traces',
                 'ws_traces', 'ws_gridrules', 'ws_rackcaps', 'ws_geometry', 'ws_voltage', 'ws_costs', 'ws_wear', 'ws_bands', 'ws_headline', 'ws_dc', 'ws_source', 'ws_hybrid', 'ws_time', 'ws_joint', 'ws_robust', 'ws_validate', 'ws_physics']
        with patch('scipy.optimize.differential_evolution', side_effect=AssertionError('optimizer on import')), \
             patch.object(Path, 'write_text', side_effect=AssertionError('write on import')):
            for name in names:
                importlib.import_module('smes.integrated.economics.' + name)


if __name__ == '__main__':
    unittest.main()
