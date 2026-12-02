"""分册合并的纯逻辑测试——重点是「讲次名本身带 -数字」这个真实踩过的坑。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ytk import merge  # noqa: E402


def fake(name: str) -> Path:
    return Path("/tmp") / f"{name}.pdf"


class GroupByBaseTest(unittest.TestCase):
    def test_splits_by_trailing_index(self):
        groups = merge.group_by_base(
            [fake("第12章 一阶电路时域分析（4）-1"), fake("第12章 一阶电路时域分析（4）-2")]
        )
        self.assertEqual(len(groups["第12章 一阶电路时域分析（4）"]), 2)
        self.assertEqual([index for index, _ in groups["第12章 一阶电路时域分析（4）"]], [1, 2])

    def test_numeric_order_not_lexical(self):
        groups = merge.group_by_base([fake("课-10"), fake("课-2"), fake("课-1")])
        self.assertEqual([index for index, _ in groups["课"]], [1, 2, 10])

    def test_plain_name_is_single_group(self):
        groups = merge.group_by_base([fake("课程绪论")])
        self.assertEqual([index for index, _ in groups["课程绪论"]], [0])


class PlanTest(unittest.TestCase):
    def test_single_file_groups_are_never_renamed(self):
        """1-7、4-4 这种讲次名，单份时必须原样保留。"""
        planned = merge.plan([fake("1-7-1"), fake("1-7-2"), fake("4-4"), fake("1-7-3")])
        targets = [dest.name for _base, _parts, dest in planned]
        self.assertIn("1-7.pdf", targets)
        self.assertNotIn("4.pdf", targets)

    def test_multi_part_groups_only(self):
        planned = merge.plan([fake("4-4"), fake("5-2")])
        self.assertEqual(planned, [])

    def test_dest_name_is_base(self):
        planned = merge.plan([fake("第1章 电路基本概念（2）-1"), fake("第1章 电路基本概念（2）-2")])
        self.assertEqual(planned[0][2].name, "第1章 电路基本概念（2）.pdf")


if __name__ == "__main__":
    unittest.main()
