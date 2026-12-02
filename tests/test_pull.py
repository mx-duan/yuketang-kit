"""纯接口模式的解析逻辑：Cookie、CSRF、请求头、学期过滤。不联网。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ytk  # noqa: E402,F401 - 触发 vendor 路径注入
from ytk import pull  # noqa: E402
from yuketang_courseware.catalog import CourseItem  # noqa: E402


class CookieTest(unittest.TestCase):
    def test_parse_csrf(self):
        self.assertEqual(pull.parse_csrf("a=1; csrftoken=abc%2F123; b=2"), "abc/123")

    def test_parse_csrf_missing(self):
        self.assertEqual(pull.parse_csrf("sessionid=deadbeef; uv_id=1"), "")

    def test_normalize_strips_prefix(self):
        self.assertEqual(pull.normalize_cookie("cookie: sessionid=x; a=b"), "sessionid=x; a=b")
        self.assertEqual(pull.normalize_cookie("  SessionID=x "), "SessionID=x")


class HeaderTest(unittest.TestCase):
    def test_required_custom_headers(self):
        api = pull.Api("https://www.yuketang.cn/", "csrftoken=tok; sessionid=s")
        headers = api.headers("123", "45")
        self.assertEqual(api.origin, "https://www.yuketang.cn")
        self.assertEqual(headers["xtbz"], "ykt")
        self.assertEqual(headers["x-client"], "web")
        self.assertEqual(headers["classroom-id"], "123")
        self.assertEqual(headers["classroom_id"], "123")
        self.assertEqual(headers["university-id"], "45")
        self.assertEqual(headers["X-CSRFToken"], "tok")

    def test_no_csrf_means_no_header(self):
        api = pull.Api("https://x.cn", "sessionid=s")
        self.assertNotIn("X-CSRFToken", api.headers())


def course(name: str, term: str) -> CourseItem:
    return CourseItem(
        classroom_id=name + term,
        term=term,
        course_name=name,
        class_name="",
        university_id=None,
    )


class PickCoursesTest(unittest.TestCase):
    def setUp(self):
        self.courses = [course("工程数学HC（1）", "202502"), course("电路基础I", "202601")]

    def test_keyword_filters(self):
        picked = pull.pick_courses(self.courses, ["工程数学"], all_terms=False)
        self.assertEqual([item.course_name for item in picked], ["工程数学HC（1）"])

    def test_default_keeps_latest_term(self):
        picked = pull.pick_courses(self.courses, [], all_terms=False)
        self.assertEqual([item.course_name for item in picked], ["电路基础I"])

    def test_all_terms_keeps_everything(self):
        picked = pull.pick_courses(self.courses, [], all_terms=True)
        self.assertEqual(len(picked), 2)


if __name__ == "__main__":
    unittest.main()
