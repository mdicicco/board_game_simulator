from __future__ import annotations

from dataclasses import dataclass, field
from typing import Hashable

from .colors import BLACK, Color, GOLD, WHITE
from .compat import require_pygame


@dataclass
class PieceOverlay:
    kind: str = "outline"
    color: Color = WHITE
    text: str = ""
    width: int = 2
    font_size: int = 18


@dataclass
class GamePiece:
    name: str
    position: tuple[float, float] = (0.0, 0.0)
    size: tuple[int, int] = (48, 48)
    color: Color = WHITE
    shape: str = "circle"
    draggable: bool = True
    visible: bool = True
    snap_to_grid: bool = True
    overlays: list[PieceOverlay] = field(default_factory=list)
    grid_position: Hashable | None = None
    zone: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)
    selected: bool = False

    def bounds(self) -> tuple[float, float, float, float]:
        width, height = self.size
        x, y = self.position
        return (x - width / 2, y - height / 2, width, height)

    def contains_point(self, point: tuple[float, float]) -> bool:
        x, y, width, height = self.bounds()
        px, py = point
        return x <= px <= x + width and y <= py <= y + height

    def move_to(self, position: tuple[float, float]) -> None:
        self.position = position
        self.zone = None

    def offset(self, dx: float, dy: float) -> None:
        x, y = self.position
        self.position = (x + dx, y + dy)

    def place_on_grid(
        self,
        grid,
        coordinate: Hashable,
        snap_to_cell: bool | None = None,
    ) -> None:
        if not grid.contains_coordinate(coordinate):
            raise ValueError(f"Coordinate {coordinate} is outside the grid.")
        self.grid_position = coordinate
        if snap_to_cell if snap_to_cell is not None else self.snap_to_grid:
            self.position = grid.cell_center(coordinate)
        self.zone = None

    def detach_from_grid(self) -> None:
        self.grid_position = None

    def add_overlay(self, overlay: PieceOverlay) -> None:
        self.overlays.append(overlay)

    def clear_overlays(self) -> None:
        self.overlays.clear()

    def render(self, surface) -> None:
        if not self.visible:
            return

        pygame = require_pygame()
        x, y = self.position
        width, height = self.size
        rect = pygame.Rect(0, 0, width, height)
        rect.center = (round(x), round(y))

        if self.shape == "rect":
            pygame.draw.rect(surface, self.color.rgb(), rect, border_radius=8)
            pygame.draw.rect(surface, BLACK.rgb(), rect, width=2, border_radius=8)
        else:
            radius = min(width, height) // 2
            pygame.draw.circle(surface, self.color.rgb(), rect.center, radius)
            pygame.draw.circle(surface, BLACK.rgb(), rect.center, radius, width=2)

        if self.selected:
            if self.shape == "rect":
                pygame.draw.rect(
                    surface,
                    GOLD.rgb(),
                    rect.inflate(8, 8),
                    width=3,
                    border_radius=10,
                )
            else:
                radius = min(width, height) // 2 + 5
                pygame.draw.circle(surface, GOLD.rgb(), rect.center, radius, width=3)

        for overlay in self.overlays:
            if overlay.kind == "outline":
                if self.shape == "rect":
                    pygame.draw.rect(
                        surface,
                        overlay.color.rgb(),
                        rect.inflate(6, 6),
                        width=overlay.width,
                        border_radius=10,
                    )
                else:
                    radius = min(width, height) // 2 + 4
                    pygame.draw.circle(
                        surface,
                        overlay.color.rgb(),
                        rect.center,
                        radius,
                        width=overlay.width,
                    )
            elif overlay.kind == "label" and overlay.text:
                font = pygame.font.SysFont("arial", overlay.font_size, bold=True)
                text = font.render(overlay.text, True, overlay.color.rgb())
                text_rect = text.get_rect(center=rect.center)
                surface.blit(text, text_rect)
