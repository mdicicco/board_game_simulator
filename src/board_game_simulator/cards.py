from __future__ import annotations

import random
from dataclasses import dataclass, field

from .colors import BLACK, CREAM, Color, NAVY, RED, WHITE
from .compat import require_pygame
from .pieces import GamePiece

STANDARD_SUITS = ("Spades", "Hearts", "Diamonds", "Clubs")
STANDARD_RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A")
RANK_VALUES = {rank: index + 2 for index, rank in enumerate(STANDARD_RANKS)}


@dataclass
class Card(GamePiece):
    rank: str = "A"
    suit: str = "Spades"
    face_up: bool = False
    back_color: Color = NAVY

    def __post_init__(self) -> None:
        if self.shape == "circle":
            self.shape = "rect"
        if self.size == (48, 48):
            self.size = (72, 96)
        if self.color == WHITE:
            self.color = CREAM

    @property
    def value(self) -> int:
        return RANK_VALUES[self.rank]

    @property
    def short_name(self) -> str:
        symbols = {
            "Spades": "S",
            "Hearts": "H",
            "Diamonds": "D",
            "Clubs": "C",
        }
        return f"{self.rank}{symbols[self.suit]}"

    def render(self, surface) -> None:
        pygame = require_pygame()
        x, y = self.position
        width, height = self.size
        rect = pygame.Rect(0, 0, width, height)
        rect.center = (round(x), round(y))

        fill = self.color if self.face_up else self.back_color
        pygame.draw.rect(surface, fill.rgb(), rect, border_radius=10)
        pygame.draw.rect(surface, BLACK.rgb(), rect, width=2, border_radius=10)

        if self.face_up:
            text_color = RED if self.suit in {"Hearts", "Diamonds"} else BLACK
            font = pygame.font.SysFont("arial", 22, bold=True)
            label = font.render(self.short_name, True, text_color.rgb())
            label_rect = label.get_rect(center=rect.center)
            surface.blit(label, label_rect)
        else:
            font = pygame.font.SysFont("arial", 18, bold=True)
            label = font.render("BGS", True, WHITE.rgb())
            label_rect = label.get_rect(center=rect.center)
            surface.blit(label, label_rect)


@dataclass
class Deck:
    cards: list[Card] = field(default_factory=list)
    position: tuple[float, float] = (0.0, 0.0)
    discard_pile: list[Card] = field(default_factory=list)
    label: str = "Deck"

    def shuffle(self, rng: random.Random | None = None) -> None:
        (rng or random.Random()).shuffle(self.cards)

    def draw(self, count: int = 1) -> list[Card]:
        drawn = self.cards[:count]
        del self.cards[:count]
        return drawn

    def add_to_top(self, card: Card) -> None:
        self.cards.insert(0, card)

    def add_to_bottom(self, card: Card) -> None:
        self.cards.append(card)

    def discard(self, card: Card) -> None:
        self.discard_pile.append(card)

    def recycle_discard(self, rng: random.Random | None = None) -> None:
        if not self.discard_pile:
            return
        self.cards.extend(self.discard_pile)
        self.discard_pile.clear()
        self.shuffle(rng)

    def is_empty(self) -> bool:
        return not self.cards

    def __len__(self) -> int:
        return len(self.cards)

    def render(self, surface) -> None:
        pygame = require_pygame()
        x, y = self.position
        rect = pygame.Rect(0, 0, 72, 96)
        rect.center = (round(x), round(y))
        pygame.draw.rect(surface, NAVY.rgb(), rect, border_radius=10)
        pygame.draw.rect(surface, BLACK.rgb(), rect, width=2, border_radius=10)

        font = pygame.font.SysFont("arial", 18, bold=True)
        label = font.render(str(len(self.cards)), True, WHITE.rgb())
        label_rect = label.get_rect(center=rect.center)
        surface.blit(label, label_rect)

        caption = font.render(self.label, True, BLACK.rgb())
        caption_rect = caption.get_rect(midtop=(rect.centerx, rect.bottom + 8))
        surface.blit(caption, caption_rect)


def create_standard_deck(*, face_up: bool = False) -> Deck:
    cards = [
        Card(name=f"{rank} of {suit}", rank=rank, suit=suit, face_up=face_up)
        for suit in STANDARD_SUITS
        for rank in STANDARD_RANKS
    ]
    return Deck(cards=cards, label="Standard 52")
