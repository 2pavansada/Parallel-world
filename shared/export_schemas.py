"""Export schemas from the authoritative Python contracts."""

import argparse
import json
from pathlib import Path
from typing import Any

from shared.models import CampusDataset

DEFAULT_OUTPUT = Path(__file__).with_name("campus-schema.json")


def campus_schema() -> dict[str, Any]:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        **CampusDataset.model_json_schema(),
    }


def schema_text(schema: dict[str, Any]) -> str:
    return json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_openapi(app: Any, output: Path = DEFAULT_OUTPUT.with_name("api-contract.json")) -> None:
    """Export from the actual FastAPI application once its routes are implemented."""
    schema = app.openapi()
    if not schema.get("paths"):
        raise ValueError("OpenAPI export requires an application with registered routes")
    output.write_text(schema_text(schema), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="Check the file without rewriting it")
    args = parser.parse_args()
    expected = schema_text(campus_schema())
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != expected:
            parser.exit(1, f"Campus schema is missing or stale at {args.output}\n")
    else:
        args.output.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
