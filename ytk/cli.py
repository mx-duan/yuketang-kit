"""命令行入口：python -m ytk <export|pull|merge|doctor>"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import ROOT, UPSTREAM_VERSION, __version__

EPILOG = """
例子：
  python -m ytk export                      交互式导出（会弹浏览器扫码）
  python -m ytk export --url <网址> --course 工程数学
  python -m ytk pull --list                 纯接口：先看有哪些课
  python -m ytk merge "雨课堂课件/工程数学HC（1）"
  python -m ytk doctor                      环境自检

两种模式的区别：
  export  起一个独立配置的浏览器，在页面里发请求，登录靠扫码（不用碰 Cookie）
  pull    手动复制一次 Cookie，完全不启动浏览器（适合服务器/远程环境）

只导出你自己已加入课程的课件；课件版权归授课教师与平台，请勿二次传播。
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ytk",
        description="雨课堂课件导出：把课上放过的幻灯片导成按讲分好的 PDF",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", action="version", version=f"ytk {__version__}（上游 {UPSTREAM_VERSION}）"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    export = sub.add_parser("export", help="源码模式：起浏览器扫码登录后导出")
    export.add_argument("--url", help="课程页网址；不给就进入交互式提问")
    export.add_argument("--out", help="保存目录，默认 ./雨课堂课件")
    export.add_argument("--course", action="append", default=[], help="课程名关键词，可重复")
    export.add_argument("--all-terms", action="store_true", help="连往年学期一起")
    export.add_argument("--list", action="store_true", dest="only_list", help="只列清单不下载")
    export.add_argument("--wait", type=int, help="等待登录的秒数，默认 300")
    export.add_argument("--jobs", type=int, help="同时下载几讲，默认 1")
    export.add_argument(
        "extra",
        nargs=argparse.REMAINDER,
        help="`--` 之后的参数原样交给上游（如 -- --tidy / --source leaf）",
    )

    pull = sub.add_parser("pull", help="纯接口模式：用 Cookie 直接打接口，不开浏览器")
    pull.add_argument(
        "--cookie-file",
        default=str(ROOT / "cookie.txt"),
        help="Cookie 文本文件，默认仓库根目录的 cookie.txt",
    )
    pull.add_argument("--host", default="https://www.yuketang.cn", help="学校入口域名")
    pull.add_argument("--out", help="保存目录，默认 ./雨课堂课件")
    pull.add_argument("--course", action="append", default=[], help="课程名关键词，可重复")
    pull.add_argument("--all-terms", action="store_true", help="连往年学期一起")
    pull.add_argument("--list", action="store_true", dest="only_list", help="只列清单不下载")
    pull.add_argument("--limit", type=int, default=0, help="只下前 N 讲（调试用）")
    pull.add_argument("--delay", type=float, default=1.0, help="每讲之间停几秒")

    merge = sub.add_parser("merge", help="把同一讲的 -1/-2 分册合并成一个 PDF")
    merge.add_argument("dir", nargs="?", help="要处理的目录，默认当前目录")
    merge.add_argument("--dry-run", action="store_true", help="只打印计划")

    sub.add_parser("doctor", help="环境自检")
    return parser


def _clean_extra(extra: list[str]) -> list[str]:
    """argparse 的 REMAINDER 会把分隔符 `--` 一起留下，这里去掉。"""
    if extra and extra[0] == "--":
        return extra[1:]
    return extra


def main(argv: list[str] | None = None) -> int:
    from . import paths

    paths.configure_console()
    paths.configure_state()

    argv = list(sys.argv[1:] if argv is None else argv)
    # 不带子命令时默认走交互式导出：双击 .cmd 就是这个场景
    if not argv:
        argv = ["export"]

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "export":
        from . import export

        extra = _clean_extra(args.extra)
        out = Path(args.out).expanduser() if args.out else paths.default_output()
        if args.url or extra:
            argv_upstream = export.build_argv(
                url=args.url or "",
                out=out,
                courses=tuple(args.course),
                all_terms=args.all_terms,
                only_list=args.only_list,
                wait=args.wait,
                jobs=args.jobs,
                extra=extra,
            )
            if not args.url:
                print("缺少 --url。", file=sys.stderr)
                return 2
        else:
            argv_upstream = export.interactive(out)
            if not argv_upstream:
                return 0
        return export.run(argv_upstream)

    if args.command == "pull":
        from . import pull as puller

        out = Path(args.out).expanduser() if args.out else paths.default_output()
        return puller.run(
            host=args.host,
            cookie_path=Path(args.cookie_file).expanduser(),
            out=out,
            courses=tuple(args.course),
            all_terms=args.all_terms,
            only_list=args.only_list,
            limit=args.limit,
            delay=args.delay,
        )

    if args.command == "merge":
        from . import merge

        root = Path(args.dir).expanduser() if args.dir else Path.cwd()
        return merge.run(root, dry_run=args.dry_run)

    from . import doctor

    return doctor.run()


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
