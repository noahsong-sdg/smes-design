"""One fresh economics render supplies every artifact before publication begins."""
import importlib.util
import json
import os
import select
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ECON = ROOT / 'integrated/economics'
PUBLISHED = {
    'page_values.json': ECON / 'page_values.json',
    'smes_economics.html': ECON / 'smes_economics.html',
    'index.html': ROOT / 'site/index.html',
    'artifact.html': ROOT / 'site/artifact.html',
}


def run_node(code, *arguments, cwd=None):
    return subprocess.run(['node', '-e', textwrap.dedent(code), str(ROOT), *map(str, arguments)],
                          cwd=cwd, capture_output=True, text=True)


class SitePublicationTest(unittest.TestCase):
    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_python_import_does_not_read_inputs_or_publish(self):
        code = '''
import importlib.util, pathlib, sys
from unittest.mock import patch
source = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location('economics_import_probe', source)
module = importlib.util.module_from_spec(spec)
with patch.object(pathlib.Path, 'read_text', side_effect=AssertionError('import read input')), patch.object(pathlib.Path, 'write_text', side_effect=AssertionError('import wrote output')):
    spec.loader.exec_module(module)
assert callable(module.render_economics)
'''
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, '-c', code, str(ECON / 'build_page.py')],
                                    cwd=directory, capture_output=True, text=True)
            self.assert_success(result)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_node_imports_do_not_read_economics_inputs_or_publish(self):
        code = r'''
const fs = require('fs'), path = require('path');
const root = process.argv[1];
const read = fs.readFileSync;
fs.readFileSync = function(file, ...args) {
  const name = String(file);
  if (name.startsWith(root) && !name.includes('node_modules') && /\.(json|html)$/.test(name)) {
    throw new Error('import read persisted project data: ' + name);
  }
  return read.call(this, file, ...args);
};
fs.writeFileSync = () => { throw new Error('import published output'); };
const site = require(path.join(root, 'site/build.cjs'));
const lessons = require(path.join(root, 'site/lessons.cjs'));
if (typeof site.renderSite !== 'function' || typeof site.build !== 'function' || typeof lessons !== 'function') throw new Error('missing render API');
'''
        with tempfile.TemporaryDirectory() as directory:
            self.assert_success(run_node(code, cwd=directory))
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_site_cli_rebuilds_all_four_current_artifacts_from_unrelated_cwd(self):
        expected = {name: path.read_bytes() for name, path in PUBLISHED.items()}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / 'published'
            unrelated = root / 'unrelated'
            unrelated.mkdir()
            result = subprocess.run(['node', str(ROOT / 'site/build.cjs'),
                                     '--output-dir', str(output)], cwd=unrelated,
                                    capture_output=True, text=True)
            self.assert_success(result)
            for name, baseline in expected.items():
                with self.subTest(name=name):
                    self.assertEqual((output / name).read_bytes(), baseline)
            self.assertEqual(list(unrelated.iterdir()), [])

    def test_site_uses_fresh_producer_not_stale_saved_values_or_html(self):
        code = r'''
const fs = require('fs'), path = require('path');
const root = process.argv[1], out = process.argv[2];
const read = fs.readFileSync;
const stale = new Set(['page_values.json','smes_economics.html'].map(n => path.join(root,'integrated/economics',n)));
fs.readFileSync = function(file, ...args) {
  if (stale.has(path.resolve(String(file)))) throw new Error('stale saved economics read');
  return read.call(this,file,...args);
};
require(path.join(root,'site/build.cjs')).build(out);
'''
        expected = {name: path.read_bytes() for name, path in PUBLISHED.items()}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'published'
            output.mkdir()
            (output / 'page_values.json').write_text('{"E":"stale epoch"}')
            (output / 'smes_economics.html').write_text('<main>stale saved HTML</main>')
            self.assert_success(run_node(code, output, cwd=directory))
            for name, baseline in expected.items():
                with self.subTest(name=name):
                    self.assertEqual((output / name).read_bytes(), baseline)

    def test_cached_lessons_and_site_render_take_each_supplied_epoch(self):
        code = r'''
const assert = require('assert'), path = require('path');
const root = process.argv[1];
const values = require(path.join(root,'integrated/economics/page_values.json'));
const createLessons = require(path.join(root,'site/lessons.cjs'));
const {renderSite} = require(path.join(root,'site/build.cjs'));
const one = {...values,E:'epoch-one'}, two = {...values,E:'epoch-two'};
const first = createLessons(one), second = createLessons(two);
assert(first[0].example.includes('epoch-one'));
assert(second[0].example.includes('epoch-two'));
assert(!first[0].example.includes('epoch-two'));
const renderOne = renderSite({values:one,body:'<p>fresh-body-one</p>',html:'<main>unused stale HTML</main>'});
const renderTwo = renderSite({values:two,body:'<p>fresh-body-two</p>',html:'<main>unused stale HTML</main>'});
assert(renderOne.artifact.includes('fresh-body-one'));
assert(renderOne.artifact.includes('epoch-one'));
assert(!renderOne.artifact.includes('epoch-two'));
assert(renderTwo.artifact.includes('fresh-body-two'));
assert(renderTwo.artifact.includes('epoch-two'));
assert(!renderTwo.artifact.includes('unused stale HTML'));
assert.strictEqual(renderTwo.lessonCount,8);
'''
        self.assert_success(run_node(code))

    def test_late_site_render_failure_preserves_every_existing_output(self):
        code = r'''
const fs = require('fs'), path = require('path');
const root = process.argv[1], out = process.argv[2];
const read = fs.readFileSync;
fs.readFileSync = function(file,...args) {
  if (path.resolve(String(file)) === path.join(root,'site/site.css')) throw new Error('injected late CSS failure');
  return read.call(this,file,...args);
};
require(path.join(root,'site/build.cjs')).build(out);
'''
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            old = {name: ('old edition: ' + name).encode() for name in PUBLISHED}
            for name, value in old.items():
                (output / name).write_bytes(value)
            result = run_node(code, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('injected late CSS failure', result.stderr)
            self.assertEqual({name: (output / name).read_bytes() for name in old}, old)

    def test_second_stage_failure_preserves_old_outputs_and_cleans_staging(self):
        spec = importlib.util.spec_from_file_location('page_publication_probe', ECON / 'page_publication.py')
        publisher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(publisher)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            old = {output / name: 'old edition: ' + name for name in PUBLISHED}
            for path, value in old.items():
                path.write_text(value)
            fdopen = publisher.os.fdopen
            calls = []

            def failing_second_stream(*args, **kwargs):
                calls.append(args[0])
                if len(calls) == 2:
                    # The first file was fully staged, but none may be replaced yet.
                    self.assertEqual({path: path.read_text() for path in old}, old)
                    publisher.os.close(args[0])
                    raise OSError('injected second-stage stream failure')
                return fdopen(*args, **kwargs)

            with patch.object(publisher.os, 'fdopen', side_effect=failing_second_stream):
                with self.assertRaisesRegex(OSError, 'second-stage stream failure'):
                    publisher.publish({path: 'new edition' for path in old})
            self.assertEqual(len(calls), 2)
            self.assertEqual({path: path.read_text() for path in old}, old)
            self.assertEqual({path.name for path in output.iterdir()}, set(PUBLISHED))

    def test_overlapping_writers_wait_and_dead_owner_releases_claim(self):
        # A standalone economics writer overlaps the site's four-file publication.
        owner_code = r"""
import os, pathlib, sys
sys.path.insert(0, sys.argv[1])
import page_publication as P
root = pathlib.Path(sys.argv[2])
fdopen = P.os.fdopen
def pause_in_stage(*args, **kwargs):
    print('staging', flush=True)
    sys.stdin.readline()
    return fdopen(*args, **kwargs)
P.os.fdopen = pause_in_stage
P.publish({root/'economics/page_values.json':'first values',root/'economics/smes_economics.html':'first html'})
"""
        contender_code = r"""
import pathlib, sys
sys.path.insert(0, sys.argv[1])
import page_publication as P
root = pathlib.Path(sys.argv[2])
print('attempting', flush=True)
P.publish({root/'economics/page_values.json':'second values',root/'economics/smes_economics.html':'second html',root/'site/index.html':'second index',root/'site/artifact.html':'second artifact'})
print('published', flush=True)
"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'economics').mkdir()
            (root / 'site').mkdir()
            first_tmp, second_tmp = root / 'first-tmp', root / 'second-tmp'
            first_tmp.mkdir()
            second_tmp.mkdir()
            destinations = (root/'economics/page_values.json', root/'economics/smes_economics.html',
                            root/'site/index.html', root/'site/artifact.html')
            for path in destinations:
                path.write_text('old edition')
            owner = subprocess.Popen([sys.executable, '-c', owner_code, str(ECON), str(root)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True,
                                     env={**os.environ, 'TMPDIR': str(first_tmp)})
            contender = None
            try:
                self.assertTrue(select.select([owner.stdout], [], [], 5)[0], 'owner never reached staging')
                self.assertEqual(owner.stdout.readline().strip(), 'staging')
                contender = subprocess.Popen([sys.executable, '-c', contender_code, str(ECON), str(root)],
                                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                             env={**os.environ, 'TMPDIR': str(second_tmp)})
                self.assertTrue(select.select([contender.stdout], [], [], 5)[0], 'contender never reached publication')
                self.assertEqual(contender.stdout.readline().strip(), 'attempting')
                self.assertFalse(select.select([contender.stdout], [], [], 0.15)[0],
                                 'contender published while overlapping owner held its claim')
                self.assertEqual([path.read_text() for path in destinations], ['old edition'] * 4)
                owner.kill()
                owner.communicate(timeout=5)
                stdout, stderr = contender.communicate(timeout=5)
                self.assertEqual(contender.returncode, 0, stderr)
                self.assertEqual(stdout.strip(), 'published')
                self.assertEqual([path.read_text() for path in destinations],
                                 ['second values', 'second html', 'second index', 'second artifact'])
            finally:
                for child in (owner, contender):
                    if child is not None and child.poll() is None:
                        child.kill()
                        child.communicate(timeout=5)

    def test_retained_ancestor_and_symlink_outputs_fail_before_lock_or_staging(self):
        spec = importlib.util.spec_from_file_location('retained_publication_probe', ECON / 'page_publication.py')
        publisher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(publisher)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            retained = root / 'retained'
            nested = retained / 'nested'
            nested.mkdir(parents=True)
            marker = retained / '.retained-campaign'
            marker.write_text('immutable evidence')
            alias = root / 'retained-alias'
            alias.symlink_to(retained, target_is_directory=True)
            originals = {retained / 'page.html': b'old root html', nested / 'page.html': b'old nested html'}
            for path, value in originals.items():
                path.write_bytes(value)
            for destination in (*originals, alias / 'nested/page.html'):
                with self.subTest(destination=destination):
                    with patch.object(publisher.tempfile, 'mkstemp', side_effect=AssertionError('staging began')), patch.object(Path, 'open', side_effect=AssertionError('output opened')), patch.object(publisher.os, 'open', side_effect=AssertionError('lock opened')):
                        with self.assertRaisesRegex(ValueError, 'retained'):
                            publisher.publish({destination: 'new page'})
            self.assertEqual({path: path.read_bytes() for path in originals}, originals)
            self.assertEqual(marker.read_text(), 'immutable evidence')

    def test_page_clis_preserve_existing_retained_html_and_values(self):
        with tempfile.TemporaryDirectory() as directory:
            retained = Path(directory)
            (retained / '.retained-campaign').write_text('immutable evidence')
            html = retained / 'existing.html'
            values = retained / 'page_values.json'
            original_html = b'<!doctype html><html><head></head><body><main>\\(x^2\\)</main></body></html>'
            html.write_bytes(original_html)
            values.write_bytes(b'{"old":"edition"}')
            commands = ([sys.executable, str(ECON / 'build_page.py'), str(html)],
                        ['node', str(ECON / 'render_math.cjs'), str(html)])
            for command in commands:
                with self.subTest(command=command):
                    result = subprocess.run(command, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('retained', result.stderr)
                    self.assertEqual(html.read_bytes(), original_html)
                    self.assertEqual(values.read_bytes(), b'{"old":"edition"}')
            self.assertEqual({path.name for path in retained.iterdir()},
                             {'.retained-campaign', 'existing.html', 'page_values.json'})

    def test_standalone_html_cannot_collide_with_colocated_values(self):
        code = r"""
import importlib.util, pathlib, sys
from unittest.mock import patch
source, output = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
spec = importlib.util.spec_from_file_location('economics_collision_probe', source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
sys.argv[:] = [str(source), str(output)]
with patch.object(module, 'render_economics', side_effect=AssertionError('renderer ran before collision check')):
    module.main()
"""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'page_values.json'
            original = b'{"old":"selected edition"}'
            output.write_bytes(original)
            result = subprocess.run([sys.executable, '-c', code,
                                     str(ECON / 'build_page.py'), str(output)],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('page_values.json', result.stderr)
            self.assertNotIn('renderer ran before collision check', result.stderr)
            self.assertEqual(output.read_bytes(), original)
            self.assertEqual([path.name for path in Path(directory).iterdir()], ['page_values.json'])

    def test_paused_inplace_renderer_refuses_to_overwrite_new_standalone_body(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            html = root / 'smes_economics.html'
            html.write_text('<!doctype html><html><head></head><body><main>old selected body \\(x^2\\)</main></body></html>')
            (root / 'page_values.json').write_text('{"old":"values"}')
            for name in ('index.html', 'artifact.html'):
                (root / name).write_text('old site: ' + name)
            hook = root / 'pause-publication.cjs'
            hook.write_text(r"""
const fs = require('fs');
const publication = require(PUBLICATION_MODULE);
const publish = publication.publish;
publication.publish = (entries, expected) => {
  process.stdout.write('rendered-old-body\n');
  fs.readSync(0, Buffer.alloc(1), 0, 1, null);
  return publish(entries, expected);
};
""".replace('PUBLICATION_MODULE', json.dumps(str(ECON / 'publication.cjs'))))
            renderer = subprocess.Popen(['node', '--require', str(hook),
                                         str(ECON / 'render_math.cjs'), str(html)],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, text=True)
            try:
                self.assertTrue(select.select([renderer.stdout], [], [], 5)[0],
                                'renderer never reached publication')
                self.assertEqual(renderer.stdout.readline().strip(), 'rendered-old-body')
                rebuilt = subprocess.run([sys.executable, str(ECON / 'build_page.py'), str(html)],
                                         capture_output=True, text=True)
                self.assert_success(rebuilt)
                expected = {name: (root / name).read_bytes() for name in PUBLISHED}
                self.assertEqual(expected['smes_economics.html'], PUBLISHED['smes_economics.html'].read_bytes())
                self.assertEqual(expected['page_values.json'], PUBLISHED['page_values.json'].read_bytes())
                stdout, stderr = renderer.communicate(input='\n', timeout=5)
                self.assertNotEqual(renderer.returncode, 0, stdout)
                self.assertIn('in-place source changed', stderr)
                self.assertEqual({name: (root / name).read_bytes() for name in expected}, expected)
            finally:
                if renderer.poll() is None:
                    renderer.kill()
                    renderer.communicate(timeout=5)

    def test_standalone_invalid_katex_preserves_every_existing_artifact(self):
        code = r"""
import importlib.util, pathlib, sys
from unittest.mock import patch
source, output = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
spec = importlib.util.spec_from_file_location('economics_invalid_math_probe', source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
read_text = pathlib.Path.read_text
def invalid_math(path,*args,**kwargs):
    text = read_text(path,*args,**kwargs)
    return text + r'\(\invalidEconomicsTeXCommand\)' if path.name == 'page_template.html' else text
sys.argv[:] = [str(source), str(output)]
with patch.object(pathlib.Path,'read_text',invalid_math):
    module.main()
"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = {name: ('old published edition: ' + name).encode() for name in PUBLISHED}
            for name, value in original.items():
                (root / name).write_bytes(value)
            result = subprocess.run([sys.executable, '-c', code, str(ECON / 'build_page.py'),
                                     str(root / 'smes_economics.html')],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('economics math rendering failed', result.stderr)
            self.assertIn('invalidEconomicsTeXCommand', result.stderr)
            self.assertEqual({name: (root / name).read_bytes() for name in original}, original)
            self.assertEqual({path.name for path in root.iterdir()}, set(PUBLISHED))

    def test_standalone_python_colocates_values_and_outputs_exact_current_html(self):
        expected_html = PUBLISHED['smes_economics.html'].read_bytes()
        expected_values = PUBLISHED['page_values.json'].read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'standalone.html'
            result = subprocess.run([sys.executable, str(ECON / 'build_page.py'), str(output)],
                                    cwd=directory, capture_output=True, text=True)
            self.assert_success(result)
            self.assertEqual(output.read_bytes(), expected_html)
            self.assertEqual((output.parent / 'page_values.json').read_bytes(), expected_values)

    def test_json_protocol_returns_one_consistent_render_without_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, str(ECON / 'build_page.py'), '--json'],
                                    cwd=directory, capture_output=True, text=True)
            self.assert_success(result)
            rendered = json.loads(result.stdout)
            self.assertEqual(rendered['values'], json.loads(PUBLISHED['page_values.json'].read_text()))
            self.assertEqual(rendered['html'].encode(), PUBLISHED['smes_economics.html'].read_bytes())
            self.assertIn(rendered['body'], rendered['html'])
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_unresolved_template_is_rejected_with_optimized_python(self):
        code = r'''
import importlib.util, pathlib, sys
from unittest.mock import patch
source = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location('economics_validation_probe', source/'build_page.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original = pathlib.Path.read_text
def broken_template(path,*args,**kwargs):
    text = original(path,*args,**kwargs)
    return text + '{{unresolved_test_value}}' if path.name == 'page_template.html' else text
with patch.object(pathlib.Path,'read_text',broken_template):
    module.render_economics(source_dir=source)
'''
        result = subprocess.run([sys.executable, '-O', '-c', code, str(ECON)],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unresolved_test_value', result.stderr)


if __name__ == '__main__':
    unittest.main()
