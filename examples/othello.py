from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from board_game_simulator import BLACK, Board, GamePiece, Grid, Player, WHITE  # noqa: E402
from board_game_simulator.colors import CREAM, GOLD, GREEN, RED, Color  # noqa: E402
from board_game_simulator.compat import require_pygame  # noqa: E402
from board_game_simulator.engine import BaseGame  # noqa: E402


class OthelloGame(BaseGame):
    DIRECTIONS = (
        (-1, -1),
        (-1, 0),
        (-1, 1),
        (0, -1),
        (0, 1),
        (1, -1),
        (1, 0),
        (1, 1),
    )

    def __init__(self) -> None:
        board = Board(
            width=960,
            height=760,
            left_buffer=140,
            right_buffer=140,
            top_buffer=60,
            bottom_buffer=60,
            play_surface_color=Color.from_hex("#3E6B49"),
            buffer_color=Color.from_hex("#D7CFB8"),
        )
        board.get_zone("left").label = "Black"
        board.get_zone("right").label = "White"
        board.get_zone("top").label = "Othello"
        board.get_zone("bottom").label = "Click a legal square"

        grid = Grid(
            shape="square",
            rows=8,
            cols=8,
            cell_size=80,
            origin=(board.play_rect[0], board.play_rect[1]),
            primary_color=GREEN.with_alpha(255),
            secondary_color=Color.from_hex("#3D7B55"),
            line_color=BLACK,
        )
        board.add_grid(grid)

        super().__init__("Board Game Simulator: Othello", board)
        self.grid = grid
        self.players = {
            "Black": Player("Black"),
            "White": Player("White"),
        }
        self.current_player = "Black"
        self.winner: str | None = None
        self.status_message = "Black opens. Click one of the marked moves."
        self._seed_board()

    def _seed_board(self) -> None:
        self.create_piece("White", (3, 3))
        self.create_piece("Black", (3, 4))
        self.create_piece("Black", (4, 3))
        self.create_piece("White", (4, 4))

    def create_piece(self, player_name: str, coordinate: tuple[int, int]) -> GamePiece:
        piece = GamePiece(
            name=f"{player_name}-{coordinate[0]}-{coordinate[1]}",
            size=(62, 62),
            color=BLACK if player_name == "Black" else WHITE,
            shape="circle",
            draggable=False,
            metadata={"player": player_name},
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

    def occupied_piece(self, coordinate: tuple[int, int]) -> GamePiece | None:
        for piece in self.active_pieces():
            if piece.grid_position == coordinate:
                return piece
        return None

    def piece_owner(self, piece: GamePiece) -> str:
        return str(piece.metadata["player"])

    def opponent(self, player_name: str) -> str:
        return "White" if player_name == "Black" else "Black"

    def set_piece_owner(self, piece: GamePiece, player_name: str) -> None:
        old_owner = self.piece_owner(piece)
        if old_owner == player_name:
            return
        self.players[old_owner].hand.remove(piece)
        self.players[player_name].hand.append(piece)
        piece.metadata["player"] = player_name
        piece.color = BLACK if player_name == "Black" else WHITE

    def captures_for_move(
        self,
        player_name: str,
        coordinate: tuple[int, int],
    ) -> list[tuple[int, int]]:
        if self.occupied_piece(coordinate) is not None:
            return []

        opponent = self.opponent(player_name)
        captured: list[tuple[int, int]] = []
        for row_delta, col_delta in self.DIRECTIONS:
            row, col = coordinate
            line: list[tuple[int, int]] = []
            while True:
                row += row_delta
                col += col_delta
                current = (row, col)
                if not self.grid.contains_coordinate(current):
                    line.clear()
                    break
                piece = self.occupied_piece(current)
                if piece is None:
                    line.clear()
                    break
                owner = self.piece_owner(piece)
                if owner == opponent:
                    line.append(current)
                    continue
                if owner == player_name:
                    break
                line.clear()
                break
            if line and self.grid.contains_coordinate((row, col)):
                terminal_piece = self.occupied_piece((row, col))
                if terminal_piece is not None and self.piece_owner(terminal_piece) == player_name:
                    captured.extend(line)
        return captured

    def legal_moves(self, player_name: str) -> dict[tuple[int, int], list[tuple[int, int]]]:
        moves: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for coordinate in self.grid.iter_coordinates():
            captures = self.captures_for_move(player_name, coordinate)
            if captures:
                moves[coordinate] = captures
        return moves

    def score(self, player_name: str) -> int:
        return len(self.players[player_name].hand)

    def conclude_game(self) -> None:
        black_score = self.score("Black")
        white_score = self.score("White")
        if black_score == white_score:
            self.winner = "Draw"
            self.status_message = f"Draw game at {black_score}-{white_score}."
            return
        self.winner = "Black" if black_score > white_score else "White"
        self.status_message = f"{self.winner} wins {black_score}-{white_score}."

    def advance_turn(self) -> None:
        if len(self.active_pieces()) == self.grid.rows * self.grid.cols:
            self.conclude_game()
            return

        opponent = self.opponent(self.current_player)
        opponent_moves = self.legal_moves(opponent)
        current_moves = self.legal_moves(self.current_player)
        if not opponent_moves and not current_moves:
            self.conclude_game()
            return
        if opponent_moves:
            self.current_player = opponent
            self.status_message = f"{opponent} to move."
            return
        self.status_message = f"{opponent} has no legal move. {self.current_player} plays again."

    def play_move(self, coordinate: tuple[int, int]) -> bool:
        if self.winner:
            return False

        flips = self.legal_moves(self.current_player).get(coordinate)
        if not flips:
            self.status_message = "Illegal move."
            return False

        self.create_piece(self.current_player, coordinate)
        for flipped_coordinate in flips:
            piece = self.occupied_piece(flipped_coordinate)
            if piece is not None:
                self.set_piece_owner(piece, self.current_player)

        self.advance_turn()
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

        turn_label = self.winner or self.current_player
        title = font.render(f"Turn: {turn_label}", True, BLACK.rgb())
        score = small_font.render(
            f"Black {self.score('Black')}  White {self.score('White')}",
            True,
            BLACK.rgb(),
        )
        status = small_font.render(self.status_message, True, BLACK.rgb())
        controls = small_font.render("Click a highlighted square to place a disk.", True, BLACK.rgb())

        surface.blit(title, (18, 16))
        surface.blit(score, (18, 44))
        surface.blit(status, (18, self.board.height - 36))
        surface.blit(controls, (self.board.width - 332, self.board.height - 36))

        if self.winner:
            return

        for coordinate in self.legal_moves(self.current_player):
            center_x, center_y = self.grid.cell_center(coordinate)
            pygame.draw.circle(surface, GOLD.rgb(), (round(center_x), round(center_y)), 9)


if __name__ == "__main__":
    OthelloGame().run()
