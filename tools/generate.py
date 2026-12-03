#!/usr/bin/env python3
"""Generate the datapoint tables and the JSON Schema from spec/datapoints.json.

    python3 tools/generate.py          # rewrite docs/datapoints.md tables and spec/state.schema.json
    python3 tools/generate.py --check  # fail if they are out of date or an example does not match

Standard library only, Python 3.9+.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "spec" / "datapoints.json"
TABLES = ROOT / "docs" / "datapoints.md"
SCHEMA = ROOT / "spec" / "state.schema.json"
EXAMPLES = ROOT / "examples" / "messages"

JSON_TYPES = {
    "boolean": {"type": "boolean"},
    "integer": {"type": "integer"},
    "number": {"type": "number"},
    "string": {"type": "string"},
}
WRITE_LABELS = {"verified": "✅ verified", "unverified": "⚠️ unverified"}
KEY = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")
BLOCK = re.compile(r"(<!-- generated:(\w+) -->\n).*?(<!-- /generated -->)", re.S)


def load():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    groups = {g["id"] for g in catalog["groups"]}
    seen = set()
    for dp in catalog["datapoints"]:
        name, key = dp["name"], dp.get("key", "")
        if name in seen or key in seen:
            sys.exit(f"duplicate datapoint {name} or key {key}")
        seen.update((name, key))
        if not KEY.match(key):
            sys.exit(f"{name}: key {key!r} is not snake_case")
        if dp["group"] not in groups:
            sys.exit(f"{name}: unknown group {dp['group']}")
        error = value_error(dp, dp["example"])
        if error:
            sys.exit(f"{name}: example {error}")
    return catalog


def value_error(dp, value):
    """Returns a description of why value does not fit the datapoint, or None."""
    kind = dp["type"]
    if kind.endswith("[]"):
        if not isinstance(value, list) or not all(isinstance(v, int) and not isinstance(v, bool) for v in value):
            return f"is not an integer array: {value!r}"
        if "length" in dp and len(value) != dp["length"]:
            return f"has length {len(value)}, expected {dp['length']}"
        return None
    checks = {
        "boolean": lambda v: isinstance(v, bool),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "string": lambda v: isinstance(v, str),
    }
    return None if checks[kind](value) else f"is not of type {kind}: {value!r}"


def property_schema(dp):
    if dp["type"].endswith("[]"):
        schema = {"type": "array", "items": {"type": "integer"}}
        if "length" in dp:
            schema["minItems"] = schema["maxItems"] = dp["length"]
    else:
        schema = dict(JSON_TYPES[dp["type"]])
    description = dp["description"]
    if "unit" in dp:
        description += f" Unit: {dp['unit']}."
    if "enum" in dp:
        description += " Values: " + ", ".join(f"{k} = {v}" for k, v in dp["enum"].items()) + "."
    if dp.get("write"):
        description += f" Writable ({dp['write']})."
    schema["description"] = description
    schema["x-key"] = dp["key"]
    schema["examples"] = [dp["example"]]
    return schema


def build_schema(catalog):
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://github.com/jochenschoellig/ospa-compactcontrol-api/spec/state.schema.json",
        "title": "Ospa-CompactControl Web S state message",
        "description": (
            "A state message from the controller: a flat object of datapoints, each key prefixed with 'm_'. "
            "The full state after a login has all datapoints (split over two messages), later messages only the "
            "changed ones. Each property carries the datapoint's stable English key in 'x-key'. "
            "Generated from spec/datapoints.json; do not edit."
        ),
        "type": "object",
        "properties": {"m_" + dp["name"]: property_schema(dp) for dp in catalog["datapoints"]},
        "propertyNames": {"pattern": "^m_"},
        "additionalProperties": True,
    }


def table(catalog, group):
    rows = ["| Datapoint | Key | Type | Unit | Write | Meaning |", "|---|---|---|---|---|---|"]
    for dp in catalog["datapoints"]:
        if dp["group"] != group:
            continue
        kind = dp["type"] + (f" ({dp['length']})" if "length" in dp else "")
        meaning = dp["description"]
        if "enum" in dp:
            meaning += " " + ", ".join(f"`{k}` {v}" for k, v in dp["enum"].items()) + "."
        if dp.get("inferred"):
            meaning += " *(inferred)*"
        rows.append(f"| `{dp['name']}` | `{dp['key']}` | {kind} | {dp.get('unit', '')} | {WRITE_LABELS.get(dp.get('write'), '')} "
                    f"| {meaning} |")
    return "\n".join(rows) + "\n"


def render_tables(catalog, text):
    groups = {g["id"] for g in catalog["groups"]}

    def replace(match):
        group = match.group(2)
        if group not in groups:
            sys.exit(f"docs/datapoints.md: unknown group {group}")
        return match.group(1) + table(catalog, group) + match.group(3)

    return BLOCK.sub(replace, text)


def check_examples(catalog):
    """Every datapoint in the example messages must be known and have the documented type."""
    known = {dp["name"]: dp for dp in catalog["datapoints"]}
    problems = []
    for path in sorted(EXAMPLES.glob("*.jsonl")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            message = json.loads(json.loads(line)["data"])
            for key, value in message.items():
                if not key.startswith("m_"):
                    continue
                dp = known.get(key[2:])
                if dp is None:
                    problems.append(f"{path.name}:{number}: unknown datapoint {key}")
                    continue
                error = value_error(dp, value)
                if error:
                    problems.append(f"{path.name}:{number}: {key} {error}")
    return problems


def version_problems():
    """spec/asyncapi.yaml must carry the latest version of CHANGELOG.md."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    released = re.search(r"^## \[(\d+\.\d+\.\d+)\]", changelog, re.M)
    spec = re.search(r"^  version: *'?([^'\n]+)'?$", (ROOT / "spec" / "asyncapi.yaml").read_text(encoding="utf-8"), re.M)
    if released and spec and released.group(1) != spec.group(1).strip():
        return [f"spec/asyncapi.yaml info.version {spec.group(1)} differs from CHANGELOG.md {released.group(1)}"]
    return []


def main():
    check = "--check" in sys.argv[1:]
    catalog = load()
    outputs = {
        TABLES: render_tables(catalog, TABLES.read_text(encoding="utf-8")),
        SCHEMA: json.dumps(build_schema(catalog), indent=2, ensure_ascii=False) + "\n",
    }
    stale = []
    for path, content in outputs.items():
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        if current != content:
            stale.append(path.relative_to(ROOT))
            if not check:
                path.write_text(content, encoding="utf-8")
    problems = check_examples(catalog) + version_problems()
    for problem in problems:
        print(problem, file=sys.stderr)
    if check and stale:
        print("out of date, run python3 tools/generate.py: " + ", ".join(map(str, stale)), file=sys.stderr)
    if (check and stale) or problems:
        sys.exit(1)
    print(f"{len(catalog['datapoints'])} datapoints, "
          + ("all generated files up to date" if check or not stale else "updated " + ", ".join(map(str, stale))))


if __name__ == "__main__":
    main()
