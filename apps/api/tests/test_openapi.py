"""`python -m sahi_deal.openapi <out_path>` writes the OpenAPI spec for the web app's types.

`sahi_deal.openapi` is imported inside each test so the file still collects before the module
exists and each test fails on its own.
"""

import json
import subprocess
import sys
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[1]


def test_openapi_dump_writes_spec_with_health_path(tmp_path: Path) -> None:
    from sahi_deal.openapi import dump_openapi

    out_path = tmp_path / "openapi.json"
    dump_openapi(out_path)

    spec = json.loads(out_path.read_text(encoding="utf-8"))
    assert spec["openapi"].startswith("3.")
    assert spec["info"]["title"] == "Sahi Deal API"
    assert spec["paths"]["/health"]["get"]["operationId"] == "get_health"
    assert "HealthResponse" in spec["components"]["schemas"]


def test_openapi_dump_is_deterministic_and_lf_only(tmp_path: Path) -> None:
    from sahi_deal.main import create_app
    from sahi_deal.openapi import dump_openapi

    first, second = tmp_path / "first.json", tmp_path / "second.json"
    dump_openapi(first)
    dump_openapi(second)

    content = first.read_bytes()
    assert content == second.read_bytes()
    assert b"\r\n" not in content
    assert content.endswith(b"}\n")
    expected = json.dumps(create_app().openapi(), indent=2, ensure_ascii=False) + "\n"
    assert content == expected.encode("utf-8")


def test_openapi_module_run_writes_spec_to_given_path(tmp_path: Path) -> None:
    out_path = tmp_path / "nested" / "openapi.json"
    out_path.parent.mkdir()

    result = subprocess.run(
        [sys.executable, "-m", "sahi_deal.openapi", str(out_path)],
        cwd=API_DIR,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    spec = json.loads(out_path.read_text(encoding="utf-8"))
    assert "/health" in spec["paths"]
