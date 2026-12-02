"""路径与会话状态的测试：默认输出目录、XDG 重定向、状态目录可写。"""

from __future__ import annotations

import os
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ytk import paths  # noqa: E402


class DefaultOutputTest(unittest.TestCase):
    def test_follows_current_directory(self):
        with mock.patch.object(Path, "cwd", return_value=Path("D:/work")):
            self.assertEqual(paths.default_output(), Path("D:/work/雨课堂课件"))


class ConfigureStateTest(unittest.TestCase):
    def test_redirects_xdg_to_repo_state(self):
        env: dict[str, str] = {}
        with mock.patch.dict(os.environ, env, clear=True):
            state = paths.configure_state()
            self.assertEqual(Path(os.environ["XDG_DATA_HOME"]), state / "data")
            self.assertEqual(Path(os.environ["XDG_CACHE_HOME"]), state / "cache")
            self.assertEqual(os.environ["PYTHONUTF8"], "1")

    def test_does_not_override_existing_values(self):
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": "C:/custom"}, clear=True):
            paths.configure_state()
            self.assertEqual(os.environ["XDG_DATA_HOME"], "C:/custom")


class StateReadyTest(unittest.TestCase):
    def test_creates_and_cleans_probe(self):
        ok, detail = paths.state_ready()
        self.assertTrue(ok, detail)
        self.assertTrue(Path(detail).is_dir())
        self.assertFalse((Path(detail) / ".write-probe").exists())


if __name__ == "__main__":
    unittest.main()
