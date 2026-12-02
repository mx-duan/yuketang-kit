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
    """让内置解释器认识项目根目录和 Lib\\site-packages。

    embeddable 包的 ._pth 一旦存在就进入隔离模式：sys.path 只由它决定，
    PYTHONPATH 会被忽略。所以必须把「上一级目录」（也就是包根，含 ytk/ 与 vendor/）
    显式写进去，否则 `python -m ytk` 找不到模块。
    """
    candidates = sorted(runtime.glob("python*._pth"))
    if not candidates:
        raise SystemExit("找不到 ._pth 文件，Python 版本可能不支持")
    pth = candidates[0]
    stem = pth.stem.replace("python", "").replace(".", "")
    lines = [f"python{stem}.zip", ".", "..", r"Lib\site-packages"]
    # 必须按字节写：文本模式会把 \r\n 再翻译一次，变成 \r\r\n
    pth.write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii"))
    print(f"已改 {pth.name}：{' / '.join(lines)}")


def install_pypdf(runtime: Path) -> None:
    """把 pypdf 放进内置解释器，让 merge 子命令开箱可用。

    embeddable 包里没有 pip，所以先试 pip，失败就退回复制本地 .pylibs。
    """
    target = runtime / "Lib" / "site-packages"
    target.mkdir(parents=True, exist_ok=True)
    python = runtime / "python.exe"

    try:
        subprocess.run(
            [str(python), "-m", "pip", "install", "--quiet", "--no-cache-dir",
             "--target", str(target), "pypdf"],
            check=True,
            capture_output=True,
        )
        print("已安装 pypdf（pip）")
        return
    except Exception:  # noqa: BLE001 - embeddable 通常没有 pip
        pass

    # embeddable 不带 pip：先下载 get-pip.py 引导，再装
    try:
        bootstrap = CACHE / "get-pip.py"
        if not bootstrap.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            print("下载 get-pip.py 引导 pip")
            request = urllib.request.Request(
                "https://bootstrap.pypa.io/get-pip.py", headers={"User-Agent": "ytk-build"}
            )
            with urllib.request.urlopen(request, timeout=120) as response:
                bootstrap.write_bytes(response.read())
        subprocess.run([str(python), str(bootstrap), "--quiet"], check=True, capture_output=True)
        subprocess.run(
            [str(python), "-m", "pip", "install", "--quiet", "--no-cache-dir",
             "--target", str(target), "pypdf"],
            check=True,
            capture_output=True,
        )
        print("已安装 pypdf（get-pip 引导）")
        return
    except Exception as exc:  # noqa: BLE001 - 离线构建时允许失败
        print(f"get-pip 失败：{exc}")

    local = ROOT / ".pylibs"
    if (local / "pypdf").is_dir():
        for item in local.iterdir():
            destination = target / item.name
            if item.is_dir():
                shutil.copytree(item, destination, dirs_exist_ok=True)
            else:
                shutil.copy2(item, destination)
        print("已复制本地 .pylibs 里的 pypdf")
        return

    print("跳过 pypdf（内置包没有 pip，本地也没有 .pylibs）；merge 子命令将不可用")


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

    (package / "导出课件.cmd").write_bytes(LAUNCHER.replace("\n", "\r\n").encode("ascii"))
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
