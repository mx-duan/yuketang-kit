# 参与改动

这个仓库是 [zjfklss/yuketang-courseware](https://github.com/zjfklss/yuketang-courseware) 的包装层，不是 fork。
理解这一点能省掉很多困惑。

## 项目定位

| 目录 | 归属 | 能不能改 |
| --- | --- | --- |
| `vendor/yuketang_courseware/` | 上游，**原样保留** | 不要改。要升级就整个换掉 |
| `ytk/` | 本仓库 | 随便改 |
| `tests/`、`docs/`、`scripts/` | 本仓库 | 随便改 |

**为什么不改 vendor**：改了就跟上游产生分叉，以后升级要手工合并冲突。
上游的问题一律在 `ytk/` 里绕开（例如 `--doctor` 把 PySide6 标成必需，我们就自己写 `ytk/doctor.py`）。

## 升级上游

```powershell
# 1. 下载新版本源码（或 git clone 上游）
# 2. 用新包整体替换 vendor/yuketang_courseware/
git rm -r vendor/yuketang_courseware
# 3. 把新包拷进来，更新 ytk/__init__.py 里的 UPSTREAM_VERSION
# 4. 更新 NOTICE.md 的版本号
python -m unittest discover -s tests -v
python -m ytk doctor
```

## 开发

```powershell
python -m ytk --help
python -m unittest discover -s tests -v
python -m ytk doctor
```

风格：4 空格缩进、单行 110 列、`from __future__ import annotations`（兼容 3.9）。
配置在 `pyproject.toml` 的 `[tool.ruff]`，装了 ruff 就 `ruff check .`。

## 几条不能破的约束

这些是踩过坑之后定下来的，改代码时别退回去：

1. **分册合并只能合并 ≥2 份的组**。讲次名本身可能是 `1-7`、`4-4`、`第12章…（4）`，
   把单个文件改名会得到 `4.pdf` 这种错误结果。见 `ytk/merge.py` 与 `tests/test_merge.py`。
2. **`.cmd` 必须是 CRLF + 纯 ASCII**。LF 会让 cmd 把 `if (...)` 块拆散，报 `'1"'`、`'rlevel'`；
   非 ASCII 在 GBK 控制台下会被吞字节。`.gitattributes` 已经锁死，CI 也会检查。
3. **运行期状态只能写 `.state/`**。那里有浏览器配置和登录 Cookie，已在 `.gitignore` 里。
   任何往用户目录写配置的改动都不接受。
4. **不碰登录凭据**。登录要么本人扫码（`export`），要么本人提供 Cookie（`pull`），
   不实现任何"记住密码"或"复用系统浏览器 Cookie"的功能。

## 提交

```powershell
git add -A
git commit -m "fix: 一句话说清改了什么"
git push
```

提交前确认：

- [ ] `python -m unittest discover -s tests -v` 全绿
- [ ] `git status` 里没有 `.state/`、`cookie.txt`、`*.pdf`
- [ ] 新增的行为有对应测试
