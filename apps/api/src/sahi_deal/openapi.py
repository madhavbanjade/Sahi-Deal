"""Write the OpenAPI spec to a file: `python -m sahi_deal.openapi <out_path>`.

Needs no running server and no database. The output is byte-identical across platforms
(LF line endings, UTF-8) so the web app's generated types don't churn.
"""

import json
import sys
from pathlib import Path

from sahi_deal.main import create_app


def dump_openapi(out_path: Path) -> None:
    """Write the app's OpenAPI spec as indented JSON to `out_path`, creating parent dirs."""
    spec = create_app().openapi()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns the process exit code."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m sahi_deal.openapi <out_path>", file=sys.stderr)
        return 2
    dump_openapi(Path(args[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
