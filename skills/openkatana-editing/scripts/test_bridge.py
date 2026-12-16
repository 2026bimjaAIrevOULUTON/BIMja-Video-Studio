from contextlib import redirect_stderr
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('bridge', Path(__file__).with_name('openkatana_bridge.py'))
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class BridgeTests(unittest.TestCase):
    def invoke(self, tail, git_outputs, args=None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            if args is not None:
                (root/'args.json').write_text(json.dumps(args))
                tail = [*tail, '--arguments', str(root/'args.json')]
            argv = ['bridge', '--engine', str(root/'engine'), '--workspace', str(root/'work'), *tail]
            with patch('sys.argv', argv), patch.object(bridge.subprocess, 'check_output', side_effect=git_outputs), patch.object(bridge.subprocess, 'run') as run:
                run.return_value.returncode = 0
                try:
                    with redirect_stderr(io.StringIO()):
                        code = bridge.main()
                except SystemExit as exc:
                    code = exc.code
                return code, run.call_args

    def test_all_catalog_names_reach_upstream_dispatch(self):
        path = Path(__file__).resolve().parents[1] / 'references/catalog.json'
        for op in json.loads(path.read_text(encoding='utf-8')):
            with self.subTest(name=op['name']):
                code, call = self.invoke(['call', op['name']], [bridge.PIN, ''], args={})
                self.assertEqual(code, 0)
                command = call.args[0]
                self.assertEqual(command[:6], [sys.executable, '-m', 'openkatana',
                                               'call', op['name'], '--arguments'])
                self.assertEqual(Path(command[6]).name, 'args.json')
                self.assertEqual(command[7], '--workspace')
                self.assertEqual(Path(command[8]).name, 'work')

    def test_catalog_and_doctor(self):
        for action, operation in [('catalog', 'tools'), ('doctor', 'doctor')]:
            code, call = self.invoke([action], [bridge.PIN, ''])
            self.assertEqual(code, 0)
            self.assertEqual(call.args[0][:4], [sys.executable, '-m', 'openkatana', operation])

    def test_stale_revision_does_not_execute(self):
        code, call = self.invoke(['catalog'], ['wrong\n'])
        self.assertEqual(code, 2)
        self.assertIsNone(call)

    def test_modified_engine_does_not_execute(self):
        code, call = self.invoke(['catalog'], [bridge.PIN, ' M openkatana/agent_api.py'])
        self.assertEqual(code, 2)
        self.assertIsNone(call)

    def test_non_object_arguments_do_not_execute(self):
        code, call = self.invoke(['call', 'create_project'], [bridge.PIN, ''], args=[])
        self.assertEqual(code, 2)
        self.assertIsNone(call)

    def test_missing_checkout_is_explicit(self):
        code, call = self.invoke(['catalog'], [OSError('missing checkout')])
        self.assertEqual(code, 2)
        self.assertIsNone(call)

    def test_tool_arguments_are_not_shell_code(self):
        code, call = self.invoke(['call', 'create_project'], [bridge.PIN, ''], args={'name': 'a; echo unexpected'})
        self.assertEqual(code, 0)
        command = call.args[0]
        self.assertIsInstance(command, list)
        self.assertIn('create_project', command)
        self.assertFalse(call.kwargs.get('shell', False))


if __name__ == '__main__':
    unittest.main()
