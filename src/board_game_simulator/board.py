from __future__ import annotations

from dataclasses import dataclass, field

from .colors import BLACK, FOREST, Color, LIGHT_GRAY, WHITE


@dataclass
class BufferZone:
    name: str
    rect: tuple[int, int, int, int]
    label: str
    background_color: Color = LIGHT_GRAY
    label_color: Color = BLACK


@dataclass
class Board:
    width: int = 960
    height: int = 720
    left_buffer: int = 120
    right_buffer: int = 120
    top_buffer: int = 80
    bottom_buffer: int = 80
    background_color: Color = WHITE
    play_surface_color: Color = FOREST
    buffer_color: Color = LIGHT_GRAY
    grids: list[object] = field(default_factory=list)
    pieces: list[object] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.play_rect = (
            self.left_buffer,
            self.top_buffer,
            self.width - self.left_buffer - self.right_buffer,
            self.height - self.top_buffer - self.bottom_buffer,
        )
        self.zones: dict[str, BufferZone] = {
            "top": BufferZone(
                "top",
                (0, 0, self.width, self.top_buffer),
                "Top Buffer",
                self.buffer_color,
            ),
            "bottom": BufferZone(
                "bottom",
                (0, self.height - self.bottom_buffer, self.width, self.bottom_buffer),
                "Bottom Buffer",
                self.buffer_color,
            ),
            "left": BufferZone(
                "left",
                (0, self.top_buffer, self.left_buffer, self.play_rect[3]),
                "Left Buffer",
                self.buffer_color,
            ),
            "right": BufferZone(
                "right",
                (
                    self.width - self.right_buffer,
                    self.top_buffer,
                    self.right_buffer,
                    self.play_rect[3],
                ),
                "Right Buffer",
                self.buffer_color,
            ),
        }

    def add_grid(self, grid) -> None:
        self.grids.append(grid)

    def add_surface(self, surface) -> None:
        self.add_grid(surface)

    def add_piece(self, piece) -> None:
        if piece not in self.pieces:
            self.pieces.append(piece)

    def remove_piece(self, piece) -> None:
        if piece in self.pieces:
            self.pieces.remove(piece)

    def get_zone(self, name: str) -> BufferZone:
        return self.zones[name]

    def get_grid_at_point(self, point: tuple[float, float]):
        for grid in reversed(self.grids):
            if grid.cell_at_point(point) is not None:
                return grid
        return None

    def get_surface_at_point(self, point: tuple[float, float]):
        return self.get_grid_at_point(point)

    def get_piece_at_point(self, point: tuple[float, float]):
        for piece in reversed(self.pieces):
            if getattr(piece, "visible", True) and piece.contains_point(point):
                return piece
        return None

    def pieces_in_zone(self, zone_name: str) -> list[object]:
        return [piece for piece in self.pieces if getattr(piece, "zone", None) == zone_name]

    def zone_anchor(self, zone_name: str, index: int = 0) -> tuple[float, float]:
        zone = self.get_zone(zone_name)
        x, y, width, height = zone.rect
        spacing = 62
        columns = max(1, width // spacing)
        col = index % columns
        row = index // columns
        return (
            x + 24 + col * spacing,
            y + 24 + row * spacing,
        )

    def move_piece_to_zone(self, piece, zone_name: str, index: int | None = None) -> None:
        if index is None:
            index = len(self.pieces_in_zone(zone_name))
        piece.detach_from_grid()
        piece.move_to(self.zone_anchor(zone_name, index))
        piece.zone = zone_name

    def render(self, surface) -> None:
        from .compat import require_pygame

        pygame = require_pygame()
        surface.fill(self.background_color.rgb())

        play_rect = pygame.Rect(self.play_rect)
        pygame.draw.rect(surface, self.play_surface_color.rgb(), play_rect)
        pygame.draw.rect(surface, BLACK.rgb(), play_rect, width=2)

        font = pygame.font.SysFont("arial", 18, bold=True)
        for zone in self.zones.values():
            rect = pygame.Rect(zone.rect)
            pygame.draw.rect(surface, zone.background_color.rgb(), rect)
            pygame.draw.rect(surface, BLACK.rgb(), rect, width=1)
            label = font.render(zone.label, True, zone.label_color.rgb())
            label_rect = label.get_rect(midtop=(rect.centerx, rect.top + 6))
            surface.blit(label, label_rect)

        for grid in self.grids:
            grid.render(surface)

        for piece in self.pieces:
            piece.render(surface)
