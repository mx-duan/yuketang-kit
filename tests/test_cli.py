"""CLI 入口的行为测试：默认子命令、子命令解析。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ytk import cli  # noqa: E402


class ParserTest(unittest.TestCase):
    def test_subcommands_parse(self):
        parser = cli.build_parser()
        self.assertEqual(parser.parse_args(["pull"]).command, "pull")
        self.assertEqual(parser.parse_args(["merge"]).command, "merge")
        self.assertEqual(parser.parse_args(["doctor"]).command, "doctor")

    def test_pull_defaults(self):
        args = cli.build_parser().parse_args(["pull"])
        self.assertEqual(args.host, "https://www.yuketang.cn")
        self.assertFalse(args.all_terms)
        self.assertEqual(args.limit, 0)

    def test_export_flags(self):
        args = cli.build_parser().parse_args(
            ["export", "--url", "https://x", "--course", "工程数学", "--list"]
        )
        self.assertEqual(args.url, "https://x")
        self.assertEqual(args.course, ["工程数学"])
        self.assertTrue(args.only_list)


class DefaultCommandTest(unittest.TestCase):
    def test_bare_invocation_runs_export(self):
        """不带子命令时应该走交互式导出（双击 .cmd 的场景），读不到输入就干净退出。"""
        with mock.patch("builtins.input", side_effect=EOFError):
            self.assertEqual(cli.main([]), 0)


if __name__ == "__main__":
    unittest.main()
