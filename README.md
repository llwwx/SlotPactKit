# SlotPactKit

**Catch missing prompt variables before a model call.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

String formatting often fails after a request has already entered an evaluation run. SlotPactKit validates a deliberately restricted placeholder grammar and a batch of records without executing a template engine.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
slotpactkit examples/clean.json
slotpactkit examples/flagged.json --json
```

Or run without installing: `python slotpactkit.py examples/clean.json`.

## Input contract

An object with template (Python-style {name} placeholders), required (expected names), and records (objects of string values). Literal braces use double braces. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from slotpactkit import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
placeholders: 2
records: 1
bad_records: 0
exit: 0
```
### Flagged fixture

```text
placeholders: 1
records: 1
bad_records: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

No Jinja execution, expressions, attribute paths, conversions or format specs. It checks structure, not meaning.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
