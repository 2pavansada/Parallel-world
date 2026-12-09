"""Generate OpenAPI from the registered backend routes."""

import argparse
from pathlib import Path

from backend.main import app
from shared.export_schemas import DEFAULT_OUTPUT, schema_text, write_openapi


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output: Path = DEFAULT_OUTPUT.with_name("api-contract.json")
    if args.check:
        if not output.is_file() or output.read_text(encoding="utf-8") != schema_text(app.openapi()):
            parser.exit(1, "OpenAPI artifact is missing or stale.\n")
    else:
        write_openapi(app, output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
