"""Sweep identity and offline reporting; never execute an economic optimisation."""
import os
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = '''
import copy, hashlib, io, json, tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(sys.argv[1]) / 'integrated/economics'))
from smes.integrated.economics import wide_band as W
from smes.integrated.economics import wide_band_check as C
from unittest import TestCase
T = TestCase()
SOURCE = Path(sys.argv[1]) / 'studies/economics/evidence'
class Pool:
    stop = False
    executed = []
    def __init__(self, *args): pass
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def imap_unordered(self, function, jobs):
        for index, job in enumerate(jobs):
            if self.stop and index == 1:
                raise RuntimeError('interrupted')
            self.executed.append(job)
            if isinstance(job[0], str):
                yield {**job[1], 'mode':job[0]}
            else:
                yield dict(k=job[0], p=job[1], code=W.CODE)
'''


class WideBandEditionsTest(unittest.TestCase):
    def run_case(self, body):
        result = subprocess.run([sys.executable, '-c', BOOTSTRAP + textwrap.dedent(body), str(ROOT)],
                                cwd=ROOT, env=dict(os.environ, OPENBLAS_NUM_THREADS='1'),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_changed_sample_count_and_producer_refuse_before_work(self):
        self.run_case('''
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with patch.object(W, 'Pool', Pool), patch.object(W, 'build_duties', return_value=({}, {})), patch.object(W, 'report', return_value={'summary':{}}), redirect_stdout(io.StringIO()):
                W.main(2, root)
            original = (root/'wide_band.jsonl').read_bytes()
            with patch.object(W, 'Pool', side_effect=AssertionError('worker started')):
                with T.assertRaisesRegex(ValueError, 'edition differs'): W.main(3, root)
                with patch.object(W, 'PRODUCER', 'f'*64), patch.object(W, 'producer_identity', return_value='f'*64):
                    with T.assertRaisesRegex(ValueError, 'edition differs'): W.main(2, root)
            T.assertEqual((root/'wide_band.jsonl').read_bytes(), original)
        ''')

    def test_partial_attempt_resumes_only_exact_remaining_sample(self):
        self.run_case('''
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with patch.object(W, 'Pool', Pool), patch.object(W, 'build_duties', return_value=({}, {})), patch.object(W, 'report', return_value={'summary':{}}), redirect_stdout(io.StringIO()):
                Pool.stop = True
                with T.assertRaisesRegex(RuntimeError, 'interrupted'): W.main(2, root)
                first = (root/'wide_band.jsonl').read_bytes()
                Pool.stop = False; Pool.executed = []
                W.main(2, root)
                T.assertEqual([job[0] for job in Pool.executed], [1])
                T.assertTrue((root/'wide_band.jsonl').read_bytes().startswith(first))
                Pool.executed = []
                with patch.object(W, 'build_duties', side_effect=AssertionError('complete edition rebuilt duties')):
                    W.main(2, root)
                T.assertEqual(Pool.executed, [])
        ''')

    def test_unowned_rows_or_pickle_are_never_adopted(self):
        self.run_case('''
        for filename in ('wide_band.jsonl', 'wide_band_duties.pkl'):
            with tempfile.TemporaryDirectory() as name:
                root = Path(name); path = root/filename; path.write_bytes(b'original unbound data')
                with patch.object(W.pickle, 'loads', side_effect=AssertionError('unowned pickle loaded')), patch.object(W, 'Pool', side_effect=AssertionError('worker started')):
                    with T.assertRaisesRegex(ValueError, 'no edition ownership'): W.main(2, root)
                T.assertEqual(path.read_bytes(), b'original unbound data')
                T.assertFalse((root/'wide_band-edition.json').exists())
        ''')

    def test_forged_parameter_row_is_not_skipped(self):
        self.run_case('''
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with patch.object(W, 'Pool', Pool), patch.object(W, 'build_duties', return_value=({}, {})), patch.object(W, 'report', return_value={'summary':{}}), redirect_stdout(io.StringIO()):
                W.main(2, root)
            rows = W.read_rows(root/'wide_band.jsonl'); rows[0]['p']['mw'] = -1
            path = root/'wide_band.jsonl'; path.write_text(''.join(json.dumps(row)+'\\n' for row in rows))
            with patch.object(W, 'Pool', side_effect=AssertionError('worker started')):
                with T.assertRaisesRegex(ValueError, 'different sampled parameters'): W.main(2, root)
        ''')

    def test_check_edition_binds_exact_base_bytes_in_execution_and_reporting(self):
        self.run_case('''
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); base = root/'base'; directory = root/'checks'
            with patch.object(W, 'Pool', Pool), patch.object(W, 'build_duties', return_value=({}, {})), patch.object(W, 'report', return_value={'summary':{}}), redirect_stdout(io.StringIO()):
                W.main(2, base)
            rows = base/'wide_band.jsonl'
            with patch.object(C, 'Pool', Pool), patch.object(W, 'build_duties', return_value=({}, {})), patch.object(C, 'report', return_value={}), redirect_stdout(io.StringIO()):
                C.main(rows, directory)
            # Same k/parameters, different exact result bytes: whitespace alone differs.
            rows.write_bytes(rows.read_bytes().replace(b'"k":', b'"k" :'))
            with patch.object(C, 'Pool', side_effect=AssertionError('worker started')):
                with T.assertRaisesRegex(ValueError, 'edition differs'): C.main(rows, directory)
                with T.assertRaisesRegex(ValueError, 'different exact base-results'): C.main(rows, None, checks_path=directory/'wide_band_check.jsonl')
        ''')

    def test_cold_historical_reports_reproduce_saved_json_without_work_or_writes(self):
        self.run_case('''
        names = ('wide_band.jsonl','wide_band.json','wide_band_check.jsonl','wide_band_check.json')
        before = {name:(SOURCE/name).read_bytes() for name in names}
        with patch.object(W, 'Pool', side_effect=AssertionError('worker started')), patch.object(C, 'Pool', side_effect=AssertionError('worker started')), patch.object(W, 'build_duties', side_effect=AssertionError('duty cache used')), patch.object(W, 'optimise', side_effect=AssertionError('optimizer used')), redirect_stdout(io.StringIO()):
            T.assertEqual(json.loads(json.dumps(W.main(600, None, rows_path=SOURCE/'wide_band.jsonl'))), json.loads(before['wide_band.json']))
            T.assertEqual(C.main(SOURCE/'wide_band.jsonl', None, checks_path=SOURCE/'wide_band_check.jsonl'), json.loads(before['wide_band_check.json']))
        T.assertEqual({name:(SOURCE/name).read_bytes() for name in names}, before)
        ''')

    def test_legacy_check_pairing_rejects_changed_sample(self):
        self.run_case('''
        base = W.read_rows(SOURCE/'wide_band.jsonl'); checks = W.read_rows(SOURCE/'wide_band_check.jsonl')
        checks[0]['p']['mw'] = -1
        with T.assertRaisesRegex(ValueError, 'exact base sample'): C.report(base, checks)
        ''')

    def test_live_model_data_changes_invalidate_producer_before_work(self):
        self.run_case('''
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); paths = []
            for index, original in enumerate(W.SRC):
                target = root/str(index); target.write_bytes(original.read_bytes()); paths.append(target)
            T.assertEqual(W.producer_identity(paths), W.PRODUCER)
            for filename in ('optimize.json', 'field_surrogate.npz', 'copper.py'):
                index = next(index for index, original in enumerate(W.SRC) if original.name == filename)
                old = paths[index].read_bytes(); paths[index].write_bytes(old+b'changed')
                T.assertNotEqual(W.producer_identity(paths), W.PRODUCER)
                changed = W.producer_identity(paths)
                with patch.object(W, 'producer_identity', return_value=changed), patch.object(W, 'Pool', side_effect=AssertionError('worker started')):
                    with T.assertRaisesRegex(ValueError, 'inputs changed'): W.main(2, root/'run')
                paths[index].write_bytes(old)
        ''')

    def test_unbound_historical_result_changes_do_not_generate_new_report(self):
        self.run_case('''
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); base = root/'wide_band.jsonl'; checks = root/'wide_band_check.jsonl'
            rows = W.read_rows(SOURCE/'wide_band.jsonl'); rows[0]['bu']['tco'] *= 2
            base.write_text(''.join(json.dumps(row)+'\\n' for row in rows))
            checks.write_bytes((SOURCE/'wide_band_check.jsonl').read_bytes())
            with T.assertRaisesRegex(ValueError, 'historical sweep'):
                C.main(base, None, checks_path=checks)
            base.write_bytes((SOURCE/'wide_band.jsonl').read_bytes())
            rows = W.read_rows(checks); rows[0]['bu']['tco'] *= 2
            checks.write_text(''.join(json.dumps(row)+'\\n' for row in rows))
            with T.assertRaisesRegex(ValueError, 'exact retained base/check pair'):
                C.main(base, None, checks_path=checks)
        ''')

    def test_sweep_and_check_modes_share_one_directory_claim(self):
        self.run_case('''
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with W.edition_directory(root, 'wide_band', {'fixture':'sweep'}):
                with T.assertRaisesRegex(ValueError, 'Another process owns'):
                    with W.edition_directory(root, 'wide_band_check', {'fixture':'check'}):
                        raise AssertionError('second mode entered directory')
                T.assertFalse((root/'wide_band_check-edition.json').exists())
        ''')

    def test_source_and_retained_destinations_refuse(self):
        self.run_case('''
        with T.assertRaisesRegex(ValueError, 'outside source'): W.main(2, SOURCE/'temporary-sweep')
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); (root/'.retained-campaign').touch()
            with T.assertRaisesRegex(ValueError, 'retained evidence'): W.main(2, root/'child')
            T.assertFalse((root/'child').exists())
        ''')


if __name__ == '__main__':
    unittest.main()
