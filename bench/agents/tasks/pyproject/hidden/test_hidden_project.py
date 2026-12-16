import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from project import ConfigError, find_project_root, read_settings


class HiddenProjectTest(unittest.TestCase):
    def test_non_table_tool_is_a_config_error(self):
        for tool in ("none", 3, ["fmt"]):
            with self.subTest(tool=tool), self.assertRaisesRegex(ConfigError, "tool must be a table"):
                read_settings({"tool": tool})

    def test_root_search_skips_a_non_table_tool(self):
        files = {"/a/b/pyproject.toml": {"tool": "none"}, "/a/.git": True}
        self.assertEqual(find_project_root(["/a/b", "/a"], files), "/a")

    def test_other_tools_do_not_matter(self):
        self.assertEqual(read_settings({"tool": {"other": 1}}), {})
