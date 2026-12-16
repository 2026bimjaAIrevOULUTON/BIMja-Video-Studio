import importlib.util
import json
from pathlib import Path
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
                    code = bridge.main()
                except SystemExit as exc:
                    code = exc.code
                return code, run.call_args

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
