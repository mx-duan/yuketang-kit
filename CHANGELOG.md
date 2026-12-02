# 更新记录

## 未发布

- README 顶部增加终端示意图 `docs/demo.svg`，由 `scripts/make_demo_svg.py` 生成（纯 SVG，无外部依赖）
- 新增 `CONTRIBUTING.md`：项目定位、升级上游的步骤、四条不能破的约束
- 新增 `tests/test_paths.py`、`tests/test_cli.py`
- `python -m ytk` 不带子命令时默认走交互式导出（双击 `.cmd` 即此场景）
- 修复便携打包的三个问题：`._pth` 漏了项目根目录导致 `-m ytk` 找不到包；
  embeddable 没有 pip 导致装不上 pypdf；文本模式写文件把 CRLF 变成 `\r\r\n`

## v0.1.0（2026-12-02）

首个可分发版本。相对「直接用上游脚本」的变化：

### 新增

- **统一入口** `python -m ytk {export,pull,merge,doctor}`
- **纯接口模式** `pull`：Cookie + urllib，不启动浏览器（受限环境/远程桌面可用）
- **分册合并** `merge`：按尾部序号合并，合并前核对页数，对不上保留原件
- **环境自检** `doctor`：按真实依赖判定，不再把 PySide6 当成必需
- **便携打包** `scripts/build_portable.py`：自动下载 embeddable Python 拼成解压即用的目录
- **测试** 27 项纯标准库单测；Windows CI 跑 3.9 / 3.11 / 3.13

### 修复

- 学期过滤用 `max()` 会挑到**最旧**的学期（`term_sort_key` 是给升序设计的），改为 `min()`
- 分册合并会把讲次名 `4-4.pdf` 误改成 `4.pdf`（`1-7`、`4-4` 这类名字尾部同样带 `-数字`），
  改为「只有 ≥2 份才合并、单文件绝不改名」
- `.cmd` 用 LF 换行时 cmd 报 `'1"'`/`'rlevel'`/`'3.9'` 一串错，改为强制 CRLF + 纯 ASCII，
  并由 `.gitattributes` 锁定

### 变更

- 上游源码从 `src/yuketang-courseware-main/` 移到 `vendor/yuketang_courseware/`，原样保留并记录版本
- 运行期状态统一收进仓库内 `.state/`，可整目录搬走
- 默认输出目录改为「当前目录下的 `雨课堂课件`」

### 文档

- README、NOTICE（上游出处）、`docs/原理与排错.md`（六个坑的成因与修法）、`docs/上传指南.md`
