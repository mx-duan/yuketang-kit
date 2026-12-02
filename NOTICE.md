# 来源与第三方声明

## 上游项目

| 项 | 内容 |
| --- | --- |
| 项目 | [zjfklss/yuketang-courseware](https://github.com/zjfklss/yuketang-courseware) |
| 版本 | v0.5.10（`yuketang_courseware.__version__`） |
| 许可证 | MIT，见 `vendor/LICENSE` |
| 版权 | Copyright (c) 2026 zjfklss |

`vendor/yuketang_courseware/` 是该项目的包本体，**原样保留、未做任何修改**。
这样升级上游只需要替换整个目录，不会产生合并冲突。

本仓库没有附带上游的 `tests/`、`packaging/` 与图形界面依赖（PySide6 / GTK），
因为本工具只用它的命令行部分。

## 本仓库做了什么

不属于上游、由本仓库新增的部分：

| 文件 | 作用 |
| --- | --- |
| `ytk/cli.py` | 统一入口 `python -m ytk`，四个子命令 |
| `ytk/export.py` | 封装上游命令行：交互式提问、参数翻译 |
| `ytk/pull.py` | 纯接口模式：Cookie + urllib，不启动浏览器 |
| `ytk/merge.py` | 分册合并（含「讲次名自带 -数字」的防误合并） |
| `ytk/doctor.py` | 自己实现的环境自检（上游把 PySide6 标成必需，对命令行不成立） |
| `ytk/paths.py` | 把状态目录收进仓库内 `.state/`，便于绿色分发 |
| `scripts/` | Windows 启动器、便携版打包脚本 |
| `tests/` | 纯标准库单测 |

## 上游已知问题（本仓库的规避方式）

| 上游行为 | 本仓库的处理 |
| --- | --- |
| `--doctor` 要求 PySide6 | 不用它，`ytk doctor` 按真实依赖判定 |
| 只提供「起浏览器扫码」一种登录方式 | 另写 `pull` 纯接口模式 |
| 不提供分册合并 | 另写 `merge` 子命令 |
| 分册命名 `标题-1.pdf` 与讲次名 `1-7` 冲突 | 只合并 ≥2 份的组，单文件绝不改名 |

## 许可证兼容

上游为 MIT，本仓库同样以 MIT 发布，保留其版权声明，满足 MIT 的署名要求。
详见根目录 `LICENSE`。
