"""Include both separately packaged skill test suites in default unittest discovery."""
from pathlib import Path
import unittest


def load_tests(loader, tests, pattern):
    root = Path(__file__).resolve().parent
    for folder in (root, root.parent / "skills/bimja-reel-studio/tests",
                   root.parent / "skills/openkatana-editing/scripts"):
        tests.addTests(unittest.TestLoader().discover(str(folder), pattern or "test*.py"))
    return tests
