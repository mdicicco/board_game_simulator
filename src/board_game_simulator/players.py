from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class Player:
    name: str
    hand: list[object] = field(default_factory=list)
    graveyard: list[object] = field(default_factory=list)
    score: int = 0
    metadata: dict[str, object] = field(default_factory=dict)

    def add_to_hand(self, item: object) -> None:
        self.hand.append(item)

    def draw_from_hand(self) -> object | None:
        if not self.hand:
            return None
        return self.hand.pop(0)

    def play_from_hand(self, index: int = 0) -> object | None:
        if not self.hand:
            return None
        return self.hand.pop(index)

    def send_to_graveyard(self, item: object) -> None:
        self.graveyard.append(item)

    def recycle_graveyard_to_hand(
        self,
        *,
        shuffle: bool = False,
        rng: random.Random | None = None,
    ) -> None:
        if not self.graveyard:
            return
        recycled = list(self.graveyard)
        self.graveyard.clear()
        if shuffle:
            (rng or random.Random()).shuffle(recycled)
        self.hand.extend(recycled)

    def reset_zones(self) -> None:
        self.hand.clear()
        self.graveyard.clear()
        self.score = 0
