#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 README 里那张终端示意图（纯 SVG，GitHub 可直接渲染）。

不依赖任何绘图库：按字符宽度估算排版，等宽字体 + 深色主题，模仿终端窗口。
内容取自真实运行输出（doctor + export 各一段）。

用法：python scripts/make_demo_svg.py
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "demo.svg"

FONT_SIZE = 13
LINE_HEIGHT = 20
PAD_X = 18
PAD_TOP = 54
RADIUS = 10

BAR = "#161b22"
BG = "#0d1117"
FG = "#c9d1d9"
DIM = "#8b949e"
GREEN = "#3fb950"
PROMPT = "#7ee787"
YELLOW = "#d29922"

# (文本, 颜色) —— 空字符串表示空行
LINES: list[tuple[str, str]] = [
    ("$ python -m ytk doctor", PROMPT),
    ("雨课堂课件导出 0.1.0", FG),
    ("仓库：D:\\tools\\yuketang-kit", DIM),
    ("", FG),
    ("  ✓ Python     3.13.17（需要 3.10+）", FG),
    ("  ✓ vendor 目录  D:\\tools\\yuketang-kit\\vendor", FG),
    ("  ✓ 上游模块       yuketang_courseware 0.5.10", FG),
    ("  ✓ 状态目录       D:\\tools\\yuketang-kit\\.state\\data", FG),
    ("  ✓ 浏览器        Edge  msedge.exe", FG),
    ("  ✓ pypdf      已装，可用 merge", FG),
    ("", FG),
    ("必需项全部通过。", GREEN),
    ("", FG),
    ("$ python -m ytk export --url ... --course 工程数学", PROMPT),
    ("工程数学HC（1）（202502）  可下载讲次 16", FG),
    ("[1/16] 工程数学HC（1） / 第六章 数值积分与数值微分", FG),
    ("    已下载：第六章 数值积分与数值微分-1.pdf（70 页）", DIM),
    ("    已下载：第六章 数值积分与数值微分-2.pdf（72 页）", DIM),
    ("...", DIM),
    ("已下载 16，已有跳过 0，无幻灯片 0，失败 0", GREEN),
]


def char_width(text: str) -> int:
    """等宽字体下逐字估宽：CJK 近似 1.0em，ASCII 近似 0.6em。"""
    total = 0.0
    for ch in text:
        total += 1.0 if ord(ch) > 0x2E80 else 0.6
    return int(total * FONT_SIZE)


def build() -> str:
    width = max(char_width(text) for text, _ in LINES) + PAD_X * 2 + 10
    height = PAD_TOP + len(LINES) * LINE_HEIGHT + 18

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" '
        f'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, \'Liberation Mono\', monospace">',
        f'<rect width="{width}" height="{height}" rx="{RADIUS}" fill="{BG}"/>',
        f'<path d="M0 {RADIUS}a{RADIUS} {RADIUS} 0 0 1 {RADIUS} -{RADIUS}h{width - 2 * RADIUS}'
        f'a{RADIUS} {RADIUS} 0 0 1 {RADIUS} {RADIUS}v24H0z" fill="{BAR}"/>',
    ]

    for index, color in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        parts.append(f'<circle cx="{20 + index * 20}" cy="18" r="6" fill="{color}"/>')

    parts.append(
        f'<text x="{width / 2:.0f}" y="22" font-size="11" fill="{DIM}" '
        f'text-anchor="middle">yuketang-kit — PowerShell</text>'
    )

    y = PAD_TOP
    for text, color in LINES:
        if text:
            parts.append(
                f'<text x="{PAD_X}" y="{y}" font-size="{FONT_SIZE}" fill="{color}" '
                f'xml:space="preserve">{escape(text)}</text>'
            )
        y += LINE_HEIGHT

    parts.append("</svg>")
    return "\n".join(parts)


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    svg = build()
    OUT.write_text(svg, encoding="utf-8")
    print(f"已生成 {OUT}（{len(svg)} 字节）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
