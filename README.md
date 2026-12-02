# 雨课堂课件导出（yuketang-kit）

[![tests](https://github.com/mx-duan/yuketang-kit/actions/workflows/tests.yml/badge.svg)](https://github.com/mx-duan/yuketang-kit/actions/workflows/tests.yml)
[![MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

把雨课堂网页端「课上放过的幻灯片」导出成按讲分好的 PDF，方便离线复习。

> 这是 [zjfklss/yuketang-courseware](https://github.com/zjfklss/yuketang-courseware)（MIT）的**包装与整合**：
> 抓取与 PDF 合成都来自上游，本仓库做的是统一入口、纯接口模式、分册合并、便携打包与文档。
> 上游版权归其作者所有，详见 [NOTICE.md](NOTICE.md)。

![运行示例](docs/demo.svg)

## 它解决什么问题

| 痛点 | 常见做法 | 为什么不够 |
| --- | --- | --- |
| 老师不把课件传到「资料」区，但课上放过 | 上课记笔记 / 手机拍屏 | 拍屏受投影、手抖、反光影响；一学期几百张，找「第 7 章那张」要十分钟 |
| 平台只给在线翻页 | 在网页里一页页看 | 复习时不能连续翻、不能标注、断网就看不了 |
| 想存成 PDF | 浏览器「打印 → 另存为 PDF」 | 常只打当前页或把播放器界面打进去；重栅格化到屏幕分辨率，放大发虚 |
| 想要 pptx | 问老师要 | 服务端只有渲染后的图片，任何工具都变不出来 |

导出的 PDF 是**图片版**：画质等于平台原图（JPEG 字节直嵌，不重编码），但没有文字层，不能搜索、不能复制。

## 两种模式

| | `export`（源码模式） | `pull`（纯接口模式） |
| --- | --- | --- |
| 登录方式 | 弹出的独立浏览器窗口里扫码 | 手动复制一次 Cookie |
| 需要浏览器 | 是 | **否** |
| 适合 | 自己电脑，日常使用 | 服务器、远程桌面、不想被窗口打断 |
| 命令 | `python -m ytk export` | `python -m ytk pull` |

两者走的是同一套接口，区别只在「登录态怎么进请求」。

## 快速开始

需要 Python 3.10+（不需要装任何第三方包；只有 `merge` 需要 `pypdf`）。

```bash
git clone https://github.com/mx-duan/yuketang-kit.git
cd yuketang-kit
python -m ytk doctor          # 先自检：Python、vendor、浏览器、状态目录
```

### 源码模式

```bash
python -m ytk export
```

按提示粘贴课程网址（浏览器里点开一门课，复制地址栏整条网址），
随后会弹出一个**独立配置**的浏览器窗口——在里面微信扫码，程序会自动往下跑。

也可以直接带参数：

```bash
python -m ytk export --url "https://www.yuketang.cn/v2/web/index" --course 工程数学
python -m ytk export --url "..." --list          # 只看有哪些课、哪些讲
python -m ytk export --url "..." --all-terms     # 连往年学期一起
```

Windows 上还可以双击 `scripts\导出课件.cmd`，它会走同一套交互。

### 纯接口模式

1. 浏览器登录雨课堂 → `F12` → Network → `F5`
2. 点任意一条 `yuketang.cn` 请求 → Headers → Request Headers
3. 复制 `cookie:` 后面整段，存成仓库根目录的 `cookie.txt`（一行，不加引号）
4. 跑：

```bash
python -m ytk pull --list          # 先看清单
python -m ytk pull                 # 全下
python -m ytk pull --course 工程数学
```

> `cookie.txt` 已在 `.gitignore` 里。它等价于临时通行证，用完点一下「退出登录」即失效。

## 跑起来是什么样

```text
$ python -m ytk doctor
雨课堂课件导出 0.1.0
仓库：D:\tools\yuketang-kit

  ✓ Python     3.13.17（需要 3.10+）
  ✓ vendor 目录  D:\tools\yuketang-kit\vendor
  ✓ 上游模块       yuketang_courseware 0.5.10
  ✓ 状态目录       D:\tools\yuketang-kit\.state\data
  ✓ 浏览器        C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe
  ✓ pypdf      已装，可用 merge

必需项全部通过。

$ python -m ytk export --url "https://www.yuketang.cn/v2/web/index" --course 工程数学
工程数学HC（1）（202502）  可下载讲次 16
  ✓ 第六章 数值积分与数值微分
  ✓ 5.2  相似对角化
  ...

[1/16] 工程数学HC（1） / 第六章 数值积分与数值微分
    已下载：第六章 数值积分与数值微分-1.pdf（70 页）
    已下载：第六章 数值积分与数值微分-2.pdf（72 页）
...
已下载 16，已有跳过 0，无幻灯片 0，失败 0
```

## 输出结构

```
雨课堂课件\
└── 工程数学HC（1）\
    └── 课件\
        ├── 1-7.pdf
        ├── 2-2.pdf
        └── 第12章 一阶电路时域分析（4）.pdf
```

- 一讲有多套幻灯片时，上游会拆成 `标题-1.pdf`、`标题-2.pdf`
- 已存在的文件会跳过；某一页失败只少这一页，结果里写明缺第几页

## 合并分册

```bash
pip install pypdf
python -m ytk merge "雨课堂课件/工程数学HC（1）" --dry-run   # 先看计划
python -m ytk merge "雨课堂课件/工程数学HC（1）"
```

合并按尾部序号拼（`-2` 不会排到 `-10` 后面），合并前核对总页数，对不上就保留原件不动。

> **一个真实踩过的坑**：有些讲次名本身就带 `-数字`（`1-7`、`4-4`、`第12章…（4）`）。
> 所以只有同组 ≥2 份才合并，单个文件绝不改名——否则 `4-4.pdf` 会被误改成 `4.pdf`。

## 便携版

```bash
python scripts/build_portable.py --out dist
```

脚本会下载 Python embeddable 包、拼上本项目、生成 `dist/yuketang-kit-portable/`，
压缩后同学解压双击即可，不需要安装 Python。详见脚本内注释。

## 命令行参考

```
python -m ytk --help
python -m ytk export --help
python -m ytk pull --help
python -m ytk merge --help
```

`export` 里 `--` 之后的参数会原样交给上游，例如上游的 `--tidy`、`--source leaf`：

```bash
python -m ytk export --url "..." -- --tidy --dry-run
```

## 目录结构

```
ytk/          本仓库的代码：统一 CLI、纯接口实现、分册合并、自检
vendor/       上游 yuketang_courseware
scripts/      Windows 启动器、便携版打包、示意图生成
tests/        纯标准库单测
docs/         原理与排错、手动上传指南
```

## 原理

雨课堂把每页幻灯片当图片发：`课程 → 课堂活动 → 讲次 → 演示文稿 → 每页 cover 图`。
把每页原图按页号取回来，按 `/DCTDecode` 直接塞进 PDF，就是一份无损讲义。

更细的接口链、踩坑和解法见 [docs/原理与排错.md](docs/原理与排错.md)。

## 已知限制

- **拿不到 pptx**：平台侧只有渲染后的位图，源文件在老师机器上。
- **PDF 不能搜索**：图片版，要可检索得先 OCR。
- **只能导自己已加入的课**：不做任何越权。
- **「无幻灯片」的课导不出来**：课堂活动与课件区都没有幻灯片时，工具会如实报告 0 讲。
- **学校入口域名不同**：长江雨课堂是 `changjiang.yuketang.cn`，不是 `www`；`pull` 模式用 `--host` 指定。

## 合规

- 只用于导出**你自己已加入**课程的课件，供个人复习。
- 课件版权归授课教师与平台，**不要二次传播、不要商用**。
- 本工具不破解、不绕过任何登录或权限校验，登录永远走本人扫码或本人 Cookie。

## 许可证

MIT。上游部分版权归 zjfklss，详见 [LICENSE](LICENSE) 与 [NOTICE.md](NOTICE.md)。
