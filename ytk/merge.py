"""把同一讲的多个分册 PDF 按序号合并成一个。

背景：雨课堂一讲可能对应多套幻灯片，上游会把它拆成 `标题-1.pdf`、`标题-2.pdf`。
这里按尾部序号合并，并在合并前核对总页数，对不上就保留原件不动。

注意一个真实踩过的坑：有些课程的讲次名本身就叫 `1-7`、`4-4`、
`第12章 一阶电路时域分析（4）`，尾部同样带「-数字」。所以：
  * 只有同组出现 ≥2 份才合并；
  * 绝不把单个文件改名去掉后缀（否则 `4-4.pdf` 会被改成 `4.pdf`）。
"""

from __future__ import annotations

import re
from pathlib import Path

SPLIT_SUFFIX = re.compile(r"^(.*)-(\d+)$")


class MergeError(Exception):
    """可以直接显示给用户的错误。"""


def group_by_base(files: list[Path]) -> dict[str, list[tuple[int, Path]]]:
    """按「去掉尾部 -N」分组，组内按序号排序。"""
    groups: dict[str, list[tuple[int, Path]]] = {}
    for path in files:
        match = SPLIT_SUFFIX.match(path.stem)
        if match:
            base, index = match.group(1), int(match.group(2))
        else:
            base, index = path.stem, 0
        groups.setdefault(base, []).append((index, path))
    for parts in groups.values():
        parts.sort(key=lambda item: item[0])
    return groups


def plan(files: list[Path]) -> list[tuple[str, list[tuple[int, Path]], Path]]:
    """列出需要合并的组：（组名，分册，目标文件）。单册一律跳过。"""
    merges = []
    for base, parts in sorted(group_by_base(files).items()):
        if len(parts) < 2:
            continue
        dest = parts[0][1].with_name(base + ".pdf")
        merges.append((base, parts, dest))
    return merges


def _load_pypdf():
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:  # pragma: no cover - 只在没装依赖时触发
        raise MergeError("合并需要 pypdf：pip install pypdf") from None
    return PdfReader, PdfWriter


def merge_group(parts: list[tuple[int, Path]], dest: Path) -> int:
    """合并一组并删除分册，返回总页数。页数对不上就抛错且不删原件。"""
    PdfReader, PdfWriter = _load_pypdf()
    writer = PdfWriter()
    expected = 0
    for _index, path in parts:
        reader = PdfReader(str(path))
        expected += len(reader.pages)
        for page in reader.pages:
            writer.add_page(page)

    temp = dest.with_name(dest.name + ".part")
    with temp.open("wb") as handle:
        writer.write(handle)

    got = len(PdfReader(str(temp)).pages)
    if got != expected:
        temp.unlink(missing_ok=True)
        raise MergeError(f"页数对不上：合并后 {got}，应为 {expected}")

    temp.replace(dest)
    for _index, path in parts:
        path.unlink()
    return got


def run(root: Path, dry_run: bool = False) -> int:
    if not root.is_dir():
        raise SystemExit(f"不是目录：{root}")

    files = sorted(root.rglob("*.pdf"))
    print(f"目录：{root}")
    print(f"扫描到 {len(files)} 份 PDF")
    if not files:
        return 1

    merges = plan(files)
    if not merges:
        print("没有需要合并的分册。")
        return 0

    if dry_run:
        for base, parts, dest in merges:
            print(f"[计划] {len(parts)} 份 → {dest.name}")
        print(f"\n共 {len(merges)} 组（dry-run，未改动文件）")
        return 0

    done = failed = 0
    for base, parts, dest in merges:
        if dest.exists():
            print(f"跳过（目标已存在）：{dest.name}")
            failed += 1
            continue
        try:
            pages = merge_group(parts, dest)
        except MergeError as exc:
            print(f"跳过：{dest.name} —— {exc}")
            failed += 1
            continue
        print(f"已合并 {len(parts)} 份 → {dest.name}（{pages} 页）")
        done += 1

    left = sorted(root.rglob("*.pdf"))
    print(f"\n合并 {done} 组，跳过 {failed} 组；现在 {len(left)} 份")
    return 0 if failed == 0 else 2
