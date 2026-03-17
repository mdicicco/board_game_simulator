from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from board_game_simulator import Board, Card, Deck, Player, create_standard_deck  # noqa: E402
from board_game_simulator.colors import BLACK, Color  # noqa: E402
from board_game_simulator.compat import require_pygame  # noqa: E402
from board_game_simulator.engine import BaseGame  # noqa: E402


class WarGame(BaseGame):
    def __init__(self, seed: int | None = None) -> None:
        board = Board(
            width=1000,
            height=720,
            left_buffer=100,
            right_buffer=100,
            top_buffer=110,
            bottom_buffer=140,
            play_surface_color=Color.from_hex("#456B4A"),
            buffer_color=Color.from_hex("#DDD2BA"),
        )
        board.get_zone("top").label = "North Player"
        board.get_zone("bottom").label = "South Player"
        board.get_zone("left").label = "Status"
        board.get_zone("right").label = "Controls"

        super().__init__("Board Game Simulator: War", board)
        self.random = random.Random(seed)
        self.players = {
            "North": Player("North"),
            "South": Player("South"),
        }
        self.battle_cards: list[Card] = []
        self.status_message = "Press SPACE or click to deal."
        self.winner: str | None = None
        self.round_number = 0

        self.draw_views = {
            "North": Deck(self.players["North"].hand, position=(430, 55), label="North Draw"),
            "South": Deck(self.players["South"].hand, position=(430, 650), label="South Draw"),
        }
        self.won_views = {
            "North": Deck(self.players["North"].graveyard, position=(570, 55), label="North Won"),
            "South": Deck(self.players["South"].graveyard, position=(570, 650), label="South Won"),
        }

        self._deal_starting_hands()

    def _deal_starting_hands(self) -> None:
        deck = create_standard_deck(face_up=False)
        deck.shuffle(self.random)
        for index, card in enumerate(deck.cards):
            target = self.players["North"] if index % 2 == 0 else self.players["South"]
            target.add_to_hand(card)

    def total_cards(self, player_name: str) -> int:
        player = self.players[player_name]
        return len(player.hand) + len(player.graveyard)

    def clear_battlefield(self) -> None:
        for card in list(self.battle_cards):
            self.board.remove_piece(card)
        self.battle_cards.clear()

    def refill_if_needed(self, player: Player) -> None:
        if not player.hand and player.graveyard:
            player.recycle_graveyard_to_hand(shuffle=False)

    def draw_for_player(self, player: Player) -> Card | None:
        self.refill_if_needed(player)
        card = player.draw_from_hand()
        return card if isinstance(card, Card) else None

    def place_battle_card(
        self,
        card: Card,
        *,
        position: tuple[float, float],
        face_up: bool,
    ) -> None:
        card.face_up = face_up
        card.draggable = False
        card.move_to(position)
        card.detach_from_grid()
        self.board.add_piece(card)
        self.battle_cards.append(card)

    def award_spoils(self, winner_name: str, spoils: list[Card]) -> None:
        self.players[winner_name].graveyard.extend(spoils)
        self.status_message = f"{winner_name} wins {len(spoils)} cards."

    def exhaust_player(self, exhausted_name: str, spoils: list[Card]) -> None:
        opponent = "South" if exhausted_name == "North" else "North"
        self.players[opponent].graveyard.extend(spoils)
        self.winner = opponent
        self.status_message = f"{exhausted_name} cannot continue. {opponent} wins."

    def resolve_battle(self) -> None:
        north = self.players["North"]
        south = self.players["South"]
        spoils: list[Card] = []
        center_x = self.board.width / 2
        center_y = self.board.height / 2
        war_depth = 0

        while True:
            north_face = self.draw_for_player(north)
            south_face = self.draw_for_player(south)
            if north_face is not None:
                spoils.append(north_face)
            if south_face is not None:
                spoils.append(south_face)
            if north_face is None and south_face is None:
                self.winner = "Draw"
                self.status_message = "Both players ran out of cards."
                return
            if north_face is None:
                self.exhaust_player("North", spoils)
                return
            if south_face is None:
                self.exhaust_player("South", spoils)
                return

            x_offset = war_depth * 100
            self.place_battle_card(
                north_face,
                position=(center_x - 60 + x_offset, center_y - 70),
                face_up=True,
            )
            self.place_battle_card(
                south_face,
                position=(center_x - 60 + x_offset, center_y + 70),
                face_up=True,
            )

            if north_face.value > south_face.value:
                self.award_spoils("North", spoils)
                return
            if south_face.value > north_face.value:
                self.award_spoils("South", spoils)
                return

            self.status_message = "War!"
            for face_down_index in range(3):
                north_down = self.draw_for_player(north)
                south_down = self.draw_for_player(south)
                if north_down is not None:
                    spoils.append(north_down)
                if south_down is not None:
                    spoils.append(south_down)
                if north_down is None:
                    self.exhaust_player("North", spoils)
                    return
                if south_down is None:
                    self.exhaust_player("South", spoils)
                    return
                x_position = center_x - 20 + x_offset + face_down_index * 18
                self.place_battle_card(
                    north_down,
                    position=(x_position, center_y - 18),
                    face_up=False,
                )
                self.place_battle_card(
                    south_down,
                    position=(x_position, center_y + 18),
                    face_up=False,
                )

            war_depth += 1

    def check_for_winner(self) -> None:
        north_total = self.total_cards("North")
        south_total = self.total_cards("South")
        if north_total == 0 and south_total == 0:
            self.winner = "Draw"
        elif north_total == 0:
            self.winner = "South"
        elif south_total == 0:
            self.winner = "North"

    def play_round(self) -> None:
        if self.winner:
            return
        self.clear_battlefield()
        self.round_number += 1
        self.resolve_battle()
        self.check_for_winner()

    def handle_event(self, event) -> None:
        pygame = require_pygame()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.play_round()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.play_round()
            return
        super().handle_event(event)

    def draw_overlay(self, surface) -> None:
        pygame = require_pygame()
        font = pygame.font.SysFont("arial", 22, bold=True)
        small_font = pygame.font.SysFont("arial", 18)

        for deck in self.draw_views.values():
            deck.render(surface)
        for deck in self.won_views.values():
            deck.render(surface)

        title = font.render(f"Round {self.round_number}", True, BLACK.rgb())
        status = small_font.render(self.status_message, True, BLACK.rgb())
        controls = small_font.render("SPACE or click: next battle", True, BLACK.rgb())
        north_count = small_font.render(
            f"North total: {self.total_cards('North')}",
            True,
            BLACK.rgb(),
        )
        south_count = small_font.render(
            f"South total: {self.total_cards('South')}",
            True,
            BLACK.rgb(),
        )

        surface.blit(title, (20, 16))
        surface.blit(status, (20, self.board.height - 36))
        surface.blit(controls, (self.board.width - 260, self.board.height - 36))
        surface.blit(north_count, (720, 38))
        surface.blit(south_count, (720, 632))


if __name__ == "__main__":
    WarGame().run()
