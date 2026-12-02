"""路径、控制台与本地状态目录。

上游项目用 XDG_DATA_HOME / XDG_CACHE_HOME 决定配置与浏览器配置放在哪。
这里统一收到仓库根下的 .state/，既方便整个文件夹搬走，也不会污染用户目录。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".state"


def configure_console() -> None:
    """Windows 控制台默认 GBK，中文与 ✓ 会乱码或直接抛 UnicodeEncodeError。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def configure_state() -> Path:
    """把上游的配置/缓存指到 .state 下，并返回该目录。"""
    os.environ.setdefault("XDG_DATA_HOME", str(STATE / "data"))
    os.environ.setdefault("XDG_CACHE_HOME", str(STATE / "cache"))
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    return STATE


def default_output() -> Path:
    """默认输出目录：当前工作目录下的「雨课堂课件」。"""
    return Path.cwd() / "雨课堂课件"


def state_ready() -> tuple[bool, str]:
    """确认状态目录可写，返回（是否可用，说明）。"""
    target = STATE / "data"
    try:
        target.mkdir(parents=True, exist_ok=True)
        probe = target / ".write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        return False, f"{target} 不可写：{exc}"
    return True, str(target)
