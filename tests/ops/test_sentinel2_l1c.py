import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import eopf4ai.store as eopf_store
import numpy as np
import pytest
import xarray as xr
import zarr
from eopf4ai.store import load_cube_profile
from pyproj import CRS
from pystac import Item

import forge_links.ops.sentinel2_l1c as s2


@pytest.fixture
def setup_cube(monkeypatch):
    cube = load_cube_profile("sen2l1c", "32N")
    grid = cube.grid.model_copy(update={"width": 8, "height": 6})
    storage = cube.storage.model_copy(update={"chunks": (1, 4, 4), "shards": (1, 4, 4)})
    cube = cube.model_copy(update={"grid": grid, "storage": storage})
    monkeypatch.setattr(s2, "load_cube_profile", lambda *args: cube)
    monkeypatch.setattr(eopf_store, "load_cube_profile", lambda *args, **kwargs: cube)
    return cube


def item(id):
    return SimpleNamespace(
        id=id,
        datetime=datetime(2026, 3, 26, tzinfo=timezone.utc),
        assets={"product": SimpleNamespace(href=id)},
    )


def tile(cube, value=0.1):
    grid = cube.grid
    return xr.Dataset(
        {band: (("y", "x"), [[value, np.nan], [0.2, 0.3]]) for band in s2.BANDS},
        coords={
            "x": grid.origin_x + np.array([5, 15]),
            "y": grid.origin_y - np.array([5, 15]),
            "spatial_ref": xr.DataArray(
                0, attrs={"crs_wkt": CRS.from_epsg(32632).to_wkt()}
            ),
        },
    )


def test_two_tiles_same_time_and_encoding(tmp_path, setup_cube, monkeypatch):
    monkeypatch.setattr(
        s2,
        "synthetic_tile",
        lambda source: tile(setup_cube, value=0.1 if source.id == "a" else 0.4).chunk(
            {"y": 1, "x": 1}
        ),
    )
    output = str(tmp_path / "cube.zarr")
    progress = []
    s2.write_cube(
        output,
        "32N",
        [item("b"), item("a")],
        on_progress=lambda n, total: progress.append((n, total)),
    )
    assert progress == [(0, 2), (0, 2), (1, 2), (1, 2), (2, 2)]
    root = zarr.open_group(output, mode="r")
    assert root["sample_id"][:].tolist() == ["a", "b"]
    assert root["time"][0] == root["time"][1]
    assert root["b04"].shape == (2, 8, 6)
    assert root["b04"].metadata.dimension_names == ("sample_id", "x", "y")
    assert root["b04"].dtype == np.dtype("uint16")
    np.testing.assert_array_equal(root["b04"][0, :2, :2], [[2000, 3000], [0, 4000]])
    assert root["b04"][0, 3, 3] == 0
    assert root["b04"][1, 0, 0] == 5000
    with xr.open_zarr(output, consolidated=False) as decoded:
        assert decoded.b04.dims == ("sample_id", "x", "y")
        assert float(decoded.b04[0, 0, 1]) == pytest.approx(0.2)
        assert np.isnan(decoded.b04[0, 1, 0])
    for band in s2.BANDS:
        assert root[band][0, 0, 0] == 2000
    assert root.attrs["forge_links:status"] == "complete"
    with pytest.raises(FileExistsError):
        s2.write_cube(output, "32N", [item("a")])


def test_unsigned_storage_preserves_high_packed_values(
    tmp_path, setup_cube, monkeypatch
):
    monkeypatch.setattr(s2, "synthetic_tile", lambda _: tile(setup_cube, value=3.9))
    output = str(tmp_path / "cube.zarr")
    s2.write_cube(output, "32N", [item("a")])
    root = zarr.open_group(output, mode="r")
    assert root["b01"][0, 0, 0] == 40000
    with xr.open_zarr(output, consolidated=False) as decoded:
        assert float(decoded.b01[0, 0, 0]) == pytest.approx(3.9)


def test_unaligned_source_marks_store_incomplete(tmp_path, setup_cube, monkeypatch):
    ds = tile(setup_cube).assign_coords(x=[0, 10])
    monkeypatch.setattr(s2, "synthetic_tile", lambda _: ds)
    with pytest.raises(KeyError, match="coordinate"):
        s2.write_cube(str(tmp_path / "cube.zarr"), "32N", [item("a")])
    root = zarr.open_group(str(tmp_path / "cube.zarr"), mode="r")
    assert root.attrs["forge_links:status"] == "incomplete"
    assert root["sample_id"][0] == "a"


def test_progress_cancellation_leaves_incomplete_store(
    tmp_path, setup_cube, monkeypatch
):
    monkeypatch.setattr(s2, "synthetic_tile", lambda _: tile(setup_cube))
    calls = []

    def cancel_after_tile_starts(completed, total):
        calls.append((completed, total))
        if len(calls) == 2:
            raise RuntimeError("cancelled")

    with pytest.raises(RuntimeError, match="cancelled"):
        s2.write_cube(
            str(tmp_path / "cube.zarr"),
            "32N",
            [item("a")],
            on_progress=cancel_after_tile_starts,
        )
    root = zarr.open_group(str(tmp_path / "cube.zarr"), mode="r")
    assert root.attrs["forge_links:status"] == "incomplete"
    assert root["sample_id"][0] == "a"


def test_synthetic_tile_uses_sample_item_projected_grid():
    path = Path(__file__).parents[1] / "data" / "sentinel2_l1c_zarr3_item.json"
    item = Item.from_dict(json.loads(path.read_text()))
    ds = s2.synthetic_tile(item)
    assert ds.sizes == {"x": 10980, "y": 10980}
    assert float(ds.x[0]) == 699965
    assert float(ds.x[-1]) == 809755
    assert float(ds.y[0]) == 4300015
    assert float(ds.y[-1]) == 4190225
    assert CRS.from_cf(ds.spatial_ref.attrs).to_epsg() == 32626
    assert set(ds.data_vars) == set(s2.BANDS)
    for band in s2.BANDS:
        assert ds[band].encoding["chunks"] == (1024, 1024)
        assert ds[band].encoding["shards"] == (11264, 11264)
        assert ds[band].encoding["preferred_chunks"] == {"y": 11264, "x": 11264}
        assert ds[band].encoding["dtype"] == np.dtype("<u2")
    assert ds.b01.isel(y=0, x=0).compute().item() == pytest.approx(0.1)
    tile = s2.add_sample_coordinates(ds, item)
    assert tile.sample_id.values.tolist() == [item.id]
    assert tile.time.values[0] == s2._timestamp(item)


def test_processor_writes_synthetic_item_grid(tmp_path, setup_cube):
    path = Path(__file__).parents[1] / "data" / "sentinel2_l1c_zarr3_item.json"
    item_data = json.loads(path.read_text())
    grid = setup_cube.grid
    item_data["properties"]["proj:bbox"] = [
        grid.origin_x,
        grid.origin_y - 20,
        grid.origin_x + 20,
        grid.origin_y,
    ]
    item_data["properties"]["proj:code"] = "EPSG:32632"
    item_data["assets"]["reflectance"]["proj:code"] = "EPSG:32632"
    item_data["assets"]["reflectance"]["proj:shape"] = [2, 2]
    item = Item.from_dict(item_data)
    output = str(tmp_path / "cube.zarr")
    s2.write_cube(output, "32N", [item])
    root = zarr.open_group(output, mode="r")
    assert root["sample_id"][0] == item.id
    assert root["b01"][0, 0, 0] == 2000
    assert root["b01"][0, 2, 2] == 0


def test_synthetic_tile_encoding_round_trip(tmp_path):
    path = Path(__file__).parents[1] / "data" / "sentinel2_l1c_zarr3_item.json"
    item = Item.from_dict(json.loads(path.read_text()))
    dataset = s2.synthetic_tile(item)[["b01"]].isel(y=slice(0, 2), x=slice(0, 2))
    dataset = dataset.drop_vars("spatial_ref")
    output = str(tmp_path / "tile.zarr")
    dataset.to_zarr(output, mode="w", zarr_format=3, consolidated=False)
    root = zarr.open_group(output, mode="r")
    assert root["b01"].dtype == np.dtype("<u2")
    assert root["b01"].chunks == (1024, 1024)
    assert root["b01"].shards == (11264, 11264)
    assert root["b01"][0, 0] == 2000
    with xr.open_zarr(output, consolidated=False) as decoded:
        assert float(decoded.b01[0, 0]) == pytest.approx(0.1)


def test_search_items_passes_query_to_stac(monkeypatch):
    captured = {}
    found = [item("a"), item("b")]

    class Search:
        def items(self):
            return iter(found)

    class Catalog:
        def search(self, **kwargs):
            captured.update(kwargs)
            return Search()

    def open_catalog(url):
        captured["url"] = url
        return Catalog()

    monkeypatch.setattr(s2.Client, "open", open_catalog)
    bbox = (7.0, 44.0, 8.0, 45.0)
    dates = ("2026-03-26", "2026-03-27")
    assert s2.search_items(bbox, dates) == found
    assert captured == {
        "url": s2.CATALOG,
        "collections": ["sentinel-2-l1c-zarr3"],
        "bbox": bbox,
        "datetime": dates,
    }


@pytest.mark.parametrize(
    "shape, resolution, bbox, message",
    [
        ([0, 2], 10, [0, 0, 20, 20], "positive shape"),
        ([2, 2], 20, [0, 0, 40, 40], "10 m resolution"),
        ([2, 2], 10, [0, 0, 30, 20], "do not agree"),
    ],
)
def test_synthetic_tile_rejects_inconsistent_grid(shape, resolution, bbox, message):
    source = SimpleNamespace(
        properties={"proj:bbox": bbox},
        assets={
            "reflectance": SimpleNamespace(
                extra_fields={"proj:shape": shape, "gsd": resolution}
            )
        },
    )
    with pytest.raises(ValueError, match=message):
        s2.synthetic_tile(source)


@pytest.mark.parametrize("value", [None, datetime(2026, 3, 26)])
def test_timestamp_requires_timezone(value):
    with pytest.raises(ValueError, match="timezone-aware"):
        s2._timestamp(SimpleNamespace(id="tile", datetime=value))


def test_timestamp_converts_to_utc():
    from datetime import timedelta

    source = SimpleNamespace(
        id="tile",
        datetime=datetime(2026, 3, 26, 12, tzinfo=timezone(timedelta(hours=2))),
    )
    assert s2._timestamp(source) == np.datetime64("2026-03-26T10:00:00", "ns")


@pytest.mark.parametrize("case", ["missing", "wrong"])
def test_wrong_crs_leaves_store_incomplete(tmp_path, setup_cube, monkeypatch, case):
    ds = tile(setup_cube)
    if case == "missing":
        ds = ds.drop_vars("spatial_ref")
    else:
        ds.spatial_ref.attrs["crs_wkt"] = CRS.from_epsg(32631).to_wkt()
    monkeypatch.setattr(s2, "synthetic_tile", lambda _: ds)
    output = str(tmp_path / "cube.zarr")
    with pytest.raises(ValueError, match="CRS"):
        s2.write_cube(output, "32N", [item("a")])
    root = zarr.open_group(output, mode="r")
    assert root.attrs["forge_links:status"] == "incomplete"
    assert root["sample_id"][0] == "a"


def test_empty_search_does_not_create_store(tmp_path, setup_cube):
    output = str(tmp_path / "cube.zarr")
    with pytest.raises(ValueError, match="no items"):
        s2.write_cube(output, "32N", [])
    assert not Path(output).exists()


def test_duplicate_item_ids_do_not_create_store(tmp_path, setup_cube):
    output = str(tmp_path / "cube.zarr")
    with pytest.raises(ValueError, match="sample_ids must be unique"):
        s2.write_cube(output, "32N", [item("a"), item("a")])
    assert not Path(output).exists()


def test_output_directory_is_reserved_before_store_creation(
    tmp_path, setup_cube, monkeypatch
):
    output = str(tmp_path / "new-parent" / "cube.zarr")
    create_store = s2.create_zarr_store

    def create_after_competing_writer(path, **kwargs):
        assert Path(path).is_dir()
        with pytest.raises(FileExistsError):
            s2.write_cube(output, "32N", [item("b")])
        return create_store(path, **kwargs)

    monkeypatch.setattr(s2, "create_zarr_store", create_after_competing_writer)
    monkeypatch.setattr(s2, "synthetic_tile", lambda _: tile(setup_cube))
    s2.write_cube(output, "32N", [item("a")])
    root = zarr.open_group(output, mode="r")
    assert root["sample_id"][:].tolist() == ["a"]
    assert root.attrs["forge_links:status"] == "complete"
