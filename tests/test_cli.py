"""Exercise the Procodile CLI with a synthetic processor."""

import json
from importlib import import_module

from typer.testing import CliRunner

from forge_links.cli import cli

integration = import_module("forge_links.processors.sentinel2_l1c")


def test_list_and_describe_process():
    runner = CliRunner()
    listed = runner.invoke(cli, ["list-processes"])
    assert listed.exit_code == 0
    assert "sentinel2-l1c-utm-cube" in json.loads(listed.stdout)
    description = runner.invoke(cli, ["get-process", "sentinel2-l1c-utm-cube"])
    assert description.exit_code == 0
    assert "bbox" in json.loads(description.stdout)["inputs"]


def test_execute_request_file(tmp_path, monkeypatch):
    captured = []

    def fake_search(bbox, datetime, collection):
        captured.append(bbox)
        return ["source"]

    def fake_write(output, utm_zone, items, *, on_progress):
        on_progress(1, 1)

    monkeypatch.setattr(integration.ops, "search_items", fake_search)
    monkeypatch.setattr(integration.ops, "write_cube", fake_write)
    request = tmp_path / "request.json"
    request.write_text(
        json.dumps(
            {
                "process_id": "sentinel2-l1c-utm-cube",
                "inputs": {
                    "output": "cube.zarr",
                    "utm_zone": "32N",
                    "bbox": [7, 44, 8, 45],
                    "datetime": ["2026-03-26", "2026-03-27"],
                },
            }
        )
    )
    result = CliRunner().invoke(cli, ["execute-process", "--request", str(request)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["return_value"] == {
        "output": "cube.zarr",
        "tile_count": 1,
    }


def test_unknown_processor():
    result = CliRunner().invoke(cli, ["get-process", "unknown"])
    assert result.exit_code != 0
