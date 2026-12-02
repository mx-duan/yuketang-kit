"""环境自检。

上游自带的 --doctor 把 PySide6 标成「必需」，但那只影响图形界面；
本工具只用命令行，所以这里重新写一份，判定标准与实际依赖一致。
"""

from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path

from . import ROOT, UPSTREAM_VERSION, VENDOR, __version__, paths

BROWSER_CANDIDATES = {
    "Edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
    "Chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
}


def find_browser() -> tuple[str, str] | None:
    """返回（名字，路径）；找不到返回 None。"""
    for name, candidates in BROWSER_CANDIDATES.items():
        for candidate in candidates:
            if Path(candidate).is_file():
                return name, candidate
        found = shutil.which(name.lower())
        if found:
            return name, found
    return None


def check() -> list[tuple[bool, str, str]]:
    """返回（是否通过，项目，说明）。"""
    rows: list[tuple[bool, str, str]] = []

    version = ".".join(str(part) for part in sys.version_info[:3])
    rows.append((sys.version_info >= (3, 10), "Python", f"{version}（需要 3.10+）"))

    rows.append((VENDOR.is_dir(), "vendor 目录", str(VENDOR)))
    try:
        import yuketang_courseware as upstream  # noqa: F401

        rows.append((True, "上游模块", f"yuketang_courseware {UPSTREAM_VERSION}"))
    except Exception as exc:  # noqa: BLE001 - 自检要吞掉任何导入错误
        rows.append((False, "上游模块", f"导入失败：{exc}"))

    ok, detail = paths.state_ready()
    rows.append((ok, "状态目录", detail))

    browser = find_browser()
    rows.append(
        (browser is not None, "浏览器", browser[1] if browser else "没找到 Edge / Chrome（纯接口模式仍可用）")
    )

    has_pypdf = importlib.util.find_spec("pypdf") is not None
    rows.append((True, "pypdf", "已装，可用 merge" if has_pypdf else "未装，merge 不可用（pip install pypdf）"))

    return rows


def run() -> int:
    print(f"雨课堂课件导出 {__version__}")
    print(f"仓库：{ROOT}\n")
    rows = check()
    for ok, name, detail in rows:
        mark = "✓" if ok else "×"
        print(f"  {mark} {name:<10} {detail}")

    bad = [row for row in rows[:4] if not row[0]]
    print()
    if bad:
        print(f"{len(bad)} 项必需检查未通过。")
        return 1
    print("必需项全部通过。")
    return 0
