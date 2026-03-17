from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pygame

from examples.checkers import CheckersGame
from examples.hex import HexGame
from examples.othello import OthelloGame
from examples.pig import PigGame
from examples.war import WarGame
from examples.world_conquest import WorldConquestGame


OUTPUT_DIR = ROOT / "assets" / "screenshots"


def save_game(name: str, game) -> None:
    surface = pygame.Surface((game.board.width, game.board.height))
    game.render(surface)
    pygame.image.save(surface, OUTPUT_DIR / f"{name}.png")


def prepare_checkers() -> CheckersGame:
    game = CheckersGame()
    piece = next(
        active_piece
        for active_piece in game.players["Red"].hand
        if active_piece.grid_position == (2, 1)
    )
    piece.selected = True
    game.status_message = "Opening position. Red highlighted with legal diagonals available."
    return game


def prepare_war() -> WarGame:
    game = WarGame(seed=7)
    game.play_round()
    return game


def prepare_othello() -> OthelloGame:
    game = OthelloGame()
    game.play_move((2, 3))
    return game


def prepare_hex() -> HexGame:
    game = HexGame(size=7)
    for coordinate in [(0, 3), (0, 1), (1, 3), (1, 1), (2, 3), (2, 1), (3, 3), (3, 1)]:
        game.play_move(coordinate)
    game.status_message = "Mid-game position with both connection paths developing."
    return game


def prepare_pig() -> PigGame:
    game = PigGame(seed=3)
    game.roll_turn(forced_value=5)
    game.roll_turn(forced_value=6)
    game.hold_turn()
    game.roll_turn(forced_value=4)
    game.status_message = "Red is pressing with a live turn total of 4."
    return game


def prepare_world_conquest() -> WorldConquestGame:
    game = WorldConquestGame(seed=5)
    game.select_region("north_america")
    game.status_message = "Blue has North America selected and can reinforce or attack Central America."
    return game


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pygame.init()
    pygame.font.init()

    prepared_games = {
        "checkers": prepare_checkers(),
        "war": prepare_war(),
        "othello": prepare_othello(),
        "hex": prepare_hex(),
        "pig": prepare_pig(),
        "world_conquest": prepare_world_conquest(),
    }
    for name, game in prepared_games.items():
        save_game(name, game)

    pygame.quit()


if __name__ == "__main__":
    main()
