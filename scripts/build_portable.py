#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打包便携版：下载 Python embeddable 包，把本项目拼成「解压即用」的目录。

产物结构：
    dist/yuketang-kit-portable/
        导出课件.cmd          ← 双击这个（优先用内置 runtime）
        ytk/ vendor/ scripts/ README.md LICENSE NOTICE.md
        runtime/              ← 内置 Python + pypdf

用法：
    python scripts/build_portable.py
    python scripts/build_portable.py --python 3.13.17 --out dist
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".state" / "downloads"
DEFAULT_PYTHON = "3.13.17"
MIRRORS = [
    "https://www.python.org/ftp/python/{v}/python-{v}-embed-amd64.zip",
    "https://mirrors.huaweicloud.com/python/{v}/python-{v}-embed-amd64.zip",
]

LAUNCHER = r"""@echo off
chcp 65001 >nul 2>&1
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
set "PYTHONPATH=%~dp0"
if exist "%~dp0runtime\python.exe" goto bundled
where python >nul 2>&1
if errorlevel 1 goto nopython
python -m ytk %*
goto done
:bundled
"%~dp0runtime\python.exe" -m ytk %*
goto done
:nopython
echo.
echo   Python not found. Re-extract the whole zip, do not copy only the .cmd.
echo.
:done
pause
"""


def download(version: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    target = CACHE / f"python-{version}-embed-amd64.zip"
    if target.exists() and target.stat().st_size > 5_000_000:
        print(f"复用缓存：{target}")
        return target

    for template in MIRRORS:
        url = template.format(v=version)
        try:
            print(f"下载 {url}")
            request = urllib.request.Request(url, headers={"User-Agent": "ytk-build"})
            with urllib.request.urlopen(request, timeout=180) as response:
                data = response.read()
            if len(data) < 5_000_000:
                print("  文件太小，换个源")
                continue
            target.write_bytes(data)
            print(f"  完成 {len(data) / 1024 / 1024:.1f} MB")
            return target
        except Exception as exc:  # noqa: BLE001 - 换源重试
            print(f"  失败：{exc}")
    raise SystemExit("所有镜像都下载失败，请手动下载 embeddable 包放到 " + str(CACHE))


def patch_pth(runtime: Path) -> None:
    """让内置解释器认识 Lib\\site-packages（embeddable 默认是隔离的）。"""
    candidates = sorted(runtime.glob("python*._pth"))
    if not candidates:
        raise SystemExit("找不到 ._pth 文件，Python 版本可能不支持")
    pth = candidates[0]
    lines = ["python" + pth.stem.split("python")[-1].replace(".", "") + ".zip", ".", r"Lib\site-packages"]
    pth.write_text("\r\n".join(lines) + "\r\n", encoding="ascii")
    print(f"已改 {pth.name}")


def install_pypdf(runtime: Path) -> None:
    """把 pypdf 装进内置解释器，让 merge 子命令开箱可用。"""
    target = runtime / "Lib" / "site-packages"
    target.mkdir(parents=True, exist_ok=True)
    python = runtime / "python.exe"
    try:
        subprocess.run(
            [str(python), "-m", "pip", "install", "--quiet", "--no-cache-dir",
             "--target", str(target), "pypdf"],
            check=True,
        )
        print("已安装 pypdf")
    except Exception as exc:  # noqa: BLE001 - embeddable 可能没有 pip
        print(f"跳过 pypdf（{exc}）；merge 子命令将不可用，可手动放到 runtime\\Lib\\site-packages")


def build(version: str, out: Path) -> Path:
    package = out / "yuketang-kit-portable"
    if package.exists():
        shutil.rmtree(package)
    package.mkdir(parents=True)

    archive = download(version)
    runtime = package / "runtime"
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(runtime)
    patch_pth(runtime)

    for name in ("ytk", "vendor", "scripts"):
        shutil.copytree(ROOT / name, package / name,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in ("README.md", "LICENSE", "NOTICE.md"):
        shutil.copy2(ROOT / name, package / name)

    (package / "导出课件.cmd").write_text(LAUNCHER.replace("\n", "\r\n"), encoding="ascii")
    install_pypdf(runtime)
    return package


def main() -> int:
    parser = argparse.ArgumentParser(description="构建便携版（内置 Python）")
    parser.add_argument("--python", default=DEFAULT_PYTHON, help="embeddable 版本号")
    parser.add_argument("--out", default=str(ROOT / "dist"), help="输出目录")
    args = parser.parse_args()

    package = build(args.python, Path(args.out).expanduser())
    size = sum(item.stat().st_size for item in package.rglob("*") if item.is_file())
    print(f"\n完成：{package}")
    print(f"约 {size / 1024 / 1024:.1f} MB（压缩后会更小）")
    print("打包成 zip 后即可分发；同学解压双击 导出课件.cmd。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
