import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from project import ConfigError, find_project_root, read_settings


class ProjectTest(unittest.TestCase):
    def test_settings(self):
        pyproject = {"tool": {"fmt": {"line-length": 100}}}
        self.assertEqual(read_settings(pyproject), {"line_length": 100})
        self.assertEqual(read_settings({}), {})

    def test_non_table_settings(self):
        with self.assertRaises(ConfigError):
            read_settings({"tool": {"fmt": 3}})

    def test_root(self):
        files = {"/a/b/pyproject.toml": {"tool": {"fmt": {}}}, "/a/.git": True}
        self.assertEqual(find_project_root(["/a/b/c", "/a/b", "/a"], files), "/a/b")
        self.assertEqual(find_project_root(["/x"], {}), "/")
