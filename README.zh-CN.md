<div align="center">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/SlotPactKit/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="SlotPactKit · 替换占位符后还装得下吗？" width="100%">

**检查模板字段与各条记录是否匹配，计入重复占位符和字面花括号，核对最终文本的 UTF-8 字节数。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

## 一分钟试跑

模板在字面符号之间两次插入 `topic`。使用 ASCII 示例时共 9 字节，改为“数据”后变为 15 字节，超过 12 字节的字段上限 3 字节。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python slotpactkit.py examples/bytes.json --json
```

[输入](examples/bytes.json) → [完整报告](examples/bytes.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="同一个模板填入 abc 占 9 字节，填入“数据”则占 15 字节。第二条记录超出 12 字节上限 3 字节。" width="100%">

> 渲染后要计入每次出现的值。两条记录还各有两个字面花括号和一个空格，共占 3 字节。

<details>
<summary>查看 JSON 示例</summary>

输入

```json
{"template":"{{{topic}}} {topic}","required":["topic"],"records":[{"topic":"abc"},{"topic":"数据"}],"max_rendered_bytes":12}
```

报告中的 `summary`

```json
{"placeholders":1,"records":2,"bad_records":1,"over_budget_records":1}
```

</details>

## 怎样计算展开后的大小

将 `max_rendered_bytes` 设为 0 到 10⁹ 的整数。工具先将成对花括号还原为字面符号并计算固定文本的 UTF-8 字节数，再按变量出现次数累加其值的字节数。整个过程不拼接全文，也不回显变量值。恰好等于上限时通过。

`details.rendered_bytes` 按记录顺序排列。缺少变量时长度为 `null`。超限记录的 `record_errors` 会给出 `over_by_bytes`。省略上限时只检查结构。计算对象是传输编码前的纯文本，模型词元及 JSON 转义开销需另计。

## 为什么用 SlotPactKit

- 改名破坏占位符。
- 某一行缺值。
- 花括号被误作表达式。

## 工作原理

用受限的命名占位符语法检查整批记录，定位缺失、多余的变量或不支持的写法。整个过程不执行模板引擎。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python slotpactkit.py examples/clean.json
python -m pip install .
slotpactkit examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
slotpactkit examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="SlotPactKit 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from slotpactkit import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][0] = {"question": "What changed?"}
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "placeholders": 2,
  "records": 1,
  "bad_records": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
slotpactkit examples/clean.json --json > report.json
```

## 输入与输出

`template` 使用 Python 风格的 `{name}` 占位符。名称只能包含 ASCII 字母、数字和下划线，且不能以数字开头。要保留字面花括号，请写成 `{{` 和 `}}`。`required` 列出期望变量名，`records` 是一组以字符串为值的对象。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `template` | `Question: {question}
Context: {context}` | `Question: {question}` |
| `required` | 数组 (2) | 数组 (2) |
| `records` | 数组 (1) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `placeholders` | `2` | `1` |
| `records` | `1` | `1` |
| `bad_records` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
slotpactkit [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

只检查结构，不解释内容含义。工具不执行 Jinja 或表达式，也不支持属性路径、转换标记或格式说明符。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
