"""雨课堂课件导出工具（独立发行版）。

本包只做「包装与整合」：真正的抓取与 PDF 合成来自 vendor/ 里的上游项目
zjfklss/yuketang-courseware（MIT），版权归其作者所有。
"""

from __future__ import annotations

import sys
from pathlib import Path

__version__ = "0.1.0"
UPSTREAM_VERSION = "0.5.10"

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor"

# 上游包不做 pip 安装，直接把 vendor 挂到 sys.path 上。
if VENDOR.is_dir() and str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))

__all__ = ["__version__", "UPSTREAM_VERSION", "ROOT", "VENDOR"]
