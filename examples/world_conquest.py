from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from board_game_simulator import (  # noqa: E402
    BLACK,
    BLUE,
    GOLD,
    GRAY,
    RED,
    WHITE,
    Board,
    Die,
    GamePiece,
    MapRegion,
    MapSurface,
    PieceOverlay,
    Player,
)
from board_game_simulator.colors import Color  # noqa: E402
from board_game_simulator.compat import require_pygame  # noqa: E402
from board_game_simulator.engine import BaseGame  # noqa: E402


WORLD_MAP_SOURCE_SIZE = (1357, 617)


def build_world_map(origin: tuple[float, float], size: tuple[int, int]) -> MapSurface:
    regions = [
        MapRegion(
            key="north_america",
            name="North America",
            polygon=(
                (10, 65),
                (120, 20),
                (290, 45),
                (365, 120),
                (300, 195),
                (190, 210),
                (80, 205),
                (15, 150),
            ),
            center=(190, 118),
            neighbors=("central_america", "europe", "north_asia"),
        ),
        MapRegion(
            key="central_america",
            name="Central America",
            polygon=(
                (150, 205),
                (225, 208),
                (265, 252),
                (222, 285),
                (160, 246),
                (140, 220),
            ),
            center=(204, 238),
            neighbors=("north_america", "south_america"),
        ),
        MapRegion(
            key="south_america",
            name="South America",
            polygon=(
                (215, 258),
                (285, 256),
                (340, 336),
                (325, 560),
                (272, 612),
                (212, 515),
                (205, 382),
            ),
            center=(272, 412),
            neighbors=("central_america", "africa"),
        ),
        MapRegion(
            key="europe",
            name="Europe",
            polygon=(
                (555, 82),
                (622, 58),
                (720, 88),
                (724, 148),
                (668, 186),
                (598, 172),
                (552, 124),
            ),
            center=(643, 122),
            neighbors=("north_america", "africa", "middle_east", "north_asia"),
        ),
        MapRegion(
            key="africa",
            name="Africa",
            polygon=(
                (586, 188),
                (685, 182),
                (760, 264),
                (760, 452),
                (700, 560),
                (618, 498),
                (580, 360),
            ),
            center=(672, 372),
            neighbors=("south_america", "europe", "middle_east", "south_asia"),
        ),
        MapRegion(
            key="middle_east",
            name="Middle East",
            polygon=(
                (706, 175),
                (810, 168),
                (862, 214),
                (832, 286),
                (744, 282),
                (698, 226),
            ),
            center=(778, 232),
            neighbors=("europe", "africa", "north_asia", "south_asia", "east_asia"),
        ),
        MapRegion(
            key="north_asia",
            name="North Asia",
            polygon=(
                (724, 18),
                (955, 10),
                (1122, 42),
                (1168, 108),
                (1094, 176),
                (940, 172),
                (820, 160),
                (724, 120),
            ),
            center=(925, 94),
            neighbors=("north_america", "europe", "middle_east", "south_asia", "east_asia"),
        ),
        MapRegion(
            key="south_asia",
            name="South Asia",
            polygon=(
                (820, 182),
                (930, 176),
                (995, 242),
                (970, 332),
                (884, 330),
                (818, 260),
            ),
            center=(900, 254),
            neighbors=("africa", "middle_east", "north_asia", "east_asia", "oceania"),
        ),
        MapRegion(
            key="east_asia",
            name="East Asia",
            polygon=(
                (960, 142),
                (1108, 120),
                (1196, 218),
                (1140, 312),
                (1012, 298),
                (952, 222),
            ),
            center=(1072, 224),
            neighbors=("middle_east", "north_asia", "south_asia", "oceania"),
        ),
        MapRegion(
            key="oceania",
            name="Oceania",
            polygon=(
                (1010, 334),
                (1184, 332),
                (1298, 432),
                (1242, 560),
                (1112, 588),
                (1020, 502),
            ),
            center=(1142, 472),
            neighbors=("south_asia", "east_asia"),
        ),
    ]
    return MapSurface(
        regions=regions,
        origin=origin,
        size=size,
        source_size=WORLD_MAP_SOURCE_SIZE,
        overlay_image_path=str(ROOT / "assets" / "maps" / "world_map.png"),
        line_color=BLACK,
        line_width=2,
        show_region_labels=False,
    )


class WorldConquestGame(BaseGame):
    def __init__(self, seed: int | None = None) -> None:
        board = Board(
            width=1280,
            height=820,
            left_buffer=120,
            right_buffer=220,
            top_buffer=80,
            bottom_buffer=90,
            play_surface_color=Color.from_hex("#E5E1D4"),
            buffer_color=Color.from_hex("#D4CFBD"),
        )
        board.get_zone("top").label = "World Conquest"
        board.get_zone("bottom").label = "Select your region, click again to reinforce, or click adjacent enemy to attack"
        board.get_zone("left").label = "Region Control"
        board.get_zone("right").label = "Battle Dice"

        map_width = board.play_rect[2] - 20
        map_height = round(map_width * WORLD_MAP_SOURCE_SIZE[1] / WORLD_MAP_SOURCE_SIZE[0])
        map_origin = (
            board.play_rect[0] + 10,
            board.play_rect[1] + max(10, (board.play_rect[3] - map_height) // 2),
        )
        world_map = build_world_map(map_origin, (map_width, map_height))
        board.add_surface(world_map)

        super().__init__("Board Game Simulator: World Conquest", board)
        self.random = random.Random(seed)
        self.map_surface = world_map
        self.players = {
            "Blue": Player("Blue"),
            "Red": Player("Red"),
        }
        self.current_player = "Blue"
        self.selected_region: str | None = None
        self.winner: str | None = None
        self.status_message = "Blue starts. Select one of your regions."
        self.attack_die = Die(position=(1170, 250), size=84, color=WHITE, pip_color=BLACK)
        self.defense_die = Die(position=(1170, 370), size=84, color=WHITE, pip_color=BLACK)
        self.tokens: dict[str, GamePiece] = {}
        self._seed_regions()

    def _seed_regions(self) -> None:
        assignments = {
            "north_america": ("Blue", 3),
            "central_america": ("Red", 2),
            "south_america": ("Blue", 2),
            "europe": ("Red", 3),
            "africa": ("Blue", 2),
            "middle_east": ("Red", 2),
            "north_asia": ("Blue", 3),
            "south_asia": ("Red", 2),
            "east_asia": ("Blue", 2),
            "oceania": ("Red", 3),
        }
        for region_key, (owner, armies) in assignments.items():
            self.create_region_token(region_key, owner, armies)

    def opponent(self, player_name: str) -> str:
        return "Red" if player_name == "Blue" else "Blue"

    def owner_color(self, owner: str) -> Color:
        return BLUE if owner == "Blue" else RED

    def create_region_token(self, region_key: str, owner: str, armies: int) -> GamePiece:
        token = GamePiece(
            name=region_key,
            size=(46, 46),
            color=self.owner_color(owner),
            shape="circle",
            draggable=False,
            metadata={"region": region_key, "owner": owner, "armies": armies},
        )
        token.place_on_grid(self.map_surface, region_key)
        self.tokens[region_key] = token
        self.players[owner].add_to_hand(token)
        self.board.add_piece(token)
        self.refresh_token(token)
        return token

    def region_token(self, region_key: str) -> GamePiece:
        return self.tokens[region_key]

    def token_owner(self, token: GamePiece) -> str:
        return str(token.metadata["owner"])

    def region_name(self, region_key: str) -> str:
        return self.map_surface.region(region_key).name

    def are_adjacent(self, source: str, target: str) -> bool:
        return target in self.map_surface.region(source).neighbors

    def territory_count(self, player_name: str) -> int:
        return len(self.players[player_name].hand)

    def army_count(self, player_name: str) -> int:
        return sum(int(piece.metadata["armies"]) for piece in self.players[player_name].hand)

    def clear_selection(self) -> None:
        self.selected_region = None
        for token in self.tokens.values():
            token.selected = False

    def refresh_token(self, token: GamePiece) -> None:
        owner = self.token_owner(token)
        token.color = self.owner_color(owner)
        token.clear_overlays()
        token.add_overlay(
            PieceOverlay(
                kind="label",
                text=str(token.metadata["armies"]),
                color=WHITE,
                font_size=18,
            )
        )
        token.selected = token.metadata["region"] == self.selected_region
        self.map_surface.region(str(token.metadata["region"])).fill_color = self.owner_color(owner).with_alpha(64)

    def set_owner(self, token: GamePiece, owner: str) -> None:
        previous_owner = self.token_owner(token)
        if previous_owner == owner:
            return
        self.players[previous_owner].hand.remove(token)
        self.players[owner].hand.append(token)
        token.metadata["owner"] = owner
        self.refresh_token(token)

    def select_region(self, region_key: str) -> None:
        self.clear_selection()
        token = self.region_token(region_key)
        self.selected_region = region_key
        token.selected = True
        if int(token.metadata["armies"]) > 1:
            self.status_message = (
                f"{self.region_name(region_key)} selected. Click again to reinforce or click an adjacent enemy to attack."
            )
            return
        self.status_message = (
            f"{self.region_name(region_key)} has 1 army. Click again to reinforce this turn."
        )

    def end_turn(self, status_message: str) -> None:
        self.clear_selection()
        if self.winner:
            self.status_message = status_message
            return
        self.current_player = self.opponent(self.current_player)
        self.status_message = f"{status_message} {self.current_player} to move."

    def reinforce_region(self, region_key: str) -> bool:
        token = self.region_token(region_key)
        if self.token_owner(token) != self.current_player:
            return False
        token.metadata["armies"] = int(token.metadata["armies"]) + 1
        self.refresh_token(token)
        self.end_turn(f"{self.current_player} reinforces {self.region_name(region_key)}.")
        return True

    def perform_attack(
        self,
        from_region: str,
        to_region: str,
        *,
        attack_roll: int | None = None,
        defense_roll: int | None = None,
    ) -> bool:
        attacker = self.region_token(from_region)
        defender = self.region_token(to_region)
        if self.token_owner(attacker) != self.current_player:
            self.status_message = "Select one of your own regions first."
            return False
        if self.token_owner(defender) == self.current_player:
            self.status_message = "Attack targets must belong to the other player."
            return False
        if not self.are_adjacent(from_region, to_region):
            self.status_message = "Regions must share a border to attack."
            return False
        if int(attacker.metadata["armies"]) <= 1:
            self.status_message = "Attacking regions need at least 2 armies."
            return False

        self.attack_die.value = attack_roll if attack_roll is not None else self.attack_die.roll(self.random)
        self.defense_die.value = defense_roll if defense_roll is not None else self.defense_die.roll(self.random)

        attacker.metadata["armies"] = int(attacker.metadata["armies"]) - 1
        if self.attack_die.value >= self.defense_die.value:
            defeated_owner = self.token_owner(defender)
            self.set_owner(defender, self.current_player)
            defender.metadata["armies"] = 1
            self.refresh_token(attacker)
            self.refresh_token(defender)
            if not self.players[defeated_owner].hand:
                self.winner = self.current_player
                self.clear_selection()
                self.status_message = (
                    f"{self.current_player} captures {self.region_name(to_region)} and wins the world."
                )
                return True
            self.end_turn(
                f"{self.current_player} captures {self.region_name(to_region)} ({self.attack_die.value}-{self.defense_die.value})."
            )
            return True

        self.refresh_token(attacker)
        self.end_turn(
            f"{self.current_player} fails to take {self.region_name(to_region)} ({self.attack_die.value}-{self.defense_die.value})."
        )
        return True

    def handle_region_click(self, region_key: str) -> None:
        if self.winner:
            return

        token = self.region_token(region_key)
        owner = self.token_owner(token)
        if owner == self.current_player:
            if self.selected_region == region_key:
                self.reinforce_region(region_key)
                return
            self.select_region(region_key)
            return

        if self.selected_region is None:
            self.status_message = "Select one of your regions before attacking."
            return

        self.perform_attack(self.selected_region, region_key)

    def handle_event(self, event) -> None:
        pygame = require_pygame()
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.clear_selection()
            self.status_message = f"{self.current_player} selection cleared."
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            region_key = self.map_surface.cell_at_point(event.pos)
            if region_key is not None:
                self.handle_region_click(region_key)
            return

    def draw_overlay(self, surface) -> None:
        pygame = require_pygame()
        title_font = pygame.font.SysFont("arial", 22, bold=True)
        small_font = pygame.font.SysFont("arial", 18)

        self.attack_die.render(surface)
        self.defense_die.render(surface)

        turn_label = title_font.render(f"Turn: {self.winner or self.current_player}", True, BLACK.rgb())
        counts = small_font.render(
            f"Blue regions {self.territory_count('Blue')} / armies {self.army_count('Blue')}   "
            f"Red regions {self.territory_count('Red')} / armies {self.army_count('Red')}",
            True,
            BLACK.rgb(),
        )
        status = small_font.render(self.status_message, True, BLACK.rgb())
        dice_labels = small_font.render("Top die attacks, bottom die defends.", True, BLACK.rgb())
        selected_name = self.region_name(self.selected_region) if self.selected_region else "None"
        selected = small_font.render(f"Selected: {selected_name}", True, BLACK.rgb())
        controls = small_font.render("Click owned region to select or reinforce. Click adjacent enemy to attack.", True, BLACK.rgb())

        surface.blit(turn_label, (18, 18))
        surface.blit(counts, (18, 48))
        surface.blit(status, (18, self.board.height - 38))
        surface.blit(controls, (self.board.width - 520, self.board.height - 38))
        surface.blit(selected, (1030, 470))
        surface.blit(dice_labels, (1018, 510))

        if self.selected_region is not None and not self.winner:
            polygon = self.map_surface.cell_polygon(self.selected_region)
            pygame.draw.polygon(surface, GOLD.rgb(), polygon, width=4)


if __name__ == "__main__":
    WorldConquestGame().run()
