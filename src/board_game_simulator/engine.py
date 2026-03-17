from __future__ import annotations

from .compat import require_pygame


class BaseGame:
    def __init__(self, title: str, board, fps: int = 60) -> None:
        self.title = title
        self.board = board
        self.fps = fps
        self.running = False
        self.selected_piece = None
        self.dragged_piece = None
        self._drag_origin: tuple[float, float] | None = None
        self._drag_grid_origin: tuple[int, int] | None = None
        self._drag_offset = (0.0, 0.0)

    def handle_event(self, event) -> None:
        pygame = require_pygame()

        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            piece = self.board.get_piece_at_point(event.pos)
            if piece is not None and getattr(piece, "draggable", False):
                self.dragged_piece = piece
                self.selected_piece = piece
                self._drag_origin = piece.position
                self._drag_grid_origin = piece.grid_position
                self._drag_offset = (
                    piece.position[0] - event.pos[0],
                    piece.position[1] - event.pos[1],
                )
                self.on_piece_clicked(piece)
            return

        if event.type == pygame.MOUSEMOTION and self.dragged_piece is not None:
            self.dragged_piece.move_to(
                (
                    event.pos[0] + self._drag_offset[0],
                    event.pos[1] + self._drag_offset[1],
                )
            )
            return

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.dragged_piece is not None:
            piece = self.dragged_piece
            accepted = self.on_piece_dropped(
                piece,
                event.pos,
                self._drag_origin,
                self._drag_grid_origin,
            )
            if not accepted and self._drag_origin is not None:
                piece.move_to(self._drag_origin)
                piece.grid_position = self._drag_grid_origin
            self.dragged_piece = None
            self._drag_origin = None
            self._drag_grid_origin = None

    def on_piece_clicked(self, piece) -> None:
        return None

    def on_piece_dropped(
        self,
        piece,
        point: tuple[float, float],
        origin: tuple[float, float] | None,
        origin_grid: tuple[int, int] | None,
    ) -> bool:
        grid = self.board.get_grid_at_point(point)
        if grid is None:
            piece.detach_from_grid()
            return True
        coordinate = grid.cell_at_point(point)
        if coordinate is None:
            return False
        piece.place_on_grid(grid, coordinate)
        return True

    def update(self, dt: float) -> None:
        return None

    def draw_overlay(self, surface) -> None:
        return None

    def render(self, surface) -> None:
        self.board.render(surface)
        self.draw_overlay(surface)

    def run(self) -> None:
        pygame = require_pygame()
        pygame.init()
        screen = pygame.display.set_mode((self.board.width, self.board.height))
        pygame.display.set_caption(self.title)
        clock = pygame.time.Clock()

        self.running = True
        while self.running:
            dt = clock.tick(self.fps) / 1000.0
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.render(screen)
            pygame.display.flip()

        pygame.quit()
