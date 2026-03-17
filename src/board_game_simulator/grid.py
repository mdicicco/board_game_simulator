from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Literal

from .colors import BLACK, CREAM, Color, SAND
from .compat import require_pygame

GridShape = Literal["square", "triangle", "hex"]
Coordinate = tuple[int, int]
Point = tuple[float, float]


def point_in_polygon(point: Point, polygon: tuple[Point, ...]) -> bool:
    x, y = point
    inside = False
    j = len(polygon) - 1
    for i, (xi, yi) in enumerate(polygon):
        xj, yj = polygon[j]
        intersects = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


@dataclass(frozen=True)
class GridCell:
    coordinate: Coordinate
    center: Point
    polygon: tuple[Point, ...]
    fill_color: Color
    line_color: Color


@dataclass
class Grid:
    shape: GridShape
    rows: int
    cols: int
    cell_size: int
    origin: Point = (0.0, 0.0)
    primary_color: Color = CREAM
    secondary_color: Color = SAND
    line_color: Color = BLACK
    line_width: int = 1
    show_coordinates: bool = False

    def iter_coordinates(self) -> Iterable[Coordinate]:
        for row in range(self.rows):
            for col in range(self.cols):
                yield (row, col)

    def contains_coordinate(self, coordinate: Coordinate | None) -> bool:
        if coordinate is None:
            return False
        row, col = coordinate
        return 0 <= row < self.rows and 0 <= col < self.cols

    def cell_color(self, coordinate: Coordinate) -> Color:
        row, col = coordinate
        return self.primary_color if (row + col) % 2 == 0 else self.secondary_color

    def cell_center(self, coordinate: Coordinate) -> Point:
        if not self.contains_coordinate(coordinate):
            raise ValueError(f"Coordinate {coordinate} is outside the grid.")

        row, col = coordinate
        origin_x, origin_y = self.origin

        if self.shape == "square":
            return (
                origin_x + (col + 0.5) * self.cell_size,
                origin_y + (row + 0.5) * self.cell_size,
            )

        if self.shape == "triangle":
            return (
                origin_x + (col + 0.5) * self.cell_size,
                origin_y + (row + 0.5) * self.cell_size,
            )

        hex_width = math.sqrt(3) * self.cell_size
        return (
            origin_x + hex_width * (col + 0.5 * (row % 2) + 0.5),
            origin_y + self.cell_size * (1.5 * row + 1.0),
        )

    def cell_polygon(self, coordinate: Coordinate) -> tuple[Point, ...]:
        center_x, center_y = self.cell_center(coordinate)
        row, col = coordinate

        if self.shape == "square":
            half = self.cell_size / 2
            return (
                (center_x - half, center_y - half),
                (center_x + half, center_y - half),
                (center_x + half, center_y + half),
                (center_x - half, center_y + half),
            )

        if self.shape == "triangle":
            half = self.cell_size / 2
            if (row + col) % 2 == 0:
                return (
                    (center_x - half, center_y + half),
                    (center_x + half, center_y + half),
                    (center_x, center_y - half),
                )
            return (
                (center_x - half, center_y - half),
                (center_x + half, center_y - half),
                (center_x, center_y + half),
            )

        points: list[Point] = []
        for angle in range(0, 360, 60):
            radians = math.radians(angle - 30)
            points.append(
                (
                    center_x + self.cell_size * math.cos(radians),
                    center_y + self.cell_size * math.sin(radians),
                )
            )
        return tuple(points)

    def iter_cells(self) -> Iterable[GridCell]:
        for coordinate in self.iter_coordinates():
            yield GridCell(
                coordinate=coordinate,
                center=self.cell_center(coordinate),
                polygon=self.cell_polygon(coordinate),
                fill_color=self.cell_color(coordinate),
                line_color=self.line_color,
            )

    def cell_at_point(self, point: Point) -> Coordinate | None:
        for cell in self.iter_cells():
            if point_in_polygon(point, cell.polygon):
                return cell.coordinate
        return None

    def snap_point(self, point: Point) -> Point | None:
        coordinate = self.cell_at_point(point)
        return self.cell_center(coordinate) if coordinate is not None else None

    def piece_at(self, coordinate: Coordinate, pieces: Iterable[object]) -> object | None:
        for piece in pieces:
            if getattr(piece, "grid_position", None) == coordinate:
                return piece
        return None

    def is_occupied(self, coordinate: Coordinate, pieces: Iterable[object]) -> bool:
        return self.piece_at(coordinate, pieces) is not None

    def pixel_bounds(self) -> tuple[float, float, float, float]:
        origin_x, origin_y = self.origin
        if self.shape in {"square", "triangle"}:
            return (
                origin_x,
                origin_y,
                self.cols * self.cell_size,
                self.rows * self.cell_size,
            )

        hex_width = math.sqrt(3) * self.cell_size
        width = hex_width * (self.cols + 0.5)
        height = self.cell_size * (1.5 * max(self.rows - 1, 0) + 2)
        return (origin_x, origin_y, width, height)

    def render(self, surface) -> None:
        pygame = require_pygame()
        for cell in self.iter_cells():
            pygame.draw.polygon(surface, cell.fill_color.rgb(), cell.polygon)
            pygame.draw.polygon(
                surface,
                cell.line_color.rgb(),
                cell.polygon,
                width=self.line_width,
            )

        if self.show_coordinates:
            font = pygame.font.SysFont("arial", 14)
            for cell in self.iter_cells():
                label = font.render(str(cell.coordinate), True, self.line_color.rgb())
                label_rect = label.get_rect(center=cell.center)
                surface.blit(label, label_rect)
