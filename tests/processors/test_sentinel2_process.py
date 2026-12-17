"""Exercise the Procodile contract without accessing the sample service."""

import logging
from importlib import import_module

from gavicore.models.core import JobStatus, ProcessRequest
from procodile import Job

from forge_links.processors.sentinel2_l1c import registry

integration = import_module("forge_links.processors.sentinel2_l1c")


def inputs():
    return {
        "output": "cube.zarr",
        "utm_zone": "32N",
        "bbox": [7.2, 44.5, 7.4, 44.7],
        "datetime": ["2026-03-26", "2026-03-27"],
    }


def test_registered_process_executes_and_returns_serializable_output(monkeypatch):
    captured = []

    def fake_search(bbox, datetime, collection):
        captured.append(bbox)
        return ["source"]

    def fake_write(output, utm_zone, items, *, on_progress):
        on_progress(0, 1)
        on_progress(1, 1)

    monkeypatch.setattr(integration.ops, "search_items", fake_search)
    monkeypatch.setattr(integration.ops, "write_cube", fake_write)
    process = registry["sentinel2-l1c-utm-cube"]
    assert {
        "output",
        "utm_zone",
        "bbox",
        "datetime",
    } <= process.description.inputs.keys()
    job = Job.create(
        process=process, job_id="job-1", request=ProcessRequest(inputs=inputs())
    )
    result = job.run()
    assert job.job_info.status == JobStatus.successful
    assert captured[0] == (7.2, 44.5, 7.4, 44.7)
    assert result.model_dump(mode="json")["return_value"] == {
        "output": "cube.zarr",
        "tile_count": 1,
    }


def test_workflow_logs_progress(monkeypatch, caplog):
    monkeypatch.setattr(integration.ops, "search_items", lambda *args: ["source"])
    monkeypatch.setattr(
        integration.ops,
        "write_cube",
        lambda output, zone, items, *, on_progress: on_progress(1, 1),
    )
    request = integration.Sentinel2Inputs(**inputs())
    with caplog.at_level(logging.INFO, logger=integration.__name__):
        result = integration.sentinel2_l1c.run(inputs=request)
    assert result["return_value"].tile_count == 1
    assert "Processed 1/1 tiles (100%)" in caplog.text
