from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from board_game_simulator import BLUE, BLACK, Board, Die, GamePiece, Grid, PieceOverlay, Player, RED  # noqa: E402
from board_game_simulator.colors import CREAM, GOLD, GREEN, Color, WHITE  # noqa: E402
from board_game_simulator.compat import require_pygame  # noqa: E402
from board_game_simulator.engine import BaseGame  # noqa: E402


class PigGame(BaseGame):
    def __init__(self, seed: int | None = None) -> None:
        board = Board(
            width=1020,
            height=760,
            left_buffer=120,
            right_buffer=260,
            top_buffer=70,
            bottom_buffer=90,
            play_surface_color=Color.from_hex("#EEE7D1"),
            buffer_color=Color.from_hex("#D6CFBC"),
        )
        board.get_zone("left").label = "Score Track"
        board.get_zone("right").label = "Roll / Hold"
        board.get_zone("top").label = "Pig"
        board.get_zone("bottom").label = "First to 100 wins"

        grid = Grid(
            shape="square",
            rows=11,
            cols=10,
            cell_size=54,
            origin=(board.play_rect[0] + 24, board.play_rect[1] + 4),
            primary_color=CREAM,
            secondary_color=Color.from_hex("#D9CFAF"),
            line_color=BLACK,
        )
        board.add_grid(grid)

        super().__init__("Board Game Simulator: Pig", board)
        self.random = random.Random(seed)
        self.grid = grid
        self.players = {
            "Blue": Player("Blue"),
            "Red": Player("Red"),
        }
        self.turn_order = ["Blue", "Red"]
        self.current_player = "Blue"
        self.turn_total = 0
        self.winner: str | None = None
        self.status_message = "Blue starts. Roll or hold."
        self.die = Die(position=(880, 230), size=92, color=WHITE, pip_color=BLACK)
        self.score_path = self._build_score_path()
        self.tokens = {
            "Blue": self._create_token("Blue", BLUE, "B"),
            "Red": self._create_token("Red", RED, "R"),
        }
        self.roll_button_rect = (800, 360, 160, 56)
        self.hold_button_rect = (800, 432, 160, 56)
        self.refresh_tokens()

    def _build_score_path(self) -> list[tuple[int, int]]:
        path: list[tuple[int, int]] = []
        for row in range(self.grid.rows - 1, -1, -1):
            columns = range(self.grid.cols)
            if (self.grid.rows - 1 - row) % 2 == 1:
                columns = range(self.grid.cols - 1, -1, -1)
            for col in columns:
                path.append((row, col))
        return path[:101]

    def _create_token(self, player_name: str, color, label: str) -> GamePiece:
        token = GamePiece(
            name=f"{player_name}-token",
            size=(28, 28),
            color=color,
            shape="circle",
            draggable=False,
            metadata={"player": player_name},
        )
        token.add_overlay(PieceOverlay(kind="label", text=label, color=GOLD, font_size=16))
        self.board.add_piece(token)
        return token

    def token_position(self, player_name: str) -> tuple[int, int]:
        score = min(self.players[player_name].score, 100)
        return self.score_path[score]

    def refresh_tokens(self) -> None:
        offsets = {
            "Blue": (-10.0, -10.0),
            "Red": (10.0, 10.0),
        }
        for player_name, token in self.tokens.items():
            token.place_on_grid(self.grid, self.token_position(player_name))
            token.offset(*offsets[player_name])

    def switch_turn(self) -> None:
        self.current_player = "Red" if self.current_player == "Blue" else "Blue"
        self.turn_total = 0

    def roll_turn(self, forced_value: int | None = None) -> int | None:
        if self.winner:
            return None

        value = forced_value if forced_value is not None else self.die.roll(self.random)
        self.die.value = value
        if value == 1:
            busted_player = self.current_player
            self.switch_turn()
            self.status_message = f"{busted_player} rolled 1. {self.current_player} to move."
            return value

        self.turn_total += value
        running_total = self.players[self.current_player].score + self.turn_total
        self.status_message = f"{self.current_player} rolled {value}. Bank for {running_total}."
        return value

    def hold_turn(self) -> bool:
        if self.winner:
            return False

        player = self.players[self.current_player]
        player.score += self.turn_total
        self.refresh_tokens()
        if player.score >= 100:
            self.winner = self.current_player
            self.status_message = f"{self.current_player} wins with {player.score}."
            self.turn_total = 0
            return True

        previous_player = self.current_player
        self.switch_turn()
        self.status_message = (
            f"{previous_player} banks {player.score}. {self.current_player} to move."
        )
        return True

    def button_at_point(self, point: tuple[int, int]) -> str | None:
        pygame = require_pygame()
        if pygame.Rect(self.roll_button_rect).collidepoint(point):
            return "roll"
        if pygame.Rect(self.hold_button_rect).collidepoint(point):
            return "hold"
        return None

    def handle_event(self, event) -> None:
        pygame = require_pygame()
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.roll_turn()
                return
            if event.key in {pygame.K_h, pygame.K_SPACE}:
                self.hold_turn()
                return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            button = self.button_at_point(event.pos)
            if button == "roll":
                self.roll_turn()
            elif button == "hold":
                self.hold_turn()
            return

    def draw_button(self, surface, rect_tuple: tuple[int, int, int, int], label: str) -> None:
        pygame = require_pygame()
        rect = pygame.Rect(rect_tuple)
        pygame.draw.rect(surface, GREEN.rgb(), rect, border_radius=10)
        pygame.draw.rect(surface, BLACK.rgb(), rect, width=2, border_radius=10)
        font = pygame.font.SysFont("arial", 24, bold=True)
        text = font.render(label, True, WHITE.rgb())
        text_rect = text.get_rect(center=rect.center)
        surface.blit(text, text_rect)

    def draw_overlay(self, surface) -> None:
        pygame = require_pygame()
        font = pygame.font.SysFont("arial", 22, bold=True)
        small_font = pygame.font.SysFont("arial", 18)

        self.die.render(surface)
        self.draw_button(surface, self.roll_button_rect, "Roll (R)")
        self.draw_button(surface, self.hold_button_rect, "Hold (H)")

        title = font.render(f"Turn: {self.winner or self.current_player}", True, BLACK.rgb())
        scores = small_font.render(
            f"Blue {self.players['Blue'].score}  Red {self.players['Red'].score}",
            True,
            BLACK.rgb(),
        )
        turn_total = small_font.render(f"Turn total: {self.turn_total}", True, BLACK.rgb())
        status = small_font.render(self.status_message, True, BLACK.rgb())
        guide = small_font.render("Roll until you bust or hold to bank points.", True, BLACK.rgb())

        surface.blit(title, (18, 18))
        surface.blit(scores, (18, 46))
        surface.blit(turn_total, (18, 74))
        surface.blit(status, (18, self.board.height - 36))
        surface.blit(guide, (self.board.width - 350, self.board.height - 36))


if __name__ == "__main__":
    PigGame().run()
