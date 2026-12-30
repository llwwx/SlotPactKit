<div align="center">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/SlotPactKit/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="SlotPactKit · Does the rendered text fit?" width="100%">

**Validate template fields against each record and check the actual UTF-8 byte count after repeated slots and literal braces are rendered.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## One-minute demo

The same template inserts `topic` twice inside literal punctuation. The ASCII example occupies 9 bytes. With `数据`, it occupies 15, exceeding a 12-byte field by 3.

From the checkout with Python 3.11 or later

```bash
python slotpactkit.py examples/bytes.json --json
```

[Input](examples/bytes.json) → [Full report](examples/bytes.report.json) · `REVIEW` · exit `1`.

<img src="assets/concept.svg" alt="The same template takes 9 bytes with abc and 15 with 数据. The second record exceeds a 12-byte limit by 3." width="100%">

> Count every occurrence after rendering. The two literal braces and one space add another three bytes to both records.

<details>
<summary>Inspect the JSON example</summary>

Input

```json
{"template":"{{{topic}}} {topic}","required":["topic"],"records":[{"topic":"abc"},{"topic":"数据"}],"max_rendered_bytes":12}
```

Reported `summary`

```json
{"placeholders":1,"records":2,"bad_records":1,"over_budget_records":1}
```

</details>

## Measuring an expanded field

Set integer `max_rendered_bytes` between 0 and 10⁹. The checker counts the UTF-8 bytes of literal text after unescaping doubled braces, then multiplies each value length by its number of occurrences. It does not construct the expanded string or echo values. Equality passes.

`details.rendered_bytes` follows record order. A missing value leaves a null size. A complete over-budget record gets `over_by_bytes` in `record_errors`. Omit the limit for structural checks only. This measures plain text bytes before transport encoding. Model token counts and JSON quoting overhead are separate.

## Why SlotPactKit?

- A rename breaks a placeholder.
- A row omits a value.
- Braces are mistaken for expressions.

## How it works

String formatting often fails after a request has already entered an evaluation run. SlotPactKit validates a deliberately restricted placeholder grammar and a batch of records without executing a template engine.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python slotpactkit.py examples/clean.json
python -m pip install .
slotpactkit examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
slotpactkit examples/flagged.json
```

<img src="assets/demo.svg" alt="SlotPactKit terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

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

Expected summary

```json
{
  "placeholders": 2,
  "records": 1,
  "bad_records": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
slotpactkit examples/clean.json --json > report.json
```

## Input and output

Use Python-style `{name}` placeholders in `template`. Names may contain ASCII letters, digits and underscores and cannot start with a digit. Write `{{` and `}}` for literal braces. List expected names in `required` and supply `records` as an array of objects with string values.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `template` | `Question: {question}
Context: {context}` | `Question: {question}` |
| `required` | array (2) | array (2) |
| `records` | array (1) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `placeholders` | `2` | `1` |
| `records` | `1` | `1` |
| `bad_records` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
slotpactkit [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

No Jinja execution, expressions, attribute paths, conversions or format specs. It checks structure, not meaning.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
