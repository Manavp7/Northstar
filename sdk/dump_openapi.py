"""Dump each engine's OpenAPI spec to docs/api/. Run after changing any route:

    python -m sdk.dump_openapi

The live specs are also served at /openapi.json (+ Swagger UI at /docs) on each
engine; these committed copies are for the SDK docs portal and codegen."""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "api"


def main() -> int:
    from brain.api.main import app as brain_app
    from factory.api.main import app as factory_app

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "factory.openapi.json").write_text(json.dumps(factory_app.openapi(), indent=2))
    (OUT / "brain.openapi.json").write_text(json.dumps(brain_app.openapi(), indent=2))
    print(f"wrote {OUT}/factory.openapi.json and brain.openapi.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
