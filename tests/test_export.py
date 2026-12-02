"""命令行参数翻译的测试：本工具的选项 → 上游 argparse 参数。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ytk import export  # noqa: E402


class BuildArgvTest(unittest.TestCase):
    def test_download_by_default(self):
        argv = export.build_argv("https://www.yuketang.cn/v2/web/index", out="D:/out")
        self.assertEqual(argv[:4], ["--url", "https://www.yuketang.cn/v2/web/index", "--out", "D:/out"])
        self.assertIn("--all", argv)
        self.assertNotIn("--list", argv)

    def test_list_mode_never_downloads(self):
        argv = export.build_argv("https://x", only_list=True)
        self.assertIn("--list", argv)
        self.assertNotIn("--all", argv)

    def test_multiple_courses_become_repeated_flags(self):
        argv = export.build_argv("https://x", courses=["电路基础", "工程数学"])
        self.assertEqual(argv.count("--course"), 2)
        self.assertIn("电路基础", argv)
        self.assertIn("工程数学", argv)

    def test_all_terms_and_jobs(self):
        argv = export.build_argv("https://x", all_terms=True, jobs=3, wait=120)
        self.assertIn("--all-terms", argv)
        self.assertEqual(argv[argv.index("--jobs") + 1], "3")
        self.assertEqual(argv[argv.index("--wait") + 1], "120")

    def test_extra_flags_pass_through(self):
        argv = export.build_argv("https://x", extra=["--tidy", "--dry-run"])
        self.assertEqual(argv[-2:], ["--tidy", "--dry-run"])


class InteractiveTest(unittest.TestCase):
    def test_empty_stdin_returns_no_args(self):
        with mock.patch("builtins.input", side_effect=EOFError):
            self.assertEqual(export.interactive(Path("/tmp")), [])

    def test_blank_url_returns_no_args(self):
        with mock.patch("builtins.input", return_value="   "):
            self.assertEqual(export.interactive(Path("/tmp")), [])

    def test_keyword_narrows_courses(self):
        answers = iter(["https://www.yuketang.cn/v2/web/index", "工程数学"])
        with mock.patch("builtins.input", side_effect=lambda _prompt="": next(answers)):
            argv = export.interactive(Path("D:/out"))
        self.assertIn("--course", argv)
        self.assertIn("工程数学", argv)


if __name__ == "__main__":
    unittest.main()
