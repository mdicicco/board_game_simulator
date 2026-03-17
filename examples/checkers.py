from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from board_game_simulator import (  # noqa: E402
    BLACK,
    Board,
    CREAM,
    GOLD,
    RED,
    BaseGame,
    GamePiece,
    Grid,
    PieceOverlay,
    Player,
)
from board_game_simulator.colors import Color  # noqa: E402
from board_game_simulator.compat import require_pygame  # noqa: E402


@dataclass(frozen=True)
class CheckersMove:
    destination: tuple[int, int]
    captured: tuple[int, int] | None = None


class CheckersGame(BaseGame):
    def __init__(self) -> None:
        board = Board(
            width=960,
            height=760,
            left_buffer=160,
            right_buffer=160,
            top_buffer=60,
            bottom_buffer=60,
            play_surface_color=Color.from_hex("#486F52"),
            buffer_color=Color.from_hex("#D9D1BC"),
        )
        board.get_zone("left").label = "Black Graveyard"
        board.get_zone("right").label = "Red Graveyard"
        board.get_zone("top").label = "Checkers"
        board.get_zone("bottom").label = "Controls"

        grid = Grid(
            shape="square",
            rows=8,
            cols=8,
            cell_size=80,
            origin=(board.play_rect[0], board.play_rect[1]),
            primary_color=CREAM,
            secondary_color=Color.from_hex("#7A5036"),
            line_color=BLACK,
        )
        board.add_grid(grid)

        super().__init__("Board Game Simulator: Checkers", board)
        self.grid = grid
        self.players = {
            "Red": Player("Red"),
            "Black": Player("Black"),
        }
        self.current_player = "Red"
        self.winner: str | None = None
        self.status_message = "Drag a piece diagonally to move."
        self._build_starting_position()

    def _build_starting_position(self) -> None:
        for row in range(3):
            for col in range(8):
                if (row + col) % 2 == 1:
                    self._create_piece("Red", (row, col))
        for row in range(5, 8):
            for col in range(8):
                if (row + col) % 2 == 1:
                    self._create_piece("Black", (row, col))

    def _create_piece(self, player_name: str, coordinate: tuple[int, int]) -> GamePiece:
        color = RED if player_name == "Red" else BLACK
        piece = GamePiece(
            name=f"{player_name}-{coordinate[0]}-{coordinate[1]}",
            size=(58, 58),
            color=color,
            shape="circle",
            draggable=True,
            metadata={"player": player_name, "king": False},
        )
        piece.place_on_grid(self.grid, coordinate)
        self.players[player_name].add_to_hand(piece)
        self.board.add_piece(piece)
        return piece

    def active_pieces(self) -> list[GamePiece]:
        return [
            piece
            for player in self.players.values()
            for piece in player.hand
            if isinstance(piece, GamePiece)
        ]

    def clear_selection(self) -> None:
        for piece in self.active_pieces():
            piece.selected = False

    def opponent(self, player_name: str) -> str:
        return "Black" if player_name == "Red" else "Red"

    def is_dark_square(self, coordinate: tuple[int, int]) -> bool:
        row, col = coordinate
        return (row + col) % 2 == 1

    def piece_owner(self, piece: GamePiece) -> str:
        return str(piece.metadata["player"])

    def update_piece_markers(self, piece: GamePiece) -> None:
        piece.overlays = [overlay for overlay in piece.overlays if overlay.kind != "label"]
        if piece.metadata.get("king"):
            piece.add_overlay(PieceOverlay(kind="label", text="K", color=GOLD, font_size=22))

    def occupied_piece(self, coordinate: tuple[int, int]) -> GamePiece | None:
        for piece in self.active_pieces():
            if piece.grid_position == coordinate:
                return piece
        return None

    def capture_moves_for_piece(self, piece: GamePiece) -> list[CheckersMove]:
        moves: list[CheckersMove] = []
        row, col = piece.grid_position or (-1, -1)
        player = self.piece_owner(piece)
        directions = [-1, 1] if piece.metadata.get("king") else ([1] if player == "Red" else [-1])
        for row_delta in directions:
            for col_delta in (-1, 1):
                middle = (row + row_delta, col + col_delta)
                destination = (row + 2 * row_delta, col + 2 * col_delta)
                middle_piece = self.occupied_piece(middle)
                if (
                    self.grid.contains_coordinate(destination)
                    and self.occupied_piece(destination) is None
                    and middle_piece is not None
                    and self.piece_owner(middle_piece) != player
                ):
                    moves.append(CheckersMove(destination=destination, captured=middle))
        return moves

    def legal_moves_for_piece(self, piece: GamePiece) -> list[CheckersMove]:
        if self.winner or piece.grid_position is None:
            return []
        if self.piece_owner(piece) != self.current_player:
            return []

        forced_captures = [
            capture
            for active_piece in self.active_pieces()
            if self.piece_owner(active_piece) == self.current_player
            for capture in self.capture_moves_for_piece(active_piece)
        ]
        piece_captures = self.capture_moves_for_piece(piece)
        if forced_captures:
            return piece_captures

        row, col = piece.grid_position
        player = self.piece_owner(piece)
        directions = [-1, 1] if piece.metadata.get("king") else ([1] if player == "Red" else [-1])
        moves: list[CheckersMove] = []
        for row_delta in directions:
            for col_delta in (-1, 1):
                destination = (row + row_delta, col + col_delta)
                if self.grid.contains_coordinate(destination) and self.occupied_piece(destination) is None:
                    moves.append(CheckersMove(destination=destination))
        return moves

    def has_any_moves(self, player_name: str) -> bool:
        original_player = self.current_player
        self.current_player = player_name
        try:
            return any(
                self.legal_moves_for_piece(piece)
                for piece in self.active_pieces()
                if self.piece_owner(piece) == player_name
            )
        finally:
            self.current_player = original_player

    def on_piece_clicked(self, piece) -> None:
        self.clear_selection()
        if self.winner or self.piece_owner(piece) != self.current_player:
            return
        piece.selected = True

    def capture_piece(self, piece: GamePiece) -> None:
        owner = self.piece_owner(piece)
        player = self.players[owner]
        player.hand.remove(piece)
        player.send_to_graveyard(piece)
        piece.draggable = False
        piece.size = (34, 34)
        zone_name = "right" if owner == "Red" else "left"
        self.board.move_piece_to_zone(piece, zone_name, len(player.graveyard) - 1)

    def evaluate_winner(self) -> None:
        for player_name, player in self.players.items():
            if not player.hand:
                self.winner = self.opponent(player_name)
                return
        if not self.has_any_moves(self.opponent(self.current_player)):
            self.winner = self.current_player

    def finish_turn(self) -> None:
        self.clear_selection()
        self.evaluate_winner()
        if self.winner:
            self.status_message = f"{self.winner} wins."
            return
        self.current_player = self.opponent(self.current_player)
        self.status_message = f"{self.current_player} to move."

    def on_piece_dropped(
        self,
        piece,
        point: tuple[float, float],
        origin: tuple[float, float] | None,
        origin_grid: tuple[int, int] | None,
    ) -> bool:
        if self.winner or self.piece_owner(piece) != self.current_player:
            return False

        destination = self.grid.cell_at_point(point)
        if destination is None or not self.is_dark_square(destination):
            return False

        move = next(
            (candidate for candidate in self.legal_moves_for_piece(piece) if candidate.destination == destination),
            None,
        )
        if move is None:
            self.status_message = "Illegal move."
            return False

        piece.place_on_grid(self.grid, move.destination)
        if move.captured is not None:
            captured_piece = self.occupied_piece(move.captured)
            if captured_piece is not None:
                self.capture_piece(captured_piece)

        row, _ = move.destination
        if (self.piece_owner(piece) == "Red" and row == 7) or (
            self.piece_owner(piece) == "Black" and row == 0
        ):
            piece.metadata["king"] = True
            self.update_piece_markers(piece)

        follow_up_captures = self.capture_moves_for_piece(piece) if move.captured is not None else []
        if move.captured is not None and follow_up_captures:
            self.clear_selection()
            piece.selected = True
            self.status_message = "Capture again with the same piece."
            return True

        self.finish_turn()
        return True

    def draw_overlay(self, surface) -> None:
        pygame = require_pygame()
        font = pygame.font.SysFont("arial", 22, bold=True)
        small_font = pygame.font.SysFont("arial", 18)

        turn_text = self.winner or self.current_player
        header = font.render(f"Turn: {turn_text}", True, BLACK.rgb())
        status = small_font.render(self.status_message, True, BLACK.rgb())
        controls = small_font.render("Drag pieces. Captures are mandatory.", True, BLACK.rgb())

        surface.blit(header, (16, 16))
        surface.blit(status, (16, self.board.height - 38))
        surface.blit(controls, (self.board.width - 300, self.board.height - 38))


if __name__ == "__main__":
    CheckersGame().run()
