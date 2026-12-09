"""Equal interface node counts cannot authorize a different mechanical response."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import scipy.sparse as sp

SOURCE = Path(__file__).resolve().parents[1] / 'sim/phaseB7_ring/dual_cache.py'
spec = importlib.util.spec_from_file_location('dual_cache_under_test', SOURCE)
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)


class B7CacheTest(unittest.TestCase):
    def test_cache_store_publishes_only_complete_new_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'new-cache.npz'
            legacy = root / 'ss_H.npz'; legacy.write_bytes(b'legacy evidence')

            def interrupted_write(stream, **values):
                stream.write(b'partial npz bytes')
                raise OSError('interrupted cache write')

            with patch.object(cache.np, 'savez', side_effect=interrupted_write):
                with self.assertRaisesRegex(OSError, 'interrupted cache write'):
                    cache.store_response(path, 'selected', 1, np.eye(3), {'f_pre': np.ones(3)})
            self.assertFalse(path.exists())
            self.assertEqual(list(root.iterdir()), [legacy])
            self.assertEqual(legacy.read_bytes(), b'legacy evidence')
            cache.store_response(path, 'selected', 1, np.eye(3), {'f_pre': np.ones(3)})
            H, gx = cache.cached_response(path, 'selected', 1, ['f_pre'])
            np.testing.assert_array_equal(H, np.eye(3))
            np.testing.assert_array_equal(gx['f_pre'], np.ones(3))
            completed = path.read_bytes()
            with self.assertRaises(FileExistsError):
                cache.store_response(path, 'other', 1, np.zeros((3, 3)), {'f_pre': np.zeros(3)})
            self.assertEqual(path.read_bytes(), completed)
            with self.assertRaises(FileExistsError):
                cache.store_response(legacy, 'selected', 1, np.eye(3), {'f_pre': np.ones(3)})
            self.assertEqual(legacy.read_bytes(), b'legacy evidence')
            self.assertEqual(set(root.iterdir()), {legacy, path})

    def inputs(self):
        matrix = {'dim': np.array(3), 'val': np.array([2., 3., 4.]),
                  'rows': np.arange(3), 'cols': np.arange(3)}
        return matrix, sp.eye(3, format='csr'), {'f_pre': np.ones(3), 'f_sh': np.arange(3.), 'f_pr': np.zeros(3)}

    def test_identity_tracks_actual_assembly_not_node_count(self):
        matrix, interface, loads = self.inputs()
        identity = cache.assembly_identity(matrix, interface, loads, SOURCE)
        self.assertEqual(identity, cache.assembly_identity(matrix, interface, dict(reversed(list(loads.items()))), SOURCE))
        variants = []
        changed = {key: value.copy() for key, value in matrix.items()}
        changed['val'][0] += 1
        variants.append(cache.assembly_identity(changed, interface, loads, SOURCE))
        changed_shape = dict(matrix, val=matrix['val'].reshape(1, 3))
        variants.append(cache.assembly_identity(changed_shape, interface, loads, SOURCE))
        changed_interface = interface.copy(); changed_interface.data[0] += .1
        variants.append(cache.assembly_identity(matrix, changed_interface, loads, SOURCE))
        changed_loads = {key: value.copy() for key, value in loads.items()}
        changed_loads['f_pre'][0] += 1
        variants.append(cache.assembly_identity(matrix, interface, changed_loads, SOURCE))
        changed['val'] = matrix['val'].astype(np.float32)
        variants.append(cache.assembly_identity(changed, interface, loads, SOURCE))
        with patch.object(cache, 'PROFILE', 'B7-dual-H-next'):
            variants.append(cache.assembly_identity(matrix, interface, loads, SOURCE))
        with patch.object(cache.scipy, '__version__', 'different-version'):
            variants.append(cache.assembly_identity(matrix, interface, loads, SOURCE))
        with tempfile.TemporaryDirectory() as directory:
            producer = Path(directory) / 'producer.py'; producer.write_text('changed source')
            variants.append(cache.assembly_identity(matrix, interface, loads, producer))
        self.assertTrue(all(candidate != identity for candidate in variants))

    def test_existing_old_foreign_and_malformed_cache_rejected_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'cache.npz'
            self.assertIsNone(cache.cached_response(path, 'selected', 1, ['f_pre']))
            valid = dict(identity='selected', n=1, H=np.eye(3), g_f_pre=np.ones(3))
            variants = [dict(n=1, H=np.eye(3), g_f_pre=np.ones(3)),
                        dict(valid, identity='foreign'), dict(valid, n=2),
                        dict(valid, H=np.eye(2)), dict(valid, g_f_pre=np.ones(2)),
                        dict(valid, identity=np.array(['selected'])),
                        dict(valid, H=np.full((3, 3), np.nan))]
            for values in variants:
                with self.subTest(keys=values.keys()):
                    np.savez(path, **values)
                    original = path.read_bytes()
                    with self.assertRaises(ValueError):
                        cache.cached_response(path, 'selected', 1, ['f_pre'])
                    self.assertEqual(path.read_bytes(), original)
            path.write_bytes(b'not an npz file')
            with self.assertRaises(ValueError):
                cache.cached_response(path, 'selected', 1, ['f_pre'])
            self.assertEqual(path.read_bytes(), b'not an npz file')

    def test_exact_response_admitted(self):
        with tempfile.TemporaryDirectory() as directory:
            matrix, interface, loads = self.inputs()
            identity = cache.assembly_identity(matrix, interface, loads, SOURCE)
            path = Path(directory) / f'ss_H-v2-{identity}.npz'
            np.savez(path, identity=identity, n=1, H=np.eye(3),
                     **{'g_' + name: value for name, value in loads.items()})
            H, gx = cache.cached_response(path, identity, 1, loads)
            np.testing.assert_array_equal(H, np.eye(3))
            for name in loads:
                np.testing.assert_array_equal(gx[name], loads[name])
