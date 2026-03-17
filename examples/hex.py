from __future__ import annotations

from collections import deque
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from board_game_simulator import BLACK, BLUE, Board, GamePiece, Grid, Player, RED  # noqa: E402
from board_game_simulator.colors import Color  # noqa: E402
from board_game_simulator.compat import require_pygame  # noqa: E402
from board_game_simulator.engine import BaseGame  # noqa: E402


class HexGame(BaseGame):
    def __init__(self, size: int = 7) -> None:
        board = Board(
            width=980,
            height=820,
            left_buffer=110,
            right_buffer=110,
            top_buffer=90,
            bottom_buffer=90,
            play_surface_color=Color.from_hex("#F0E4C8"),
            buffer_color=Color.from_hex("#D6CAB1"),
        )
        board.get_zone("left").label = "Red connects left-right"
        board.get_zone("right").label = "Blue connects top-bottom"
        board.get_zone("top").label = "Hex"
        board.get_zone("bottom").label = "Click an empty cell"

        grid = Grid(
            shape="hex",
            rows=size,
            cols=size,
            cell_size=50,
            origin=(board.play_rect[0] + 20, board.play_rect[1] + 18),
            primary_color=Color.from_hex("#EEE0BC"),
            secondary_color=Color.from_hex("#E8D5AC"),
            line_color=BLACK,
        )
        board.add_grid(grid)

        super().__init__("Board Game Simulator: Hex", board)
        self.grid = grid
        self.players = {
            "Blue": Player("Blue"),
            "Red": Player("Red"),
        }
        self.current_player = "Blue"
        self.winner: str | None = None
        self.status_message = "Blue starts. Claim a hex."

    def active_pieces(self) -> list[GamePiece]:
        return [
            piece
            for player in self.players.values()
            for piece in player.hand
            if isinstance(piece, GamePiece)
        ]

    def occupied_piece(self, coordinate: tuple[int, int]) -> GamePiece | None:
        for piece in self.active_pieces():
            if piece.grid_position == coordinate:
                return piece
        return None

    def piece_owner(self, piece: GamePiece) -> str:
        return str(piece.metadata["player"])

    def opponent(self, player_name: str) -> str:
        return "Red" if player_name == "Blue" else "Blue"

    def create_piece(self, player_name: str, coordinate: tuple[int, int]) -> GamePiece:
        piece = GamePiece(
            name=f"{player_name}-{coordinate[0]}-{coordinate[1]}",
            size=(58, 58),
            color=BLUE if player_name == "Blue" else RED,
            shape="circle",
            draggable=False,
            metadata={"player": player_name},
        )
        piece.place_on_grid(self.grid, coordinate)
        self.players[player_name].add_to_hand(piece)
        self.board.add_piece(piece)
        return piece

    def neighbors(self, coordinate: tuple[int, int]) -> list[tuple[int, int]]:
        row, col = coordinate
        deltas = (
            [(-1, -1), (-1, 0), (0, -1), (0, 1), (1, -1), (1, 0)]
            if row % 2 == 0
            else [(-1, 0), (-1, 1), (0, -1), (0, 1), (1, 0), (1, 1)]
        )
        neighbors: list[tuple[int, int]] = []
        for row_delta, col_delta in deltas:
            candidate = (row + row_delta, col + col_delta)
            if self.grid.contains_coordinate(candidate):
                neighbors.append(candidate)
        return neighbors

    def check_winner(self, player_name: str) -> bool:
        owned = {
            piece.grid_position
            for piece in self.active_pieces()
            if self.piece_owner(piece) == player_name and piece.grid_position is not None
        }
        if not owned:
            return False

        frontier = deque()
        visited: set[tuple[int, int]] = set()
        if player_name == "Blue":
            for col in range(self.grid.cols):
                coordinate = (0, col)
                if coordinate in owned:
                    frontier.append(coordinate)
                    visited.add(coordinate)
            target_row = self.grid.rows - 1
            while frontier:
                current = frontier.popleft()
                if current[0] == target_row:
                    return True
                for neighbor in self.neighbors(current):
                    if neighbor in owned and neighbor not in visited:
                        visited.add(neighbor)
                        frontier.append(neighbor)
            return False

        for row in range(self.grid.rows):
            coordinate = (row, 0)
            if coordinate in owned:
                frontier.append(coordinate)
                visited.add(coordinate)
        target_col = self.grid.cols - 1
        while frontier:
            current = frontier.popleft()
            if current[1] == target_col:
                return True
            for neighbor in self.neighbors(current):
                if neighbor in owned and neighbor not in visited:
                    visited.add(neighbor)
                    frontier.append(neighbor)
        return False

    def play_move(self, coordinate: tuple[int, int]) -> bool:
        if self.winner or self.occupied_piece(coordinate) is not None:
            return False

        self.create_piece(self.current_player, coordinate)
        if self.check_winner(self.current_player):
            self.winner = self.current_player
            self.status_message = f"{self.current_player} wins."
            return True

        self.current_player = self.opponent(self.current_player)
        self.status_message = f"{self.current_player} to move."
        return True

    def handle_event(self, event) -> None:
        pygame = require_pygame()
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            coordinate = self.grid.cell_at_point(event.pos)
            if coordinate is not None:
                self.play_move(coordinate)
            return

    def draw_overlay(self, surface) -> None:
        pygame = require_pygame()
        font = pygame.font.SysFont("arial", 22, bold=True)
        small_font = pygame.font.SysFont("arial", 18)

        title = font.render(f"Turn: {self.winner or self.current_player}", True, BLACK.rgb())
        status = small_font.render(self.status_message, True, BLACK.rgb())
        goal = small_font.render(
            "Blue connects top-bottom. Red connects left-right.",
            True,
            BLACK.rgb(),
        )

        surface.blit(title, (20, 18))
        surface.blit(status, (20, self.board.height - 36))
        surface.blit(goal, (self.board.width - 394, self.board.height - 36))

        play_x, play_y, play_w, play_h = self.board.play_rect
        pygame.draw.line(
            surface,
            RED.rgb(),
            (play_x + 6, play_y + 6),
            (play_x + 6, play_y + play_h - 6),
            width=6,
        )
        pygame.draw.line(
            surface,
            RED.rgb(),
            (play_x + play_w - 6, play_y + 6),
            (play_x + play_w - 6, play_y + play_h - 6),
            width=6,
        )
        pygame.draw.line(
            surface,
            BLUE.rgb(),
            (play_x + 6, play_y + 6),
            (play_x + play_w - 6, play_y + 6),
            width=6,
        )
        pygame.draw.line(
            surface,
            BLUE.rgb(),
            (play_x + 6, play_y + play_h - 6),
            (play_x + play_w - 6, play_y + play_h - 6),
            width=6,
        )


if __name__ == "__main__":
    HexGame().run()
