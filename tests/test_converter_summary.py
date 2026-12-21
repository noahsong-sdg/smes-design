"""Converter postprocessing regressions without loading either scientific model."""
import importlib.util
import math
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / 'src/smes/integrated/economics/converter_summary.py'
spec = importlib.util.spec_from_file_location('converter_summary', PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
summarize = module.summarize


def row(variant, case, mf, diff, sc=20):
    return dict(variant=variant, sc_case=case, mf=mf, diff=diff,
                smes=sc + diff, sc=sc, viol=0)


class ConverterSummaryTest(unittest.TestCase):
    def test_explicit_groups_sorted_samples_and_output_contract(self):
        rows = [row('cheap', 'bull', 3, 6), row('base', 'central', 5, 4),
                row('base', 'central', 1, -2), row('cheap', 'bull', 1, -6),
                row('unselected', 'central', 1, 99)]
        before = [r.copy() for r in rows]
        result = {
            **summarize(rows, ['cheap'], ['bull']),
            **summarize(rows, ['base'], ['central']),
        }
        self.assertEqual(list(result), ['cheap|bull', 'base|central'])
        self.assertEqual(result['cheap|bull'], dict(smes_mf1=14, sc=20, diff_mf1=-6, breakeven=2.0))
        self.assertEqual(result['base|central'], dict(smes_mf1=18, sc=20, diff_mf1=-2, breakeven=2.333333333333333))
        self.assertEqual(rows, before)

    def test_cartesian_group_order_and_no_crossing(self):
        rows = [row(v, c, mf, d) for v in ['a', 'b'] for c in ['bull', 'central']
                for mf, d in [(3, -1), (1, -5)]]
        result = summarize(rows, ['b', 'a'], ['central', 'bull'])
        self.assertEqual(list(result), ['b|central', 'b|bull', 'a|central', 'a|bull'])
        self.assertTrue(all(math.isinf(r['breakeven']) for r in result.values()))

    def test_first_sample_loss_and_exact_endpoint(self):
        for differences, expected in [([0, 4], 0.0), ([2, 5], 0.0), ([-3, 0], 5.0)]:
            with self.subTest(differences=differences):
                result = summarize([row('v', 'c', mf, d) for mf, d in zip([1, 5], differences)], ['v'], ['c'])
                self.assertEqual(result['v|c']['breakeven'], expected)


if __name__ == '__main__':
    unittest.main()
