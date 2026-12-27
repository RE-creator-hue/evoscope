# EvoScope

用 Python 抽象语法树比较多个发布版本的函数复杂度。输入是一组本地包目录或保存的函数快照，输出包含交互式离线网页和六份 CSV。核心功能只用 Python 3.10 及以上版本的标准库。实测环境为 Windows 和 CPython 3.12.16。

## 先看一个变化

解压后直接打开 [离线看板](results/index.html)，无需安装或启动服务器。选择 Flask 2.0.3，搜索 `send_file`，点开同名函数。它从上个采样版本的 31 分变为 1 分。对照 helpers.py 第 612 行可以看到，调用转向了 Werkzeug。另一个函数 `Blueprint.register` 从 6 分升至 23 分。高复杂度函数总数只减少了一个，单看总数会错过这些变化。

## 运行

命令均在解压后的 EvoScope 根目录中执行。Windows 可双击 `demo.cmd` 做离线演示，它会执行测试、重新计算统计、核对六份 CSV，再打开网页。如果没有可用的 Python，它会打开现有看板。PowerShell 中可将下列命令开头的 `python` 替换为 `.\run.cmd`，macOS 和 Linux 可使用 `python3`。

### 离线复核

```sh
python -m unittest discover -s tests -v
python -m evoscope replay --out build/replay
python tools/verify.py build/replay
python -m evoscope replay --threshold 12 --out build/t12
```

`replay` 从 results/snapshots.json 读取函数记录，重新计算配对和报表，不会重读上游源码。可用 `--input` 选择自己上次生成的 snapshots.json。每次都可指定正整数阈值，默认 10。只用默认阈值的完整样本和基准核对。

### 从源码重新分析

```sh
python tools/fetch.py
python -m evoscope study --out build/study
python tools/verify.py build/study
```

首次抓取需要联网，脚本根据 [sources.json](sources.json) 中固定的 PyPI 源码归档及 SHA-256 恢复 10 个包目录。加 `--check-index` 可额外请求 [PyPI 版本元数据](https://docs.pypi.org/api/json/) 核对清单。已有归档可运行 `python tools/fetch.py --offline` 重新校验。缓存放在 .cache/，不进入仓库。缓存有本地改动时会报错，请先备份并移开对应目录。

`study` 对准备好的包目录做严格扫描，不自行下载或验证归档。请先运行 fetch。只扫描包内 .py，包含 Flask 提供的 testing.py，排除包外测试、示例与打包脚本。代码由 ast.parse 解析，不执行目标项目，也无需安装旧版依赖。两条流程生成相同结构的结果。比较器逐字段核对 CSV，跳过随 Python 版本变化的 body_hash 指纹文本。建议在同一解释器下完成两次扫描。

### 扫描自己的项目

```sh
python -m evoscope scan --project EvoScope current=evoscope --out build/self
python -m evoscope scan --project Demo v1=old v2=new --out build/demo
```

第一条可直接运行。第二条需要把 old 和 new 替换成真实包目录，以命令行给出的顺序比较。路径中有空格时把整个 `v1=路径` 用双引号括起。本地扫描跳过 .git、.venv、venv、__pycache__、.tox、node_modules 和符号链接文件。默认将单文件错误写入 errors.csv，使用 `--strict` 可在快照有错误时终止。建议传入相同层级的包目录，避免因前缀不同而失配。请选择新的输出目录，同名报表会被覆盖。

## 代码导航

| 路径 | 作用 |
|---|---|
| evoscope/metrics.py | 遍历函数体，记录判定点、跨度、参数、文档字符串和指纹 |
| evoscope/analysis.py | 扫描目录、汇总分布、比较相邻版本、计算不同阈值下的占比 |
| evoscope/__main__.py | 命令行、CSV 与 JSON 输出 |
| evoscope/dashboard.py | 本地网页、版本趋势、搜索、排序及分项展开 |
| tools/fetch.py 与 tools/verify.py | 校验源码归档与对照基准结果 |
| tests/ | 38 项单元、集成和回归检查 |
| .github/workflows/tests.yml | 在启用 GitHub Actions 的仓库中配置 Python 3.10、3.12 测试任务 |

## 输出与口径

| 文件 | 每行或每项的含义 |
|---|---|
| index.html | 可离线打开的单页看板，数据已内嵌 |
| snapshots.json | 所有原始指标、错误和当前筛选阈值 |
| summary.csv | 10 个版本的文件数、函数数、分布、文档字符串比例等 |
| functions.csv | 2,789 条函数版本记录，含位置、分项和指纹 |
| changes.csv | 8 组比较的配对数、升降、进出阈值、单侧数量 |
| transitions.csv | 2,467 条双侧或单侧记录。delta 为新版得分减旧版得分，high_delta 为高复杂度数量的增量 |
| sensitivity.csv | 默认 8、10、12 三个阈值，另加本次阈值并去重 |
| errors.csv | 失败文件和原因，本次研究样本仅有表头 |

- 只统计模块顶层函数和顶层类的直接方法，含异步定义。条件定义、嵌套定义和匿名函数不另建记录。遍历函数体时跳过内部作用域，装饰器与默认参数表达式不计分。
- 得分为 1 加分支、显式循环、异常处理器、布尔连接、推导式生成与筛选、模式匹配六类增量。无守卫的兜底模式不加分。细则可对照 tests/test_metrics.py 的最小样例和 [Python ast 文档](https://docs.python.org/zh-cn/3.12/library/ast.html)。
- 得分 ≥ 阈值的函数纳入高复杂度集合。high_pct 与 doc_pct 为百分数。P90 取升序第 ceil(0.9N) 项。空样本比例留空。decisions 是所有函数的得分之和减函数数。
- 以包内路径和限定名组成 ID。同名按出现顺序加后缀。优先精确配对，剩余记录仅在同文件、同类型且两侧指纹各唯一时标为 rename_candidate。same 与 modified 指归一化语法树指纹是否相同。指纹忽略函数本名、首个文档字符串和位置，保留签名、装饰器、内部定义。left_only 和 right_only 可能来自跨文件迁移或改名。网页按精确 ID 比较，CSV 另含候选改名。本批样本候选数为零。
- 在 changes.csv 中，匹配数量加仅旧记录等于旧版函数数，匹配数量加仅新记录等于新版函数数。高复杂度净变化等于 enter − exit + high_right − high_left。度量结果反映选定的源码边界，不能直接解释为缺陷数量、执行耗时或维护工作量。

## 样本来源

[Requests](https://pypi.org/project/requests/2.32.3/) 2.18.4、2.22.0、2.25.1、2.28.2、2.32.3 和 [Flask](https://pypi.org/project/Flask/3.0.3/) 1.0.4、1.1.4、2.0.3、2.2.5、3.0.3。日期取源码包上传 UTC 日期。此仓库只保存指标、来源和校验值，不打包上游项目代码。
