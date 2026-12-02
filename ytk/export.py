"""源码模式：复用上游命令行，靠独立浏览器窗口扫码登录。

与「纯接口模式」的区别只在登录态怎么进请求：
  export → 起一个独立配置的 Edge/Chrome，用 CDP 在页面里 fetch（Cookie 自动带）
  pull   → 手动复制一次 Cookie，直接 urllib
"""

from __future__ import annotations

import sys
from pathlib import Path

BANNER = """
============================================================
  雨课堂课件导出
------------------------------------------------------------
  1. 在浏览器里打开雨课堂，点开要导出的那门课
  2. 复制地址栏里整条网址
  3. 粘贴到下面，回车
============================================================
"""

# 这些开关会让上游「只列清单」而不是直接下载，构造 --all 时要避开
_DRY_RUN_FLAGS = ("--list", "--tidy", "--doctor", "--version", "-h", "--help")


def ask(prompt: str) -> str:
    """读一行输入；stdin 关闭（管道/双击失败）时返回空串而不是抛异常。"""
    try:
        return input(prompt).strip().strip('"').strip("'")
    except (EOFError, KeyboardInterrupt):
        return ""


def build_argv(
    url: str,
    out: Path | str | None = None,
    courses: tuple[str, ...] | list[str] = (),
    all_terms: bool = False,
    only_list: bool = False,
    wait: int | None = None,
    jobs: int | None = None,
    extra: tuple[str, ...] | list[str] = (),
) -> list[str]:
    """把本工具的选项翻译成上游命令行参数。"""
    args = ["--url", url]
    if out:
        args += ["--out", str(out)]
    args.append("--list" if only_list else "--all")
    if all_terms:
        args.append("--all-terms")
    for keyword in courses:
        args += ["--course", keyword]
    if wait is not None:
        args += ["--wait", str(wait)]
    if jobs is not None:
        args += ["--jobs", str(jobs)]
    args += list(extra)
    return args


def interactive(out: Path, url: str | None = None, courses: tuple[str, ...] = ()) -> list[str]:
    """没有参数时走这里：问网址、问课程关键词。返回上游参数列表。"""
    print(BANNER)
    url = url or ask("课程网址：")
    if not url:
        print("没有输入网址，退出。")
        return []

    print("\n只导出其中一门课？输入课程名里的几个字就行（比如「自动控制」）。")
    keyword = ask("课程关键词（直接回车 = 全部）：")

    print(f"\n保存到：{out}")
    print("接下来会弹出一个独立的浏览器窗口，在里面微信扫码登录即可。\n")

    if keyword:
        courses = (keyword,)
        print(f"只处理课程名含「{keyword}」的课。\n")
    return build_argv(url=url, out=out, courses=courses)


def run(args: list[str]) -> int:
    """交给上游 CLI 执行。上游按 argv 列表解析，不需要程序名。"""
    from yuketang_courseware.cli import main as upstream_main

    return upstream_main(args)
