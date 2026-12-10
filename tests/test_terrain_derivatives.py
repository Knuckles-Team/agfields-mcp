"""Terrain derivative unit tests — pure functions on synthetic grids (row R004).

SC-004: identical sampled grids produce bit-identical results across runs.
"""

from __future__ import annotations

import pytest
from helpers import RequestCatcher, build_api, refusing_responder
from scion_sdk.exceptions import RefusalError

from agfields_mcp import config, terrain

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R004")


def _bowl() -> list[list[float]]:
    grid = [[5.0] * 5 for _ in range(5)]
    for r in range(1, 4):
        for c in range(1, 4):
            grid[r][c] = 3.0
    grid[2][2] = 1.0
    return grid


def test_d8_directions_on_synthetic_surface():
    # One high cell with a unique steepest descent (south, into the pit):
    # D8 code 4 = S (codes run clockwise from north: 0=N ... 4=S).
    grid = [
        [1.0, 1.0, 1.0],
        [1.0, 9.0, 1.0],
        [1.0, 0.0, 1.0],
    ]
    directions = terrain.d8_directions(grid)
    assert directions[1][1] == 4
    # The pit and the flat shelf have no strict descent (None = no outflow).
    assert directions[2][1] is None
    assert directions[0][0] is None
    # A flat surface has no strict descent anywhere: every cell is a no-outflow cell.
    flat = [[2.0] * 3 for _ in range(3)]
    assert all(code is None for row in terrain.d8_directions(flat) for code in row)


def test_accumulation_and_sink_detection():
    grid = _bowl()
    result = terrain.flow_analysis(grid)
    # Every one of the 25 cells drains into the single pit.
    assert result.accumulation[2][2] == 25.0
    assert result.sinks == [{"row": 2, "col": 2, "elevation_m": 1.0}]
    # A local maximum is not a sink: it has outflow, so it is never reported.
    peak = [[0.0, 0.0, 0.0], [0.0, 9.0, 0.0], [0.0, 0.0, 0.0]]
    peak_result = terrain.flow_analysis(peak)
    assert peak_result.directions[1][1] is not None
    assert not any(s["row"] == 1 and s["col"] == 1 for s in peak_result.sinks)
    # A perfectly flat surface has no closed depressions and no outflow.
    flat = terrain.flow_analysis([[2.0] * 3 for _ in range(3)])
    assert flat.sinks == []
    assert all(code is None for row in flat.directions for code in row)


def test_cut_fill_volumes():
    flat_high = [[10.0, 10.0], [10.0, 10.0]]
    result = terrain.cut_fill(flat_high, target_elevation_m=0.0, cell_size_m=10.0)
    assert result == {
        "cut_m3": 4000.0,
        "fill_m3": 0.0,
        "net_m3": 4000.0,
        "at_grade_cells": 0,
        "cells": 4,
    }
    mixed = [[5.0, -5.0], [0.0, 0.0]]
    mixed_result = terrain.cut_fill(mixed, target_elevation_m=0.0, cell_size_m=1.0)
    assert mixed_result["cut_m3"] == 5.0
    assert mixed_result["fill_m3"] == 5.0
    assert mixed_result["net_m3"] == 0.0
    assert mixed_result["at_grade_cells"] == 2


def test_derivatives_are_deterministic():
    grid = _bowl()
    first = terrain.flow_analysis(grid).as_dict()
    second = terrain.flow_analysis(grid).as_dict()
    assert first == second
    assert terrain.cut_fill(grid, 3.0, 25.0) == terrain.cut_fill(grid, 3.0, 25.0)


def test_profile_stats_rejects_unsorted_distances():
    with pytest.raises(ValueError):
        terrain.profile_stats([0.0, 0.0], [0.0, 1.0])  # run must strictly increase
    with pytest.raises(ValueError):
        terrain.profile_stats([10.0], [1.0])  # fewer than two samples
    stats = terrain.profile_stats([0.0, 10.0, 20.0], [0.0, 5.0, 3.0])
    assert stats["gain_m"] == 5.0
    assert stats["loss_m"] == 2.0
    assert stats["max_slope_percent"] == 50.0
    assert stats["samples"] == 3


def test_grid_sample_refuses_oversized_bbox():
    """Bound enforcement happens before any I/O (FR-013)."""
    catcher = RequestCatcher(refusing_responder("grid sampling escaped the bound"))
    api = build_api(catcher)
    with pytest.raises(RefusalError) as error:
        api.terrain_grid_sample(
            north=36.0, west=-91.0, south=35.0, east=-90.0, spacing_m=10.0
        )
    assert error.value.reason == "bound_exceeded"
    assert catcher.count == 0


def test_spacing_bounds_refused():
    catcher = RequestCatcher(refusing_responder("spacing request escaped"))
    api = build_api(catcher)
    with pytest.raises(ValueError):
        api.terrain_grid_sample(35.5, -90.5, 35.4, -90.4, spacing_m=0.5)
    with pytest.raises(ValueError):
        api.terrain_slope_at_point(
            35.3, -90.1, spacing_m=config.GRID_SPACING_M_BOUNDS[1] + 1
        )
    assert catcher.count == 0
