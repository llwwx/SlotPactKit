"""Catch missing prompt variables before a model call."""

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


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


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
    limit = None
    if "max_rendered_bytes" in data:
        limit = integer(data["max_rendered_bytes"], 0, 10**9)
    literal_bytes = 0
    occurrences = {}
    fields = set()
    for text, name, spec, conv in Formatter().parse(template):
        if limit is not None:
            literal_bytes += len(text.encode("utf8"))
        if name is None:
            continue
        if not re.fullmatch(r"[A-Za-z_]\w*", name, re.ASCII) or spec or conv:
            raise ValueError("only simple named placeholders are allowed")
        occurrences[name] = occurrences.get(name, 0) + 1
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
    sizes = []
    over = 0
    for i, r in enumerate(records):
        if any(not isinstance(v, str) for v in r.values()):
            raise ValueError("record values must be strings")
        missing = sorted(fields - r.keys())
        unused = sorted(r.keys() - fields)
        error = {"record": i, "missing": missing, "unused": unused}
        excess = 0
        if limit is not None:
            size = None
            if not missing:
                # Repeated fields can expand far beyond the input. Never build the output.
                size = literal_bytes + sum(
                    count * len(r[name].encode("utf8")) for name, count in occurrences.items()
                )
                excess = max(0, size - limit)
                if excess:
                    over += 1
                    error["over_by_bytes"] = excess
            sizes.append(size)
        if missing or unused or excess:
            errors.append(error)
    absent = sorted(set(required) - fields)
    unexpected = sorted(fields - set(required))
    result = report(
        not errors and not absent and not unexpected,
        {"placeholders": len(fields), "records": len(records), "bad_records": len(errors)},
        {
            "fields": sorted(fields),
            "missing_in_template": absent,
            "unexpected_in_template": unexpected,
            "record_errors": errors,
        },
    )
    if limit is not None:
        result["summary"]["over_budget_records"] = over
        result["details"]["rendered_bytes"] = sizes
    return result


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
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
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
