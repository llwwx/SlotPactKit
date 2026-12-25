"""Local-first project analysis and CLI."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "SlotPactKit"
TAGLINE = "Catch missing prompt variables before a model call."


def analyze(data, base_dir):
    import re
    from string import Formatter

    template = data["template"]
    if not isinstance(template, str):
        raise ValueError("template must be text")
    fields = set()
    for _, name, spec, conv in Formatter().parse(template):
        if name is None:
            continue
        if not re.fullmatch(r"[A-Za-z_]\w*", name, re.ASCII) or spec or conv:
            raise ValueError("only simple named placeholders are allowed")
        fields.add(name)
    required = data["required"]
    if (
        not isinstance(required, list)
        or any(not isinstance(x, str) for x in required)
        or len(set(required)) != len(required)
    ):
        raise ValueError("required must contain unique strings")
    records = rows(data, "records")
    errors = []
    for i, r in enumerate(records):
        if any(not isinstance(v, str) for v in r.values()):
            raise ValueError("record values must be strings")
        missing = sorted(fields - r.keys())
        unused = sorted(r.keys() - fields)
        if missing or unused:
            errors.append({"record": i, "missing": missing, "unused": unused})
    absent = sorted(set(required) - fields)
    unexpected = sorted(fields - set(required))
    return report(
        not errors and not absent and not unexpected,
        {"placeholders": len(fields), "records": len(records), "bad_records": len(errors)},
        {
            "fields": sorted(fields),
            "missing_in_template": absent,
            "unexpected_in_template": unexpected,
            "record_errors": errors,
        },
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
