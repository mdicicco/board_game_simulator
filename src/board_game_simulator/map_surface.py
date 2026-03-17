from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Hashable, Iterable

from .colors import BLACK, Color
from .compat import require_pygame
from .grid import point_in_polygon

Point = tuple[float, float]


@dataclass
class MapRegion:
    key: str
    name: str
    polygon: tuple[Point, ...]
    center: Point
    neighbors: tuple[str, ...] = ()
    fill_color: Color | None = None
    line_color: Color | None = None
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass
class MapSurface:
    regions: list[MapRegion]
    origin: Point = (0.0, 0.0)
    size: tuple[int, int] | None = None
    source_size: tuple[int, int] | None = None
    overlay_image_path: str | None = None
    line_color: Color = BLACK
    line_width: int = 2
    show_region_labels: bool = False
    label_color: Color = BLACK

    def __post_init__(self) -> None:
        self._region_lookup = {region.key: region for region in self.regions}
        self._overlay_cache = None
        self._overlay_cache_size = None

    def iter_coordinates(self) -> Iterable[str]:
        for region in self.regions:
            yield region.key

    def contains_coordinate(self, coordinate: Hashable | None) -> bool:
        return isinstance(coordinate, str) and coordinate in self._region_lookup

    def region(self, coordinate: str) -> MapRegion:
        return self._region_lookup[coordinate]

    def _base_size(self) -> tuple[int, int]:
        if self.source_size is not None:
            return self.source_size

        if self.overlay_image_path:
            pygame = require_pygame()
            image = pygame.image.load(str(self.overlay_image_path))
            return image.get_size()

        max_x = max(point[0] for region in self.regions for point in region.polygon)
        max_y = max(point[1] for region in self.regions for point in region.polygon)
        return (round(max_x), round(max_y))

    def _target_size(self) -> tuple[int, int]:
        return self.size or self._base_size()

    def _scale_factors(self) -> tuple[float, float]:
        base_width, base_height = self._base_size()
        target_width, target_height = self._target_size()
        return (target_width / base_width, target_height / base_height)

    def _to_world(self, point: Point) -> Point:
        scale_x, scale_y = self._scale_factors()
        return (
            self.origin[0] + point[0] * scale_x,
            self.origin[1] + point[1] * scale_y,
        )

    def cell_center(self, coordinate: str) -> Point:
        return self._to_world(self.region(coordinate).center)

    def cell_polygon(self, coordinate: str) -> tuple[Point, ...]:
        return tuple(self._to_world(point) for point in self.region(coordinate).polygon)

    def cell_at_point(self, point: Point) -> str | None:
        for region in self.regions:
            if point_in_polygon(point, self.cell_polygon(region.key)):
                return region.key
        return None

    def snap_point(self, point: Point) -> Point | None:
        coordinate = self.cell_at_point(point)
        return self.cell_center(coordinate) if coordinate is not None else None

    def piece_at(self, coordinate: Hashable, pieces: Iterable[object]) -> object | None:
        for piece in pieces:
            if getattr(piece, "grid_position", None) == coordinate:
                return piece
        return None

    def is_occupied(self, coordinate: Hashable, pieces: Iterable[object]) -> bool:
        return self.piece_at(coordinate, pieces) is not None

    def _overlay_surface(self):
        if self.overlay_image_path is None:
            return None

        pygame = require_pygame()
        target_size = self._target_size()
        image_path = str(Path(self.overlay_image_path))
        if self._overlay_cache is None or self._overlay_cache_size != target_size:
            image = pygame.image.load(image_path)
            self._overlay_cache = pygame.transform.smoothscale(image, target_size)
            self._overlay_cache_size = target_size
        return self._overlay_cache

    def render(self, surface) -> None:
        pygame = require_pygame()
        overlay = self._overlay_surface()
        if overlay is not None:
            surface.blit(overlay, self.origin)

        alpha_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for region in self.regions:
            polygon = self.cell_polygon(region.key)
            if region.fill_color is not None:
                pygame.draw.polygon(alpha_surface, region.fill_color.to_tuple(), polygon)
        surface.blit(alpha_surface, (0, 0))

        for region in self.regions:
            polygon = self.cell_polygon(region.key)
            pygame.draw.polygon(
                surface,
                (region.line_color or self.line_color).rgb(),
                polygon,
                width=self.line_width,
            )

        if self.show_region_labels:
            font = pygame.font.SysFont("arial", 14, bold=True)
            for region in self.regions:
                label = font.render(region.name, True, self.label_color.rgb())
                label_rect = label.get_rect(center=self.cell_center(region.key))
                surface.blit(label, label_rect)
