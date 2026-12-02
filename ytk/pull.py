"""纯接口模式：不需要浏览器，拿浏览器里复制出来的 Cookie 直接打接口。

链路（与上游一致，只是把「在页面里 fetch」换成 urllib）：
  课程列表 → 课堂活动讲次 → review 拿 presentationId → ppt 拿每页 cover → 拼 PDF
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def parse_csrf(cookie: str) -> str:
    """从 Cookie 串里取出 csrftoken，用于 X-CSRFToken 请求头。"""
    for part in cookie.split(";"):
        part = part.strip()
        if part.startswith("csrftoken="):
            return urllib.parse.unquote(part[len("csrftoken=") :])
    return ""


def normalize_cookie(text: str) -> str:
    """允许用户把「cookie: xxx」整行粘进来。"""
    text = (text or "").strip()
    if text.lower().startswith("cookie:"):
        text = text[len("cookie:") :].strip()
    return text


def read_cookie(path: Path) -> str:
    if not path.exists():
        raise SystemExit(
            f"缺少 Cookie 文件：{path}\n"
            "把浏览器请求头里 cookie: 后面那一整段粘进这个文件再跑。"
        )
    cookie = normalize_cookie(path.read_text(encoding="utf-8", errors="replace"))
    if not cookie:
        raise SystemExit(f"Cookie 文件是空的：{path}")
    return cookie


class Api:
    """把浏览器里那套请求照搬过来：Cookie + 几个自定义头。"""

    def __init__(self, origin: str, cookie: str) -> None:
        self.origin = origin.rstrip("/")
        self.cookie = normalize_cookie(cookie)
        self.csrf = parse_csrf(self.cookie)

    def headers(self, classroom_id=None, university_id=None) -> dict[str, str]:
        headers = {
            "Cookie": self.cookie,
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": self.origin + "/v2/web/index",
            "xtbz": "ykt",
            "x-client": "web",
            "terminal-type": "web",
        }
        if classroom_id:
            headers["classroom-id"] = str(classroom_id)
            headers["classroom_id"] = str(classroom_id)
        if university_id:
            headers["university-id"] = str(university_id)
        if self.csrf:
            headers["X-CSRFToken"] = self.csrf
        return headers

    def get(self, path: str, classroom_id=None, university_id=None) -> dict:
        from yuketang_courseware.errors import ApiError, LoginRequired

        request = urllib.request.Request(
            self.origin + path, headers=self.headers(classroom_id, university_id)
        )
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                body = response.read().decode("utf-8", "replace")
                status = response.status
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise LoginRequired(
                    f"HTTP {exc.code}：登录态失效或没有权限，重新复制一次 Cookie"
                ) from None
            raise ApiError(f"HTTP {exc.code}") from None
        except urllib.error.URLError as exc:
            raise ApiError(f"网络错误：{exc.reason}") from None

        if status != 200:
            raise ApiError(f"HTTP {status}")
        try:
            payload = json.loads(body)
        except ValueError:
            snippet = body.strip().replace("\n", " ")[:120]
            raise LoginRequired(f"返回的不是 JSON，多半被踢回登录页了：{snippet}") from None
        if isinstance(payload, dict):
            code = payload.get("code")
            if code not in (None, 0, "0"):
                message = str(payload.get("msg") or payload.get("message") or "")
                if any(word in message for word in ("登录", "login", "未授权")):
                    raise LoginRequired(message or "登录态失效")
                raise ApiError(f"接口返回 code={code} {message}".strip())
        return payload


def pick_courses(courses, keywords, all_terms: bool):
    """按关键词与学期过滤。默认只留最新学期。"""
    from yuketang_courseware.names import term_sort_key

    if keywords:
        words = [word.lower() for word in keywords]
        courses = [
            course
            for course in courses
            if any(word in (course.course_name or "").lower() for word in words)
        ]
    if not all_terms and courses:
        # term_sort_key 是按「降序友好」设计的：数字取负后升序排，最新的在最前。
        latest = min(courses, key=lambda item: term_sort_key(item.term))
        courses = [course for course in courses if course.term == latest.term]
    return courses


def run(
    host: str,
    cookie_path: Path,
    out: Path,
    courses: tuple[str, ...] = (),
    all_terms: bool = False,
    only_list: bool = False,
    limit: int = 0,
    delay: float = 1.0,
) -> int:
    from yuketang_courseware import catalog, slides
    from yuketang_courseware.errors import ApiError, LoginRequired

    api = Api(host, read_cookie(cookie_path))
    print(f"接口：{api.origin}")

    selected = pick_courses(catalog.fetch_courses(api.get, None, None), courses, all_terms)
    if not selected:
        print("没有拿到课程。检查 Cookie 是否过期，或学校入口是不是这个域名。")
        return 1
    catalog.assign_folders(selected)

    total = 0
    for course in selected:
        catalog.load_lessons(api.get, course, include_leaves=False)
        jobs = [lesson for lesson in course.lessons if lesson.courseware_id]
        total += len(jobs)
        print(f"\n{course.course_name}（{course.term}）  可下载讲次 {len(jobs)}")
        for lesson in jobs:
            print(f"  - {lesson.title}")
        for lesson in course.lessons:
            if not lesson.courseware_id:
                print(f"  × {lesson.title}  {lesson.note}")

    if only_list:
        print(f"\n合计 {total} 讲。去掉 --list 就开始下载。")
        return 0
    if total == 0:
        print("这些课都没有可下载的幻灯片。")
        return 1

    results = []
    done = 0
    for course in selected:
        for lesson in [item for item in course.lessons if item.courseware_id]:
            if limit and done >= limit:
                break
            done += 1
            print(f"\n[{done}] {course.course_name} / {lesson.title}")
            try:
                batch = slides.download_lesson(api.get, course, lesson, out)
            except (LoginRequired, ApiError) as exc:
                print(f"  失败：{exc}")
                return 2
            for item in batch:
                extra = f"（{item.detail}）" if item.detail else ""
                print(f"  {item.status}: {item.filename}{extra}")
            results.extend(batch)
            time.sleep(max(0.0, delay))

    summary, _report = slides.format_report(results)
    print("\n" + summary)
    print(f"输出目录：{out}")
    return 0


__all__ = [
    "Api",
    "parse_csrf",
    "normalize_cookie",
    "read_cookie",
    "pick_courses",
    "run",
]
