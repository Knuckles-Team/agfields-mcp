"""Deterministic terrain derivations — pure functions, no I/O (FR-004).

Every function here is a deterministic map from sampled elevations to results:
identical inputs produce bit-identical outputs across runs (SC-004). Sampling
(itself bounded, over the keyless elevation point service) lives in the API
client layer; nothing in this module touches the network or the clock.

Grid convention: ``grid[row][col]`` with row 0 at the north edge (latitude
decreasing north->south) and col 0 at the west edge. D8 direction codes:
0=N, 1=NE, 2=E, 3=SE, 4=S, 5=SW, 6=W, 7=NW; ties break by code order.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from scion_sdk.exceptions import RefusalError

EARTH_RADIUS_M = 6_371_008.8  # mean Earth radius (IUGG)

# (direction code, row delta, col delta) — clockwise from north.
_D8_NEIGHBORS: tuple[tuple[int, int, int], ...] = (
    (0, -1, 0),
    (1, -1, 1),
    (2, 0, 1),
    (3, 1, 1),
    (4, 1, 0),
    (5, 1, -1),
    (6, 0, -1),
    (7, -1, -1),
)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in meters between two WGS84 points."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def check_grid(n_rows: int, n_cols: int, max_cells: int) -> None:
    """Refuse oversized grids before any I/O (FR-013)."""
    if n_rows < 2 or n_cols < 2:
        raise ValueError("grid must be at least 2x2")
    if n_rows * n_cols > max_cells:
        raise RefusalError(
            "bound_exceeded",
            f"grid of {n_rows}x{n_cols} exceeds the {max_cells}-cell bound; "
            "reduce the extent or increase spacing",
        )


def check_spacing(spacing_m: float, bounds: tuple[float, float]) -> None:
    lo, hi = bounds
    if not (lo <= spacing_m <= hi):
        raise ValueError(f"spacing {spacing_m} m outside allowed [{lo}, {hi}]")


def slope_percent(rise_m: float, run_m: float) -> float:
    if run_m <= 0:
        raise ValueError("run must be positive")
    return 100.0 * rise_m / run_m


def neighborhood_slope(
    center_m: float,
    north_m: float,
    south_m: float,
    east_m: float,
    west_m: float,
    spacing_m: float,
) -> dict[str, float]:
    """Steepest-descent slope + aspect from a 3x3 center neighborhood.

    Aspect is the compass direction of steepest descent (degrees clockwise
    from north), computed by central differences on the four arms.
    """
    dz_dy = (north_m - south_m) / (2 * spacing_m)  # + => north higher
    dz_dx = (east_m - west_m) / (2 * spacing_m)  # + => east higher
    # Gradient vector points uphill; aspect (downhill direction) is its negation.
    gx, gy = -dz_dx, -dz_dy
    magnitude = math.hypot(gx, gy)
    slope_pct = 100.0 * magnitude
    if magnitude == 0.0:
        aspect_deg = 0.0  # flat: north by convention, deterministic
    else:
        # math.atan2 gives angle from +x (east) CCW; convert to compass CW.
        aspect_deg = (math.degrees(math.atan2(gx, gy))) % 360.0
    return {
        "slope_percent": slope_pct,
        "slope_degrees": math.degrees(math.atan(magnitude)),
        "aspect_degrees": aspect_deg,
        "center_elevation_m": center_m,
    }


def profile_stats(
    distances_m: list[float], elevations_m: list[float]
) -> dict[str, float]:
    """Gain/loss/slope summary of a sampled line profile."""
    if len(distances_m) != len(elevations_m) or len(distances_m) < 2:
        raise ValueError("profile needs >= 2 matched (distance, elevation) samples")
    gain = loss = 0.0
    max_slope = 0.0
    for (d0, z0), (d1, z1) in zip(
        zip(distances_m, elevations_m, strict=True),
        zip(distances_m[1:], elevations_m[1:], strict=True),
        strict=False,  # intentional: consecutive pairs truncate the longer side by one
    ):
        run = d1 - d0
        if run <= 0:
            raise ValueError("profile distances must strictly increase")
        dz = z1 - z0
        if dz >= 0:
            gain += dz
        else:
            loss -= dz
        max_slope = max(max_slope, 100.0 * abs(dz) / run)
    length = distances_m[-1] - distances_m[0]
    mean_slope = (
        100.0 * (elevations_m[-1] - elevations_m[0]) / length if length > 0 else 0.0
    )
    return {
        "length_m": length,
        "gain_m": gain,
        "loss_m": loss,
        "max_slope_percent": max_slope,
        "mean_slope_percent": mean_slope,
        "min_elevation_m": min(elevations_m),
        "max_elevation_m": max(elevations_m),
        "samples": len(elevations_m),
    }


@dataclass
class FlowResult:
    directions: list[list[int | None]]
    accumulation: list[list[float]]
    sinks: list[dict[str, int]]

    def as_dict(self) -> dict[str, object]:
        return {
            "direction_codes": self.directions,
            "direction_legend": "0=N 1=NE 2=E 3=SE 4=S 5=SW 6=W 7=NW; null=no outflow",
            "accumulation": self.accumulation,
            "sinks": self.sinks,
        }


def d8_directions(grid: list[list[float]]) -> list[list[int | None]]:
    """Steepest-descent D8 direction per cell (None = no outflow / pit)."""
    rows, cols = len(grid), len(grid[0])
    directions: list[list[int | None]] = [[None] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            z = grid[r][c]
            best_code, best_drop = None, 0.0
            for code, dr, dc in _D8_NEIGHBORS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    drop = z - grid[nr][nc]
                    if drop > best_drop:
                        best_drop, best_code = drop, code
            directions[r][c] = best_code
    return directions


def flow_accumulation(
    grid: list[list[float]], directions: list[list[int | None]]
) -> list[list[float]]:
    """Contributing-cell counts, routed downhill (descending-elevation order,
    deterministic tie-break by row-major index)."""
    rows, cols = len(grid), len(grid[0])
    accum = [[1.0] * cols for _ in range(rows)]
    order = sorted(
        ((grid[r][c], r, c) for r in range(rows) for c in range(cols)),
        key=lambda t: (-t[0], t[1], t[2]),
    )
    for _z, r, c in order:
        code = directions[r][c]
        if code is None:
            continue
        dr, dc = _D8_NEIGHBORS[code][1], _D8_NEIGHBORS[code][2]
        accum[r + dr][c + dc] += accum[r][c]
    return accum


def find_sinks(
    grid: list[list[float]], directions: list[list[int | None]]
) -> list[dict[str, int]]:
    """Cells with no outflow that are not local maxima (pond candidates).

    A no-outflow cell whose every neighbor is at or below it is a peak, not a
    sink; sinks are the closed depressions water would pond in.
    """
    rows, cols = len(grid), len(grid[0])
    sinks: list[dict[str, int]] = []
    for r in range(rows):
        for c in range(cols):
            if directions[r][c] is not None:
                continue
            z = grid[r][c]
            has_higher_neighbor = False
            for _, dr, dc in _D8_NEIGHBORS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] > z:
                    has_higher_neighbor = True
                    break
            if has_higher_neighbor:
                sinks.append({"row": r, "col": c, "elevation_m": z})
    return sinks


def flow_analysis(grid: list[list[float]]) -> FlowResult:
    directions = d8_directions(grid)
    return FlowResult(
        directions=directions,
        accumulation=flow_accumulation(grid, directions),
        sinks=find_sinks(grid, directions),
    )


def cut_fill(
    grid: list[list[float]],
    target_elevation_m: float,
    cell_size_m: float,
) -> dict[str, float]:
    """Earthwork volumes to grade a grid to a target surface (prismoidal
    without slope correction — deterministic and documented)."""
    if cell_size_m <= 0:
        raise ValueError("cell_size_m must be positive")
    cell_area_m2 = cell_size_m * cell_size_m
    cut = fill = 0.0
    graded = 0
    for row in grid:
        for z in row:
            delta = z - target_elevation_m
            if delta > 0:
                cut += delta * cell_area_m2
            elif delta < 0:
                fill += (-delta) * cell_area_m2
            else:
                graded += 1
    return {
        "cut_m3": cut,
        "fill_m3": fill,
        "net_m3": cut - fill,
        "at_grade_cells": graded,
        "cells": sum(len(row) for row in grid),
    }
