import json
from pathlib import Path
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch
import numpy as np
from smes.integrated.economics import measured as M, measured_contract as C, measured_nbti as N
from smes.integrated.parameters import DEFAULTS


class MeasuredContractTests(unittest.TestCase):
    def complete(self, path):
        receipt = dict(schema='smes-study-completion-v1', status='complete',
                       outputs={path.name: C.digest(path)})
        (path.parent / 'completion.json').write_text(json.dumps(receipt))

    def test_numeric_units_are_explicit(self):
        with self.assertRaises(ValueError): M.seconds(['0', '10', '20'])
        np.testing.assert_array_equal(M.seconds(['0','10','20'], time_unit='s'), [0,10,20])
        np.testing.assert_allclose(M.seconds(['0','20','40'], time_unit='ms'), [0,.02,.04])

    def test_invalid_traces_rejected(self):
        for t,p in [([0],[1]), ([0,2,1,1.5,3],[1]*5), ([0,0],[1,1]),
                    ([0,float('inf')],[1,1]), ([0,1],[0,0]), ([0,1],[-1,1]),
                    ([0,1],[1,float('nan')])]:
            with self.subTest(t=t,p=p), self.assertRaises(ValueError): M.unit_trace(np.array(t),np.array(p))

    def test_csv_diagnostics_and_irregular_sampling(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'trace.csv'
            for content in ['', 'time,gpu_power_W\n0,1\n', 'other,gpu_power_W\n0,1\n1,2\n', 'time,other\n0,1\n1,2\n']:
                p.write_text(content)
                with self.assertRaisesRegex(ValueError,'trace.csv'): M.load(p,time_unit='s')
            p.write_text('time,gpu_power_W\n0,1\n0.03,2\n0.09,1\n')
            t,power=M.load(p,time_unit='s'); M.unit_trace(t,power)

    def test_admission_rejects_old_changed_duplicate_and_settings(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); csv=root/'sample.csv'; csv.write_text('original')
            report=root/'measured.json'; rows=[dict(file=csv.name,scaling=s) for s in C.SCALINGS]
            spec=C.identity([csv],DEFAULTS)
            report.write_text(json.dumps(C.envelope(spec,rows))); self.complete(report)
            self.assertEqual(C.admit(report,[csv],DEFAULTS),rows)
            with self.assertRaises(ValueError): C.admit(report,[csv],replace(DEFAULTS,YEARS=40))
            csv.write_text('different')
            with self.assertRaises(ValueError): C.admit(report,[csv],DEFAULTS)
            csv.write_text('original')
            report.write_text(json.dumps(C.envelope(spec,rows+[rows[0]]))); self.complete(report)
            with self.assertRaises(ValueError): C.admit(report,[csv],DEFAULTS)
            report.write_text(json.dumps(rows)); self.assertEqual(C.read_report(report),rows)
            with patch.object(N,'Pool') as pool, self.assertRaises(ValueError):
                N.main([csv],output_dir=root,measured_results=report)
            pool.assert_not_called()
            self.assertFalse((root/'measured_nbti.json').exists())

    def test_nondefault_context_reaches_architecture_adapter(self):
        duty=dict(E_range_MJ=2,P_peak_MW=3,_e=np.array([0.,1.]),fc_hz=1,grid_pp5_MW=1)
        for settings in (DEFAULTS,replace(DEFAULTS,YEARS=40,DISC=0,ME=2,MP=3,TAU_COUPLING=.01),DEFAULTS):
            with patch.object(N.AS,'smes_in',return_value=(0,0,0,123)) as inp, patch.object(N.AS,'smes_app',return_value=({'years':settings.YEARS},1,2)) as app:
                result=N.build_arch_duty(duty,settings=settings)
                self.assertEqual(result['E_u'],settings.ME*2e6)
                self.assertEqual(result['P'],settings.MP*3e6)
                self.assertEqual(result['app']['years'],settings.YEARS)
                inp.assert_called_once_with(duty,settings=settings)
                self.assertEqual(app.call_args.args[3],settings.TAU_COUPLING)
                self.assertEqual(app.call_args.kwargs['settings'],settings)

    def test_producer_parser_and_duplicate_input_identity(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'sample.csv'; p.write_text('bytes')
            target=Path(td)/'report.json'
            rows=[dict(file=p.name,scaling=s) for s in C.SCALINGS]
            spec=C.identity([p],DEFAULTS,time_unit='s')
            target.write_text(json.dumps(C.envelope(spec,rows))); self.complete(target)
            with self.assertRaises(ValueError): C.admit(target,[p],DEFAULTS,time_unit='ms')
            changed=dict(spec,producer={'changed.py':'different'})
            with patch.object(C,'identity',return_value=changed), self.assertRaises(ValueError):
                C.admit(target,[p],DEFAULTS,time_unit='s')
            other=Path(td)/'other'; other.mkdir(); q=other/p.name; q.write_text('bytes')
            with self.assertRaises(ValueError): C.identity([p,q],DEFAULTS)

    def test_break_even_annuity_receives_selected_settings(self):
        from types import SimpleNamespace
        settings=replace(DEFAULTS,YEARS=40,DISC=0)
        result=dict(s_min=1,tco_musd=10,feasible=True,capex_musd=8,wallplug_kW=1,cost_musd={},
                    E_MJ=1,B_peak_T=1,dims_m={},cond_km_equiv=1,struct_t=1,ac_loss_W=1,fence_m=1)
        job=('a.csv','sync',{},'split','cfrp',12,11,10,9)
        with patch.object(N,'differential_evolution',return_value=SimpleNamespace(x=[1]*len(N.A.SOL_VARS))), \
             patch.object(N.A,'evaluate_solenoid',return_value={}), patch.object(N.A,'finish',return_value=result), \
             patch.object(N.CP,'empirical',return_value=dict(bottom_up_musd=2,green_E_musd=2)), \
             patch.object(N.C.M,'annuity',return_value=40) as annuity:
            row=N.optimise_one(job,settings=settings)
        annuity.assert_called_once_with(settings=settings)
        self.assertAlmostEqual(row['comparison']['breakeven_magnet_factor'],(12-(10-3.6))/3.6)

    def test_pending_and_altered_cost_rows_cannot_be_consumed(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'sample.csv'; p.write_text('bytes')
            target=Path(td)/'report.json'
            rows=[dict(file=p.name,scaling=s,smes_toroid_musd=10) for s in C.SCALINGS]
            target.write_text(json.dumps(C.envelope(C.identity([p],DEFAULTS),rows)))
            with self.assertRaisesRegex(ValueError,'completed study edition'):
                C.admit(target,[p],DEFAULTS)
            self.complete(target)
            self.assertEqual(C.admit(target,[p],DEFAULTS),rows)
            rows[0]['smes_toroid_musd']=0
            target.write_text(json.dumps(C.envelope(C.identity([p],DEFAULTS),rows)))
            with self.assertRaisesRegex(ValueError,'stale or altered'):
                C.admit(target,[p],DEFAULTS)
